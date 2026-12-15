# Application architecture

BeforeSubmit is deployed on AWS in Ohio. A public Nginx server serves compiled React over HTTPS and proxies `/api` to private FastAPI. MongoDB runs on the private application host and binds to loopback. A separate private CPU vLLM host serves Qwen3-0.6B, reachable only from the application's security group. See [actual AWS verification](AWS_VERIFICATION.md) and [deployment details](../deployment/AWS_DEPLOYMENT.md).

Local development remains separate: the frontend, API and GPU model run on one development computer, and its MongoDB endpoint is configurable through a private `.env`. The diagram below describes that development setup.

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
2. Nginx (AWS) or Vite (development) forwards `/api` requests to FastAPI. The backend verifies the request origin, custom header, session expiry, current account, and CSRF token against MongoDB.
3. The single-request generation gate admits one request per application process. FastAPI sends the instructions and extraction prompt to vLLM's `/v1/chat/completions` endpoint with a JSON schema.
4. The backend validates model identity, completion status, item shape, and every quotation against the supplied instructions. It checks the session again before saving, since logout or deletion could have occurred during inference.
5. MongoDB stores a checklist owned by the authenticated user, its revision, and model measurement metadata. The frontend opens the draft for review and editing. The user saves edits explicitly; completion checkboxes save immediately.

The browser never connects directly to MongoDB or vLLM. Model selection, endpoint configuration, and optional credentials are backend settings. The model has no tools or database access. Application logging does not record prompts or generated contents; Docker request-content logging and usage telemetry are disabled.

## Development and deployed boundaries

Vite and FastAPI bind to loopback. The Docker model port is published as `127.0.0.1:8001:8000`. The existing local MongoDB service remains on `127.0.0.1:27017` for disposable regression-test databases and retained local data; the running application now uses the remote URI from its private `.env`. Other software on this computer can reach the loopback services; this is not isolation from local programs. A successful remote connection test does not establish AWS hosting or private network access.

The AWS deployment provides public HTTPS with secure cookies, an exact allowed origin and trusted proxy headers. Neither application/database nor model instances have public IPs; the database/model APIs are not exposed through Nginx. The public server provides private-subnet outbound access without a managed NAT Gateway. Cloud authentication, ownership, restart persistence, deletion revocation, private boundaries and actual model generation have passed verification. Separate local and AWS measurements are recorded; local GPU timing is not presented as cloud performance. Account credits and actual charges remain distinct from hardware's free-tier-eligible label.
