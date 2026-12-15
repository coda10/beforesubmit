# Local architecture

The frontend, API, and model run on one development computer. MongoDB is configurable; this machine switched to a user-provided remote connection on December 15, 2026. The application has not been deployed to AWS, and the remote database's provider/private-network compliance has not been established.

```mermaid
flowchart LR
    B[Browser] -->|HTTP localhost:5173| F[React / Vite]
    F -->|Proxy /api to localhost:8000| A[Python / FastAPI]
    A -->|Account, session, ownership checks| D[(Configured MongoDB endpoint)]
    A -->|Authenticated generation only| M[vLLM in Docker localhost:8001]
    M -->|Structured JSON| A
    A -->|Validate quotes, recheck session, save owned draft| D
    A -->|Checklist to review and edit| F
```

## Request trace

1. The signed-in browser submits a title and assignment instructions to `/api/checklists/generate` with the HttpOnly session cookie and the in-memory CSRF token.
2. Vite forwards `/api` requests to FastAPI. The backend verifies the request origin, custom header, session expiry, current account, and CSRF token against MongoDB.
3. The single-request generation gate admits one request per application process. FastAPI sends the instructions and extraction prompt to vLLM's `/v1/chat/completions` endpoint with a JSON schema.
4. The backend validates model identity, completion status, item shape, and every quotation against the supplied instructions. It checks the session again before saving, since logout or deletion could have occurred during inference.
5. MongoDB stores a checklist owned by the authenticated user, its revision, and model measurement metadata. The frontend opens the draft for review and editing. The user saves edits explicitly; completion checkboxes save immediately.

The browser never connects directly to MongoDB or vLLM. Model selection, endpoint configuration, and optional credentials are backend settings. The model has no tools or database access. Application logging does not record prompts or generated contents; Docker request-content logging and usage telemetry are disabled.

## Local boundaries and later deployment

Vite and FastAPI bind to loopback. The Docker model port is published as `127.0.0.1:8001:8000`. The existing local MongoDB service remains on `127.0.0.1:27017` for disposable regression-test databases and retained local data; the running application now uses the remote URI from its private `.env`. Other software on this computer can reach the loopback services; this is not isolation from local programs. A successful remote connection test does not establish AWS hosting or private network access.

For the later AWS deployment, the application must provide the public entry point over HTTPS, while MongoDB and vLLM remain on private endpoints reachable by the application. Secure cookies, permitted origins, proxy identity handling, free-tier hardware feasibility, and charge shutdown instructions must be validated for that deployment. The current local GPU measurement does not establish AWS performance or free-tier eligibility.
