"""Opt-in real-vLLM proof, isolated from fixture-based failure tests.

Set BEFORESUBMIT_RUN_LIVE_MODEL=1 to run against the local server on port 8001.
"""

import json
import os
import unittest

import httpx

from test_accounts import AccountFixture, HEADERS
from test_checklists import update_payload

INSTRUCTIONS = "Submit a report as a PDF. Include three references. Add a short conclusion."


@unittest.skipUnless(os.environ.get("BEFORESUBMIT_RUN_LIVE_MODEL") == "1", "Real vLLM test is opt-in")
class LiveModelTests(AccountFixture):
    def test_regular_user_generates_saves_and_retrieves_after_restart(self):
        with self.api() as admin:
            self.login(admin)
            response = admin.post("/api/admin/users", json={"username": "student", "password": self.password})
            self.assertEqual(response.status_code, 201)
            with httpx.Client(base_url=admin.base_url, headers=HEADERS, trust_env=False, timeout=130) as student:
                self.login(student, "student")
                response = student.post("/api/checklists/generate", json={"title": "Live model check", "instructions": INSTRUCTIONS})
                self.assertEqual(response.status_code, 201, response.text)
                checklist = response.json()
                self.assertGreaterEqual(len(checklist["items"]), 3)
                text = " ".join(item["text"] for item in checklist["items"]).lower()
                for keyword in ("pdf", "reference", "conclusion"):
                    self.assertIn(keyword, text)
                for item in checklist["items"]:
                    self.assertIn(" ".join(item["source"].split()), " ".join(INSTRUCTIONS.split()))
                payload = update_payload(checklist)
                payload["items"][0]["completed"] = True
                response = student.put(f"/api/checklists/{checklist['id']}", json=payload)
                self.assertEqual(response.status_code, 200)
                saved = response.json()
                self.assertEqual(student.post("/api/auth/logout").status_code, 204)
                self.assertEqual(student.get(f"/api/checklists/{checklist['id']}").status_code, 401)
                self.assertEqual(student.post("/api/checklists/generate", json={"title": "Must require login", "instructions": INSTRUCTIONS}).status_code, 401)
        with self.api() as restarted:
            self.login(restarted, "student")
            response = restarted.get(f"/api/checklists/{checklist['id']}")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), saved)
            with httpx.Client(base_url=restarted.base_url, headers=HEADERS, trust_env=False) as admin:
                self.login(admin)
                self.assertEqual(restarted.post("/api/admin/users", json={"username": "unauthorized", "password": self.password}).status_code, 403)
                self.assertIsNone(self.database.users.find_one({"username": "unauthorized"}))
                self.assertEqual(admin.post("/api/admin/users", json={"username": "otherstudent", "password": self.password}).status_code, 201)
                with httpx.Client(base_url=restarted.base_url, headers=HEADERS, trust_env=False) as other:
                    self.login(other, "otherstudent")
                    self.assertEqual(other.get("/api/checklists").json()["checklists"], [])
                    self.assertEqual(other.get(f"/api/checklists/{checklist['id']}").status_code, 404)
                    self.assertEqual(other.put(f"/api/checklists/{checklist['id']}", json=update_payload(saved)).status_code, 404)
                    self.assertEqual(other.delete(f"/api/checklists/{checklist['id']}").status_code, 404)
                owner = self.database.users.find_one({"username": "student"})
                self.assertEqual(admin.delete(f"/api/admin/users/{owner['_id']}").status_code, 204)
                self.assertEqual(restarted.get(f"/api/checklists/{checklist['id']}").status_code, 401)
                self.assertEqual(restarted.post("/api/auth/login", json={"username": "student", "password": self.password}).status_code, 401)
                self.assertEqual(self.database.checklists.count_documents({"owner_id": owner["_id"]}), 0)
        print("LIVE_MODEL_RESULT " + json.dumps({
            "instructions": INSTRUCTIONS, "generation": checklist["generation"],
            "items": checklist["items"], "saved_after_restart": True,
            "logout_blocks_generation": True, "regular_user_admin_request_denied": True,
            "other_user_access_denied": True, "deletion_revokes_access_and_credentials": True,
        }))
