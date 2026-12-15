# Backend

FastAPI and the synchronous PyMongo driver provide the local API. Accounts use Argon2 password hashes and revocable database sessions. Checklists are persisted with owner checks and revision-based update protection. Automatic extraction calls a separately running local vLLM server.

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

For remote MongoDB, put the real connection in `MONGODB_URI` inside the ignored `backend/.env`. Never put credentials in `.env.example` or use `mongo_online` as an application setting. Percent-encode reserved characters in URI credentials. Switching database connections does not migrate existing accounts or saved work; create the initial administrator separately if the new database is empty. See `docs/LOCAL_DEVELOPMENT.md` for this machine's verified connection switch and test isolation.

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

## Checklist routes

All checklist routes require a valid session. Mutations also require the standard custom header and CSRF token described above.

| Route | Behavior |
| --- | --- |
| `POST /api/checklists` | Save a draft with title, instructions, and optional manual items |
| `POST /api/checklists/generate` | Extract requirements through vLLM, validate them, and save an owned draft for review |
| `GET /api/checklists?offset=0` | List the owner's checklists, 20 at a time, with progress counts and `next_offset` |
| `GET /api/checklists/{id}` | Return an owned checklist with content, revision, and timestamps |
| `PUT /api/checklists/{id}` | Replace editable content only if the submitted revision matches |
| `DELETE /api/checklists/{id}` | Delete an owned checklist |

Each item has a UUID, requirement text, supporting passage, and completion flag. Supporting passages must occur in the supplied instructions, allowing differences in whitespace from copied PDF text. Limits are 120 title characters, 20,000 instruction characters, 100 items, 500 characters per requirement, and 2,000 per passage. Unknown fields and duplicate item IDs are rejected. Ownership comes only from the authenticated session, never from submitted fields. Administrators cannot read another user's work. Foreign and missing IDs both return HTTP 404. Stale updates return HTTP 409 instead of overwriting newer work.

Deleting a regular account also removes its owned checklists in the normal deletion flow. Existing session checks prevent access after account deletion even if a cleanup operation fails.

## Model extraction

Start the separate server with the [local model instructions](../deployment/LOCAL_MODEL.md). Generation sends only assignment instructions plus the extraction prompt to the configured model endpoint. The browser cannot select an endpoint, model, credentials, or owner.

The client requests structured JSON and checks model identity, completion status, item schema, and every supporting quotation. It accepts at most 12,000 instruction characters and requests up to 3,072 output tokens by default. The context window is 8,192 tokens. Model actions and quotations are each limited to 240 characters to encourage concise results. Unsupported suggestions are omitted and counted in metadata; the interface explicitly warns when this happens. A failed/truncated response, or a response with no supported requirements, does not create a checklist and never falls back to fake output. The manual creation route remains available.

The API allows one active generation per process for this local GPU setup. It rechecks authentication after the model response so a session revoked while waiting cannot save or receive the result. Successful drafts retain model name, request ID, application-to-vLLM elapsed milliseconds, and token counts. Editing retains this original generation metadata. User instructions and generated content are not logged by the client.

Model-client and generation failure tests use clearly identified HTTP fixtures. The separate opt-in real-model test runs the authenticated workflow against the actual local vLLM server and checks saved work after an API restart; see the final verification documentation for measured results.

The API binds to loopback for development. The frontend development server will proxy `/api` requests to this API, so no permissive CORS configuration is required.
