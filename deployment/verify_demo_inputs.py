"""Run both synthetic demo assignments through the deployed HTTPS API."""
from datetime import datetime, timezone
import json
import secrets
import shlex

import httpx

from deploy import ROOT, inventory, refresh, ssh, ssh_config

DEMOS = [
    {"title": "Renewable Energy Comparison Report", "instructions": """Write a 1,000–1,200-word report comparing solar and wind energy for a small town. Begin with an introduction explaining the town’s energy needs and the purpose of the comparison. Compare installation costs, maintenance needs, environmental effects, and reliability.

Include one labeled chart comparing the two energy sources. Use at least three credible sources and cite them using APA style. Finish with a recommendation explaining which option best suits the town and why.

Include a title page with the report title and course name. Submit the report as a PDF by Friday at 5 p.m. Name the file Renewable_Energy_Report.pdf."""},
    {"title": "Community Garden Website", "instructions": """Build a website that helps residents learn about a community garden and its activities. Include a home page introducing the garden, an events page listing at least three upcoming activities, and a contact page showing the garden’s opening hours and a sample contact email.

Add a navigation menu that works across all pages. Make the website usable on mobile devices. Give each image descriptive alternative text and use clearly labeled links and buttons.

Store the source code in a GitHub repository. Include a README explaining the website’s purpose, the technologies used, and the steps needed to run it locally. Record a two-minute video demonstrating all three pages and the mobile layout.

Submit the repository link and an accessible video link by Monday at noon."""},
]


def main():
    data = refresh(inventory())
    ssh_config(data)
    username = "verify_demo_" + secrets.token_hex(5)
    password = secrets.token_urlsafe(24)
    create = '''import json,sys
sys.path.insert(0,"/opt/beforesubmit/backend")
from app.accounts import NewUser,account_document
from pymongo import MongoClient
credentials=json.load(sys.stdin)
assert credentials["username"].startswith("verify_demo_")
db=MongoClient("mongodb://127.0.0.1:27017")["beforesubmit"]
db.users.insert_one(account_document(NewUser(**credentials),"user"))
print("Disposable demo-test user created.")
'''
    ssh("app", "sudo /opt/beforesubmit/venv/bin/python -c " + shlex.quote(create), input=json.dumps({"username": username, "password": password}))
    result = {"started_at": datetime.now(timezone.utc).isoformat(), "method": "Actual deployed HTTPS API; separate disposable regular-user password login; both synthetic demo inputs preserve Unicode punctuation; model selects passage IDs and editable items retain exact source wording.", "examples": []}
    try:
        with httpx.Client(base_url=data["url"], headers={"X-Requested-With": "BeforeSubmit", "Origin": data["url"]}, timeout=320, trust_env=False) as client:
            login = client.post("/api/auth/login", json={"username": username, "password": password})
            login.raise_for_status()
            client.headers["X-CSRF-Token"] = login.json()["csrf_token"]
            for sample in DEMOS:
                print("Testing:", sample["title"], flush=True)
                response = client.post("/api/checklists/generate", json=sample)
                record = {**sample, "status_code": response.status_code}
                if response.status_code == 201:
                    checklist = response.json()
                    record["items"] = [{"text": item["text"], "source": item["source"]} for item in checklist["items"]]
                    record["generation"] = checklist["generation"]
                    assert record["items"]
                    assert all(item["text"] == item["source"] for item in record["items"])
                    assert all(" ".join(item["source"].split()) in " ".join(sample["instructions"].split()) for item in record["items"])
                    assert client.get("/api/checklists/" + checklist["id"]).status_code == 200
                    print("PASS:", len(record["items"]), "source-supported items;", record["generation"]["elapsed_ms"], "ms", flush=True)
                else:
                    record["error"] = response.json()
                    print("FAILED:", response.status_code, record["error"], flush=True)
                result["examples"].append(record)
    finally:
        cleanup = '''import sys
from pymongo import MongoClient
name=sys.stdin.read().strip()
assert name.startswith("verify_demo_")
db=MongoClient("mongodb://127.0.0.1:27017")["beforesubmit"]
user=db.users.find_one({"username":name})
if user:
 db.sessions.delete_many({"user_id":user["_id"]})
 db.checklists.delete_many({"owner_id":user["_id"]})
 db.users.delete_one({"_id":user["_id"]})
print("Disposable demo-test user and its records removed.")
'''
        ssh("app", "sudo /opt/beforesubmit/venv/bin/python -c " + shlex.quote(cleanup), input=username)
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
        result["status"] = "passed" if len(result["examples"]) == 2 and all(example["status_code"] == 201 for example in result["examples"]) else "failed"
        (ROOT / "docs/AWS_DEMO_REGRESSION.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    assert result["status"] == "passed", "Demo regression failed; inspect recorded results."


if __name__ == "__main__":
    main()
