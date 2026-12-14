# Backend

FastAPI and the synchronous PyMongo driver provide the local API foundation. The MongoDB health route runs in FastAPI's thread pool. Account and checklist functionality are not implemented yet.

## Run locally

From the repository root, with a local MongoDB server listening on `127.0.0.1:27017`:

```powershell
conda activate beforesubmit
python -m pip install -r backend/requirements-dev.txt
Copy-Item backend/.env.example backend/.env
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Copy the example only on first setup; do not overwrite an existing `.env`. The API also runs with local defaults without this file. Configuration is loaded from `backend/.env` regardless of the current working directory, with environment variables taking precedence.

Open `http://127.0.0.1:8000/docs` for the API documentation. `GET /api/health` returns HTTP 200 with `healthy`/`connected` when MongoDB responds, or HTTP 503 with `degraded`/`disconnected` when it is unavailable. It does not expose credentials or database error details.

The database name defaults to `beforesubmit`. A health ping does not create collections or write application data. Keep local MongoDB bound to loopback; AWS provisioning is outside this phase.

Planned responsibilities:

- Username/password authentication with hashed passwords and revocable sessions.
- A one-time initial-administrator setup command.
- Server-enforced administrator account creation and deletion.
- Authenticated requests to the private vLLM endpoint.
- Validation of extracted requirements and supporting passages.
- Owner-restricted persistence of checklists and completion progress.

The API binds to loopback for development. The frontend development server will proxy `/api` requests to this API, so no permissive CORS configuration is required.
