# Backend

FastAPI and the synchronous PyMongo driver provide the local API. Accounts use Argon2 password hashes and revocable database sessions. Checklist functionality is not implemented yet.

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

## Initial administrator

From the repository root, with MongoDB running and the Conda environment activated:

```powershell
Push-Location backend
python -m app.cli create-admin
Pop-Location
```

The command prompts for a username and a hidden password plus confirmation. Usernames are case-insensitive, 3-32 characters, and may contain letters, numbers, dots, underscores, or hyphens, starting with a letter or number. Passwords must be 10-128 characters. If an admin already exists, the command reports that and exits without prompting or changing the account. Unique indexes also prevent concurrent setup commands from creating two admins.

## Account routes

| Route | Access |
| --- | --- |
| `POST /api/auth/login` | Username/password; creates an HttpOnly session cookie |
| `GET /api/auth/me` | Valid session; returns the user and CSRF token |
| `POST /api/auth/logout` | Valid session plus CSRF token; revokes the session |
| `GET /api/admin/users` | Administrator; lists regular users |
| `POST /api/admin/users` | Administrator plus CSRF token; creates a regular user |
| `DELETE /api/admin/users/{id}` | Administrator plus CSRF token; deletes a regular user and its sessions |

Mutation requests require `X-Requested-With: BeforeSubmit`. Authenticated mutations additionally require `X-CSRF-Token` from login or `/auth/me`. Browser origins must match `ALLOWED_ORIGINS`; cross-site requests are rejected and no cross-origin access is enabled. Passwords are never returned by account routes. Sessions are stored as SHA-256 hashes of random tokens, expire after 12 hours by default, and are checked against the current user account on every protected request. Logout and deletion revoke sessions on the server, not just in the browser.

After 10 failed login attempts for the same username/client address, that combination is blocked until the 15-minute window expires. This is a basic local safeguard; proxy-aware and distributed abuse controls belong in later deployment work. Use `COOKIE_SECURE=true` for HTTPS deployment; it remains false for local HTTP. If account indexes fail during startup, account routes stay unavailable until MongoDB is fixed and the API restarts.

Later responsibilities:

- Authenticated requests to the private vLLM endpoint.
- Validation of extracted requirements and supporting passages.
- Owner-restricted persistence of checklists and completion progress.

The API binds to loopback for development. The frontend development server will proxy `/api` requests to this API, so no permissive CORS configuration is required.
