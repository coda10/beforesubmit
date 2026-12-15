"""Verify the real deployed workflow with disposable users; never records tokens.

The operator seeds a ten-minute admin session over SSH rather than requesting
the user's administrator password. Regular-user login is exercised over HTTPS.
"""
from datetime import datetime, timezone
import hashlib
import json
import secrets
import shlex
import socket
import time

import httpx

from deploy import STATE, inventory, refresh, save, ssh, ssh_config


def verify():
    data = refresh(inventory())
    ssh_config(data)
    url = data["url"]
    results = {"url": url, "region": data["region"], "started_at": datetime.now(timezone.utc).isoformat(), "checks": [], "admin_authentication": "Temporary operator-seeded admin session over SSH; existing password hash preserved, admin password login requires user's walkthrough."}
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    session_id = hashlib.sha256(token.encode()).hexdigest()
    code = '''import sys,json
from datetime import datetime,timedelta,timezone
from pymongo import MongoClient
values=json.load(sys.stdin)
db=MongoClient("mongodb://127.0.0.1:27017")["beforesubmit"]
admin=db.users.find_one({"role":"admin"})
assert admin
db.sessions.insert_one({"_id":values["id"],"user_id":admin["_id"],"csrf_token":values["csrf"],"expires_at":datetime.now(timezone.utc)+timedelta(minutes=10)})
print("Temporary verification session created.")
'''
    ssh("app", "sudo /opt/beforesubmit/venv/bin/python -c " + shlex.quote(code), input=json.dumps({"id": session_id, "csrf": csrf}))
    created_users = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        results["checks"].append(name)
        print("PASS:", name, flush=True)

    headers = {"X-Requested-With": "BeforeSubmit", "Origin": url}
    admin = httpx.Client(base_url=url, headers={**headers, "X-CSRF-Token": csrf}, timeout=320, trust_env=False)
    admin.cookies.set("beforesubmit_session", token, domain=url.split("//")[1], path="/api")
    clients = []
    try:
        check("HTTPS frontend and database health", admin.get("/").status_code == 200 and admin.get("/api/health").json()["database"] == "connected")
        with httpx.Client(base_url=url, trust_env=False) as anonymous:
            check("Anonymous checklist access denied", anonymous.get("/api/checklists").status_code == 401)
        password = secrets.token_urlsafe(24)
        suffix = secrets.token_hex(4)
        for label in ["a", "b"]:
            username = f"verify_{suffix}_{label}"
            response = admin.post("/api/admin/users", json={"username": username, "password": password})
            check("Administrator creates verification user " + label, response.status_code == 201)
            created_users.append(response.json()["id"])
            client = httpx.Client(base_url=url, headers=headers, timeout=320, trust_env=False)
            clients.append(client)
            login = client.post("/api/auth/login", json={"username": username, "password": password})
            check("Regular user HTTPS login " + label, login.status_code == 200)
            cookie = login.headers.get("set-cookie", "").lower()
            check("Secure HttpOnly session cookie " + label, "secure" in cookie and "httponly" in cookie and "samesite=strict" in cookie)
            client.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        owner, other = clients
        check("Regular user cannot manage accounts", owner.get("/api/admin/users").status_code == 403)
        forbidden_username = f"verify_{suffix}_denied"
        denied = owner.post("/api/admin/users", json={"username": forbidden_username, "password": password})
        check("Regular-user account creation POST denied", denied.status_code == 403)
        check("Denied account creation creates no user", all(user["username"] != forbidden_username for user in admin.get("/api/admin/users").json()["users"]))
        instructions = "Submit a PDF report. Include an architecture diagram. Record a five-minute demonstration video."
        started = time.perf_counter()
        response = owner.post("/api/checklists/generate", json={"title": "AWS verification", "instructions": instructions})
        check("Actual cloud model creates a checklist", response.status_code == 201)
        checklist = response.json()
        results["sample"] = {"instructions": instructions, "items": [{"text": item["text"], "source": item["source"]} for item in checklist["items"]]}
        results["model"] = checklist["generation"]
        results["request_elapsed_ms"] = round((time.perf_counter() - started) * 1000)
        results["model"]["accepted_items"] = len(checklist["items"])
        check("Model quotations match instructions", bool(checklist["items"]) and all(" ".join(item["source"].split()) in instructions for item in checklist["items"]))
        path = "/api/checklists/" + checklist["id"]
        check("Second user cannot read another user's checklist", other.get(path).status_code == 404)
        check("Administrator cannot read another user's checklist", admin.get(path).status_code == 404)
        editable = {key: checklist[key] for key in ["title", "instructions", "items", "revision"]}
        editable["items"][0]["completed"] = True
        editable["items"][0]["text"] = "Review the required deliverable"
        changed = owner.put(path, json=editable)
        check("Owner edits and checks off a requirement", changed.status_code == 200)
        editable["revision"] = changed.json()["revision"]
        check("Second user cannot modify another user's checklist", other.put(path, json=editable).status_code == 404)
        check("Second user cannot delete another user's checklist", other.delete(path).status_code == 404)
        ssh("app", "sudo systemctl stop beforesubmit-api && sudo docker restart beforesubmit-mongo && for attempt in $(seq 1 30); do sudo docker exec beforesubmit-mongo mongosh --quiet --eval 'quit(db.adminCommand({ping:1}).ok ? 0 : 1)' && break; sleep 2; done; sudo systemctl start beforesubmit-api")
        for _ in range(30):
            try:
                reopened = owner.get(path)
                if reopened.status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(2)
        check("Checklist and session survive API and MongoDB restart", reopened.status_code == 200 and reopened.json()["items"][0]["completed"] and reopened.json()["items"][0]["text"] == editable["items"][0]["text"])
        check("Owner logs out after restart", owner.post("/api/auth/logout").status_code == 204)
        check("New model request after logout requires login", owner.post("/api/checklists/generate", json={"title": "Denied", "instructions": instructions}).status_code == 401)
        relogin = owner.post("/api/auth/login", json={"username": f"verify_{suffix}_a", "password": password})
        check("Returning user signs in again after restart", relogin.status_code == 200)
        owner.headers["X-CSRF-Token"] = relogin.json()["csrf_token"]
        check("Returning user retrieves saved progress", owner.get(path).json()["items"][0]["completed"])
        check("Logout succeeds", other.post("/api/auth/logout").status_code == 204)
        check("Logout revokes access", other.get("/api/auth/me").status_code == 401)
        check("Administrator deletes active user", admin.delete("/api/admin/users/" + created_users[0]).status_code == 204)
        check("Account deletion revokes existing session", owner.get("/api/auth/me").status_code == 401)
        check("Deleted user's existing session cannot retrieve result", owner.get(path).status_code == 401)
        with httpx.Client(base_url=url, headers=headers, trust_env=False) as fresh:
            check("Deleted credentials cannot sign in again", fresh.post("/api/auth/login", json={"username": f"verify_{suffix}_a", "password": password}).status_code == 401)
        for port in [27017, 8000, 8001]:
            exposed = False
            try:
                with socket.create_connection((data["outputs"]["ProxyIp"], port), timeout=3):
                    exposed = True
            except OSError:
                pass
            check(f"Public port {port} is inaccessible", not exposed)
        # Verify actual AWS network metadata, not only a public port probe.
        from deploy import aws
        instances = aws("ec2", "describe-instances", "--instance-ids", data["outputs"]["AppId"], data["outputs"]["ModelId"])
        private_instances = [i for reservation in instances["Reservations"] for i in reservation["Instances"]]
        check("API/database and model instances have no public IP", len(private_instances) == 2 and all("PublicIpAddress" not in instance for instance in private_instances))
        results["status"] = "passed"
    except Exception as error:
        results["status"] = "failed"
        results["failure"] = str(error)
        raise
    finally:
        for user_id in created_users:
            admin.delete("/api/admin/users/" + user_id)
        admin.close()
        for client in clients:
            client.close()
        cleanup = 'from pymongo import MongoClient; import sys; MongoClient("mongodb://127.0.0.1:27017")["beforesubmit"].sessions.delete_one({"_id":sys.stdin.read().strip()}); print("Verification session removed.")'
        ssh("app", "sudo /opt/beforesubmit/venv/bin/python -c " + shlex.quote(cleanup), input=session_id)
        results["verified_at"] = datetime.now(timezone.utc).isoformat()
        save("verification.json", results)
    print("Cloud workflow verification passed. Results saved without credentials.", flush=True)


if __name__ == "__main__":
    verify()
