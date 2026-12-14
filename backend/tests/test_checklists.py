"""Real checklist storage, ownership, validation, and restart checks."""

from contextlib import contextmanager
from copy import deepcopy

import httpx
from bson import ObjectId

from test_accounts import AccountFixture, HEADERS

CONTENT = {
    "title": "Research report",
    "instructions": "Submit a report as a PDF. Include three references. Add a short conclusion.",
    "items": [{"text": "Submit the report as a PDF", "source": "Submit a report as a PDF.", "completed": False}],
}


def update_payload(checklist):
    return {key: deepcopy(checklist[key]) for key in ("title", "instructions", "items", "revision")}


class ChecklistTests(AccountFixture):
    @contextmanager
    def users(self):
        with self.api() as admin:
            self.login(admin)
            for username in ("alice", "brenda"):
                response = admin.post("/api/admin/users", json={"username": username, "password": self.password})
                self.assertEqual(response.status_code, 201)
            with httpx.Client(base_url=admin.base_url, headers=HEADERS, trust_env=False) as alice, \
                 httpx.Client(base_url=admin.base_url, headers=HEADERS, trust_env=False) as brenda:
                self.login(alice, "alice")
                self.login(brenda, "brenda")
                yield admin, alice, brenda

    def test_create_edit_check_off_and_reopen(self):
        with self.users() as (_, alice, _):
            response = alice.post("/api/checklists", json=CONTENT)
            self.assertEqual(response.status_code, 201)
            checklist = response.json()
            self.assertNotIn("owner_id", checklist)
            payload = update_payload(checklist)
            payload["title"] = "Final report"
            payload["items"][0]["completed"] = True
            payload["items"].append({"text": "Add references", "source": "Include three references."})
            response = alice.put(f"/api/checklists/{checklist['id']}", json=payload)
            self.assertEqual(response.status_code, 200)
            saved = response.json()
            self.assertEqual(saved["revision"], 2)
            self.assertEqual(saved["items"][0]["id"], checklist["items"][0]["id"])
            self.assertEqual(alice.post("/api/auth/logout").status_code, 204)
            self.login(alice, "alice")
            reopened = alice.get(f"/api/checklists/{checklist['id']}").json()
            self.assertEqual(reopened, saved)
            summary = alice.get("/api/checklists").json()["checklists"][0]
            self.assertEqual((summary["item_count"], summary["completed_count"]), (2, 1))

    def test_ownership_is_enforced_for_every_operation_including_admin(self):
        with self.users() as (admin, alice, brenda):
            checklist = alice.post("/api/checklists", json=CONTENT).json()
            path = f"/api/checklists/{checklist['id']}"
            for other in (brenda, admin):
                self.assertEqual(other.get("/api/checklists").json()["checklists"], [])
                self.assertEqual(other.get(path).status_code, 404)
                self.assertEqual(other.put(path, json=update_payload(checklist)).status_code, 404)
                self.assertEqual(other.delete(path).status_code, 404)
            forged = {**CONTENT, "owner_id": str(self.database.users.find_one({"username": "brenda"})["_id"])}
            self.assertEqual(alice.post("/api/checklists", json=forged).status_code, 422)
            self.assertEqual(alice.put(path, json={**update_payload(checklist), "owner_id": forged["owner_id"]}).status_code, 422)
            self.assertEqual(alice.delete(path).status_code, 204)
            self.assertEqual(alice.get(path).status_code, 404)

    def test_login_and_csrf_are_required(self):
        with self.api() as client:
            self.assertEqual(client.get("/api/checklists").status_code, 401)
            self.assertEqual(client.post("/api/checklists", json=CONTENT).status_code, 401)
            self.login(client)
            self.assertEqual(client.post("/api/checklists", json=CONTENT, headers={"X-CSRF-Token": "wrong"}).status_code, 403)
            self.assertEqual(self.database.checklists.count_documents({}), 0)

    def test_sources_and_payload_limits_are_validated_before_saving(self):
        with self.api() as client:
            self.login(client)
            invalid = deepcopy(CONTENT)
            invalid["items"][0]["source"] = "An invented requirement."
            self.assertEqual(client.post("/api/checklists", json=invalid).status_code, 422)
            self.assertEqual(client.post("/api/checklists", json={**CONTENT, "instructions": " "}).status_code, 422)
            self.assertEqual(client.post("/api/checklists", json={**CONTENT, "instructions": "a" * 20001}).status_code, 422)
            self.assertEqual(self.database.checklists.count_documents({}), 0)
            checklist = client.post("/api/checklists", json=CONTENT).json()
            payload = update_payload(checklist)
            payload["items"].append(payload["items"][0].copy())
            self.assertEqual(client.put(f"/api/checklists/{checklist['id']}", json=payload).status_code, 422)
            payload = update_payload(checklist)
            payload["instructions"] = "Completely changed instructions."
            self.assertEqual(client.put(f"/api/checklists/{checklist['id']}", json=payload).status_code, 422)
            self.assertEqual(client.get(f"/api/checklists/{checklist['id']}").json()["revision"], 1)
            # Different line breaks from pasted PDF text are acceptable.
            spaced = deepcopy(CONTENT)
            spaced["items"][0]["source"] = "Submit a report\nas a PDF."
            self.assertEqual(client.post("/api/checklists", json=spaced).status_code, 201)

    def test_stale_edits_do_not_overwrite_newer_progress(self):
        with self.api() as client:
            self.login(client)
            checklist = client.post("/api/checklists", json=CONTENT).json()
            path = f"/api/checklists/{checklist['id']}"
            payload = update_payload(checklist)
            payload["items"][0]["completed"] = True
            self.assertEqual(client.put(path, json=payload).status_code, 200)
            self.assertEqual(client.put(path, json=update_payload(checklist)).status_code, 409)
            self.assertTrue(client.get(path).json()["items"][0]["completed"])
            self.assertEqual(client.get("/api/checklists/not-an-id").status_code, 404)

    def test_regular_user_work_survives_api_restart(self):
        with self.users() as (_, alice, _):
            checklist = alice.post("/api/checklists", json=CONTENT).json()
            payload = update_payload(checklist)
            payload["items"][0]["completed"] = True
            saved = alice.put(f"/api/checklists/{checklist['id']}", json=payload).json()
        # The first API process has exited. Sign in again on a new process.
        with self.api() as restarted:
            self.login(restarted, "alice")
            response = restarted.get(f"/api/checklists/{checklist['id']}")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), saved)

    def test_deleted_account_cannot_access_saved_work(self):
        with self.users() as (admin, alice, _):
            checklist = alice.post("/api/checklists", json=CONTENT).json()
            owner = self.database.users.find_one({"username": "alice"})
            self.assertEqual(admin.delete(f"/api/admin/users/{owner['_id']}").status_code, 204)
            self.assertEqual(alice.get(f"/api/checklists/{checklist['id']}").status_code, 401)
            self.assertEqual(alice.get("/api/checklists").status_code, 401)
            self.assertEqual(self.database.checklists.count_documents({"owner_id": ObjectId(owner["_id"])}), 0)
            self.assertEqual(alice.post("/api/auth/login", json={"username": "alice", "password": self.password}).status_code, 401)

    def test_list_pagination_preserves_owner_scope(self):
        with self.users() as (_, alice, brenda):
            created_ids = set()
            for index in range(21):
                response = alice.post("/api/checklists", json={**CONTENT, "title": f"Assignment {index:02d}", "items": []})
                self.assertEqual(response.status_code, 201)
                created_ids.add(response.json()["id"])
            first = alice.get("/api/checklists").json()
            self.assertEqual(len(first["checklists"]), 20)
            self.assertEqual(first["next_offset"], 20)
            second = alice.get("/api/checklists?offset=20").json()
            self.assertEqual(len(second["checklists"]), 1)
            self.assertIsNone(second["next_offset"])
            self.assertEqual({item["id"] for item in first["checklists"] + second["checklists"]}, created_ids)
            self.assertEqual(brenda.get("/api/checklists").json()["checklists"], [])
            self.assertEqual(alice.get("/api/checklists?offset=-1").status_code, 422)
