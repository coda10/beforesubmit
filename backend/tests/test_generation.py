"""API failure/authorization checks use an explicit local HTTP model fixture."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread

from test_accounts import AccountFixture
from test_model import completion, SOURCE


@contextmanager
def model_fixture(body=None, pause=False):
    state = {"calls": 0, "body": body or completion(), "started": Event(), "release": Event()}
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            state["calls"] += 1
            state["started"].set()
            if pause:
                state["release"].wait(timeout=10)
            payload = json.dumps(state["body"]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1", state
    finally:
        state["release"].set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


class GenerationTests(AccountFixture):
    def test_validated_generation_is_saved_with_owner_and_metadata(self):
        with model_fixture() as (url, state), self.api(VLLM_BASE_URL=url) as client:
            self.assertEqual(client.post("/api/checklists/generate", json={"title": "Report", "instructions": SOURCE}).status_code, 401)
            self.assertEqual(state["calls"], 0)
            self.login(client)
            response = client.post("/api/checklists/generate", json={"title": "Report", "instructions": SOURCE})
            self.assertEqual(response.status_code, 201, response.text)
            checklist = response.json()
            self.assertEqual(checklist["generation"]["model"], "Qwen/Qwen3-4B-Instruct-2507-FP8")
            self.assertEqual(len(checklist["items"]), 1)
            self.assertFalse(checklist["items"][0]["completed"])
            self.assertEqual(client.get(f"/api/checklists/{checklist['id']}").json(), checklist)
            self.assertEqual(state["calls"], 1)

    def test_invalid_output_never_creates_a_checklist(self):
        invalid = completion([{"text": "Invented task", "source": "Not in the instructions."}])
        with model_fixture(invalid) as (url, _), self.api(VLLM_BASE_URL=url) as client:
            self.login(client)
            response = client.post("/api/checklists/generate", json={"title": "Report", "instructions": SOURCE})
            self.assertEqual(response.status_code, 502)
            self.assertEqual(self.database.checklists.count_documents({}), 0)

    def test_revoked_session_during_generation_discards_the_result(self):
        with model_fixture(pause=True) as (url, state), self.api(VLLM_BASE_URL=url) as client:
            self.login(client)
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post, "/api/checklists/generate", json={"title": "Report", "instructions": SOURCE})
                self.assertTrue(state["started"].wait(timeout=5))
                self.assertEqual(client.post("/api/auth/logout").status_code, 204)
                state["release"].set()
                response = future.result(timeout=10)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(self.database.checklists.count_documents({}), 0)

    def test_only_one_generation_runs_at_a_time(self):
        with model_fixture(pause=True) as (url, state), self.api(VLLM_BASE_URL=url) as client:
            self.login(client)
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(client.post, "/api/checklists/generate", json={"title": "Report", "instructions": SOURCE})
                self.assertTrue(state["started"].wait(timeout=5))
                response = client.post("/api/checklists/generate", json={"title": "Report", "instructions": SOURCE})
                self.assertEqual(response.status_code, 429)
                state["release"].set()
                self.assertEqual(future.result(timeout=10).status_code, 201)
            self.assertEqual(state["calls"], 1)
