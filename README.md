# BeforeSubmit

BeforeSubmit helps college students turn assignment instructions into an editable submission checklist so they can catch overlooked requirements before handing in their work.

## Proposal

A student may finish an assignment but still miss a required file, format, or demonstration buried in the instructions. The student pastes instructions they are permitted to share, and an AI model extracts checklist items with supporting passages from the original text. The student reviews and edits the checklist, saves it, and returns later to mark requirements complete.

For example, instructions requiring a repository link, a five-minute video, and an AI-use disclosure become three checklist items with their source passages. Completion is reported by the student; the application does not automatically grade their work.

The first version will request assignment instructions only, without completed student work, grades, email addresses, or school credentials. Users should remove personal details before pasting text.

## Status

Phases 1 and 2 are implemented locally: React/TypeScript frontend, FastAPI backend, MongoDB storage, an initial-administrator command, login/logout, and administrator management of regular users. Checklist generation, saved user work, vLLM, and AWS deployment are not implemented yet.

## Architecture direction

- **React frontend:** provides sign-in, sign-out, and administrator user management. Checklist views follow in the next phase.
- **Python backend:** enforces authentication and administrator permissions. Checklist ownership and access to the model follow later.
- **MongoDB:** stores accounts, password hashes, session-token hashes, and login-attempt counters locally. It will also store checklists and progress. Its later AWS deployment must remain private.
- **Private vLLM server on AWS:** serves an open-weight model through an OpenAI-compatible endpoint.

For local development, the browser reaches Vite on `127.0.0.1:5173`, which proxies `/api` to FastAPI on `127.0.0.1:8000`; FastAPI connects to MongoDB on `127.0.0.1:27017`. The later cloud application will provide cross-device access without requiring students to run the model or database themselves. AWS configuration and vLLM feasibility on the allowed hardware remain pending.

## Repository structure

```text
frontend/               React, TypeScript, and Vite
  src/                  Account screens, styles, and interaction tests
backend/                FastAPI and MongoDB configuration
  app/                  API, accounts, sessions, setup command, configuration
  tests/                Foundation and account integration checks
deployment/             AWS and private vLLM deployment notes
docs/                   Project discussion and documentation
environment.yml         Local Python and Node.js environment definition
```

## Run locally

```powershell
conda env create -f environment.yml
conda activate beforesubmit
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
```

Skip environment creation if `beforesubmit` already exists. With MongoDB running locally, start the API in one activated terminal:

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

In another activated terminal:

```powershell
npm --prefix frontend run dev
```

Open `http://127.0.0.1:5173`. See [local development and verification](docs/LOCAL_DEVELOPMENT.md) for configuration, test commands, and shutdown steps.

## Create the initial administrator

With the environment activated, from the repository root:

```powershell
Push-Location backend
python -m app.cli create-admin
Pop-Location
```

Enter your chosen username, password, and password confirmation at the prompts. Password entry is hidden. The command creates one administrator with a hashed password; running it again reports that an administrator already exists and leaves it unchanged. Passwords must contain 10-128 characters. There is no self-registration or email step. Sign in as the administrator and open **Users** to create regular accounts.

See [Phase 2 verification](docs/PHASE_2_VERIFICATION.md) for recorded results and a manual two-session walkthrough.

## Development

Implement and verify the project in meaningful increments, committing and pushing each completed step. Keep secrets, local environments, generated dependencies, and runtime data out of Git.

See [the discussion record](docs/PROJECT_DISCUSSION.md) for product scope, course requirements, and open decisions. That record captures the discussion as of December 14, 2026; this README describes the current repository state.

## AI use

OpenAI Codex has assisted with reviewing the assignment, researching and discussing the product idea, documenting the project, creating the development environment, implementing the local React/FastAPI/MongoDB foundation and account workflow, and preparing tests, fixes, and incremental commits. This disclosure will be updated as implementation progresses.
