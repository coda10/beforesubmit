# BeforeSubmit

BeforeSubmit helps college students turn assignment instructions into an editable submission checklist so they can catch overlooked requirements before handing in their work.

## Proposal

A student may finish an assignment but still miss a required file, format, or demonstration buried in the instructions. The student pastes instructions they are permitted to share, and an AI model extracts checklist items with supporting passages from the original text. The student reviews and edits the checklist, saves it, and returns later to mark requirements complete.

For example, instructions requiring a repository link, a five-minute video, and an AI-use disclosure become three checklist items with their source passages. Completion is reported by the student; the application does not automatically grade their work.

The first version will request assignment instructions only, without completed student work, grades, email addresses, or school credentials. Users should remove personal details before pasting text.

## Status

Phases 1-4 and the AWS deployment are implemented. The application is live at **[BeforeSubmit](https://beforesubmit.3.16.203.8.sslip.io)** in Ohio (`us-east-2`). Your existing administrator username/password are preserved; regular development users and checklists were not copied.

The deployed HTTPS workflow passed 33 checks covering account management, regular-user login, source-supported AI generation, ownership, restart persistence, logout, account-deletion revocation, and private database/model boundaries. Four further cloud checks verify first-admin CLI setup in a disposable database. The cloud CPU model recovered all three requirements in a short synthetic sample: the first request took 27.204 seconds a warm repeat took 19.346 seconds and final acceptance generation took 18.825 seconds. See [cloud verification and limitations](docs/AWS_VERIFICATION.md). The user's administrator password-login/browser walkthrough remains to be completed before recording.

## Architecture direction

- **React frontend:** provides sign-in, sign-out, administrator user management, and the personal checklist workflow.
- **Python backend:** enforces authentication, administrator permissions, checklist ownership, source-passage validation, revision-based updates, and access to the configured model.
- **MongoDB:** stores accounts, password hashes, session-token hashes, login-attempt counters, checklists, and completion progress. AWS MongoDB is bound to loopback on the private application instance. Local development retains its separate private `.env` configuration and data.
- **vLLM in Docker:** the private AWS CPU host serves pinned Qwen3-0.6B. The development computer retains its separately verified GPU Qwen3-4B-Instruct-2507-FP8 configuration.

For development, the browser reaches Vite on `127.0.0.1:5173`, which proxies `/api` to FastAPI on `127.0.0.1:8000`; FastAPI connects to the configured MongoDB endpoint. The default is `127.0.0.1:27017`; actual remote credentials belong only in ignored `backend/.env`. The AWS deployment serves compiled React through public HTTPS/Nginx and connects to private API/database/model services. Users need only a browser.

```mermaid
flowchart LR
    Browser -->|localhost:5173| React
    React -->|/api proxy| FastAPI
    FastAPI -->|Authentication, ownership, saved work| MongoDB
    FastAPI -->|localhost:8001/v1| vLLM
    vLLM -->|Structured requirements| FastAPI
```

The frontend, API, and model currently run on this computer; MongoDB is configurable and currently remote on this machine. The model's Docker port is published only on loopback; the browser does not connect to it or the database. See [the architecture and request trace](docs/ARCHITECTURE.md) for boundaries and the later AWS requirements.

## Repository structure

```text
frontend/               React, TypeScript, and Vite
  src/                  Account and checklist screens, styles, interaction tests
backend/                FastAPI and MongoDB configuration
  app/                  API, accounts, sessions, checklists, setup, configuration
  tests/                Foundation, account, and checklist integration checks
deployment/             AWS and private vLLM deployment notes
docs/                   Project discussion and documentation
scripts/                Repeatable local verification
environment.yml         Local Python and Node.js environment definition
```

## Run locally

```powershell
conda env create -f environment.yml
conda activate beforesubmit
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
```

Skip environment creation if `beforesubmit` already exists. With the configured MongoDB reachable, start the API in one activated terminal:

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

In another activated terminal:

```powershell
npm --prefix frontend run dev
```

Open `http://127.0.0.1:5173`. See [local development and verification](docs/LOCAL_DEVELOPMENT.md) for configuration, test commands, and shutdown steps.

For AI generation, start the local model service too:

```powershell
docker desktop start --detach
docker compose -f deployment/compose.local-model.yml up -d
docker compose -f deployment/compose.local-model.yml ps
```

Wait for the model service to become healthy. Its first start downloads a large container image and model weights; later starts reuse cached files. See [model setup and shutdown](deployment/LOCAL_MODEL.md). The application can still create manual checklists when the model is unavailable.

## Create the initial administrator

With the environment activated, from the repository root:

```powershell
Push-Location backend
python -m app.cli create-admin
Pop-Location
```

Enter your chosen username, password, and password confirmation at the prompts. Password entry is hidden. The command creates one administrator with a hashed password; running it again reports that an administrator already exists and leaves it unchanged. Passwords must contain 10-128 characters. There is no self-registration or email step. Sign in as the administrator and open **Users** to create regular accounts.

See [Phase 2 verification](docs/PHASE_2_VERIFICATION.md) for recorded results and a manual two-session walkthrough.

## Use checklists

Sign in and choose **New checklist** (administrators can switch to the **Checklists** tab). Enter a title and paste non-sensitive assignment instructions. Choose **Generate checklist** to draft requirements through the local model, or **Create manually** to enter them yourself. Review and edit the requirements and quotations, then choose **Save checklist**.

Completion checkboxes save immediately. Return to the checklist list to reopen saved work and progress. Only the owner can access a checklist; administrator status does not grant access to another user's work. A conflicting save from another tab requires reloading rather than overwriting newer changes.

Only suggestions with passages found in the instructions are retained. If unsupported suggestions are excluded, the interface says how many. Review the original instructions for omissions; a matched quotation does not prove that the model interpreted it correctly or captured every requirement. Extraction errors retain the pasted input and offer manual creation. Automatic extraction accepts up to 12,000 characters; manual instructions allow up to 20,000.

The current extractor asks the model to select numbered requirement passages. The backend uses each selected passage's exact wording for its editable checklist item and supporting quotation. This keeps the small CPU model from inventing citations or rewriting instructions into unsupported advice. Review and edit items as needed, especially when one sentence contains several obligations. Both longer demo assignments passed through the AWS API in about 11 seconds each; see [the recorded regression](docs/AWS_DEMO_REGRESSION.json).

See [local verification and the browser walkthrough](docs/LOCAL_VERIFICATION.md) for current evidence. [Phase 3 verification](docs/PHASE_3_VERIFICATION.md) records the earlier manual-workflow milestone.

## Verify locally

With the frontend, API, MongoDB, and model running:

```powershell
.\scripts\verify-local.ps1
```

The script keeps disposable test accounts/databases on the local MongoDB service, includes actual model inference, and checks restart persistence, ownership, account deletion, failure handling, frontend interactions, and the production build. The running-app health check uses the application's configured database. It does not replace your browser walkthrough. `-SkipLiveModel` explicitly skips the real-model check when only ordinary regression tests are needed.

## AWS deployment

The assignment targets Ohio (`us-east-2`) using the dedicated AWS CLI profile. See [deployment and cleanup commands](deployment/AWS_DEPLOYMENT.md), [current AWS verification status](docs/AWS_VERIFICATION.md), and [the five-minute video outline](docs/VIDEO_WALKTHROUGH.md). Deployment scripts being committed does not mean the app is deployed: use the verification status and actual recorded cloud results.

The final submission report is available as a [PDF](output/pdf/DA510_BeforeSubmit_Final_Report.pdf) and an [editable Word document](output/documents/DA510_BeforeSubmit_Final_Report.docx).

## Development

Implement and verify the project in meaningful increments, committing and pushing each completed step. Keep secrets, local environments, generated dependencies, and runtime data out of Git.

See [the discussion record](docs/PROJECT_DISCUSSION.md) for product scope, course requirements, and open decisions. That record captures the discussion as of December 14, 2026; this README describes the current repository state.

## AI use

OpenAI Codex has assisted with reviewing the assignment, researching and discussing the product idea, documenting the project, creating the development environment, implementing the React/FastAPI/MongoDB application and vLLM integration, selecting and testing models, deploying and verifying AWS infrastructure through the CLI, drafting the submission report, and preparing verification, fixes, documentation, and incremental commits. The student reviews the implementation/report and prepares the final submission and demonstration.
