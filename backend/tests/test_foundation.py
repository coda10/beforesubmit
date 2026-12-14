"""Integration checks against a real local MongoDB and real API processes.

Run from the repository root:
    python -m unittest discover -s backend/tests -v
"""

from contextlib import contextmanager
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
from uuid import uuid4

import httpx
from pymongo import MongoClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.config import Settings  # noqa: E402


@contextmanager
def running_api(**overrides):
    # Let the OS choose a free loopback port for each isolated test process.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    environment = os.environ.copy()
    environment.update(overrides)
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", str(BACKEND),
         "--host", "127.0.0.1", "--port", str(port)],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}/api/health"
    try:
        with httpx.Client(trust_env=False, timeout=2) as client:
            deadline = time.monotonic() + 15
            while True:
                if process.poll() is not None:
                    raise RuntimeError("Test API exited before becoming ready")
                try:
                    # HTTP 503 is also ready: the outage test expects it.
                    client.get(url)
                    break
                except httpx.TransportError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Test API did not become ready within 15 seconds")
                    time.sleep(0.1)
            yield client, url
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


class FoundationTests(unittest.TestCase):
    def test_health_reaches_real_mongodb(self):
        with running_api() as (client, url):
            response = client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"status": "healthy", "database": "connected"})

    def test_unavailable_database_returns_503_without_connection_details(self):
        # Simulate an unavailable database without stopping the user's service.
        with running_api(
            MONGODB_URI="mongodb://127.0.0.1:1",
            MONGODB_TIMEOUT_MS="100",
        ) as (client, url):
            response = client.get(url)
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"status": "degraded", "database": "disconnected"})
            self.assertNotIn("mongodb://", response.text)
            self.assertNotIn("127.0.0.1", response.text)

    def test_database_record_survives_api_process_restart(self):
        settings = Settings()
        marker = {"_id": f"phase-one-{uuid4()}", "purpose": "temporary foundation check"}
        with MongoClient(
            settings.mongodb_uri.get_secret_value(),
            serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
        ) as mongo:
            records = mongo[settings.mongodb_database]["_foundation_checks"]
            try:
                with running_api() as (client, url):
                    self.assertEqual(client.get(url).status_code, 200)
                    records.insert_one(marker)
                # The first API process is stopped before a new one starts.
                with running_api() as (client, url):
                    self.assertEqual(client.get(url).status_code, 200)
                    self.assertEqual(records.find_one({"_id": marker["_id"]}), marker)
            finally:
                # Remove only this test's uniquely identified temporary record.
                records.delete_one({"_id": marker["_id"]})


if __name__ == "__main__":
    unittest.main()
