"""Client validation/failure tests use HTTP fixtures, not real-inference evidence."""

import json
import unittest

import httpx
from fastapi import HTTPException

from test_foundation import BACKEND  # Ensures app is importable from repo root.
from app.config import Settings
from app.model import extract_requirements

SOURCE = "Submit a report as a PDF. Include three references."
ITEMS = [{"text": "Submit a PDF report", "source": "Submit a report as a PDF."}]


def completion(items=ITEMS, finish_reason="stop", model="Qwen/Qwen3-4B-Instruct-2507-FP8"):
    return {"model": model, "choices": [{"finish_reason": finish_reason,
             "message": {"content": json.dumps({"items": items})}}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 40}}


class ModelClientTests(unittest.TestCase):
    def extract(self, body=None, status=200, instructions=SOURCE):
        transport = httpx.MockTransport(lambda request: httpx.Response(status, json=body or completion()))
        return extract_requirements("Report", instructions, Settings(), transport=transport)

    def test_request_schema_and_validated_items(self):
        def respond(request):
            self.assertEqual(str(request.url), "http://127.0.0.1:8001/v1/chat/completions")
            payload = json.loads(request.content)
            self.assertIn(SOURCE, payload["messages"][1]["content"])
            self.assertIn("BEGIN_ASSIGNMENT_", payload["messages"][1]["content"])
            self.assertEqual(payload["response_format"]["type"], "json_schema")
            self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
            self.assertNotIn("Authorization", request.headers)
            return httpx.Response(200, json=completion())
        items, metadata = extract_requirements("Report", SOURCE, Settings(), transport=httpx.MockTransport(respond))
        self.assertEqual(items[0]["source"], ITEMS[0]["source"])
        self.assertFalse(items[0]["completed"])
        self.assertTrue(items[0]["id"])
        self.assertEqual(metadata["model"], "Qwen/Qwen3-4B-Instruct-2507-FP8")
        self.assertEqual(metadata["completion_tokens"], 40)

    def test_invalid_output_is_rejected_without_fabricated_fallback(self):
        cases = [
            completion([{"text": "Invented task", "source": "Not in the instructions."}]),
            completion(finish_reason="length"),
            completion(model="different-model"),
            {"model": "Qwen/Qwen3-4B-Instruct-2507-FP8", "choices": []},
            completion([{"text": "Task", "source": SOURCE, "role": "admin"}]),
        ]
        for body in cases:
            with self.subTest(body=body), self.assertRaises(HTTPException) as caught:
                self.extract(body)
            self.assertEqual(caught.exception.status_code, 502)

    def test_empty_requirements_and_oversized_input_are_actionable(self):
        with self.assertRaises(HTTPException) as caught:
            self.extract(completion([]))
        self.assertEqual(caught.exception.status_code, 422)
        with self.assertRaises(HTTPException) as caught:
            self.extract(instructions="a" * 12001)
        self.assertEqual(caught.exception.status_code, 422)

    def test_server_errors_and_timeout_are_handled(self):
        for status, expected in [(400, 422), (401, 503), (429, 503), (500, 503)]:
            with self.subTest(status=status), self.assertRaises(HTTPException) as caught:
                self.extract(status=status)
            self.assertEqual(caught.exception.status_code, expected)
        for error, expected in [(httpx.ReadTimeout("timeout"), 504), (httpx.ConnectError("offline"), 503)]:
            def fail(request):
                raise error
            with self.assertRaises(HTTPException) as caught:
                extract_requirements("Report", SOURCE, Settings(), transport=httpx.MockTransport(fail))
            self.assertEqual(caught.exception.status_code, expected)

    def test_duplicate_items_are_removed_and_bad_usage_is_ignored(self):
        body = completion(ITEMS * 2)
        body["usage"] = "not usage data"
        items, metadata = self.extract(body)
        self.assertEqual(len(items), 1)
        self.assertIsNone(metadata["prompt_tokens"])

    def test_unsupported_suggestions_are_omitted_and_counted(self):
        items, metadata = self.extract(completion(ITEMS + [{"text": "Invented task", "source": "Not in the instructions."}]))
        self.assertEqual(len(items), 1)
        self.assertEqual(metadata["omitted_items"], 1)
        self.assertEqual(items[0]["source"], ITEMS[0]["source"])
