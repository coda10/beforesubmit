# Local development

The current application runs entirely on this computer. Phases 1-4 cover the foundation, accounts, checklists, and real local AI extraction. No AWS resources are needed. The model runs separately through Docker/vLLM; manual creation remains available when it is stopped.

## Prerequisites

- Conda environment `beforesubmit`, with Python 3.11 and Node.js 22.
- A local MongoDB server on `127.0.0.1:27017`. On this development machine, the existing MongoDB Windows service provides it.
- Git for the incremental development history.
- For AI extraction: Docker Desktop's Linux/GPU support and the local vLLM configuration in `deployment/compose.local-model.yml`.

For a new machine:

```powershell
conda env create -f environment.yml
conda activate beforesubmit
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
```

For this machine, the environment and dependencies are already installed. Each new terminal still needs `conda activate beforesubmit`.

## Start the backend

From the repository root in terminal 1:

```powershell
conda activate beforesubmit
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Optional first-time configuration:

```powershell
Copy-Item backend/.env.example backend/.env
```

Do not overwrite an existing `.env`. Defaults work with the local MongoDB service. Actual `.env` files are excluded from Git. No database password is required by this machine's existing loopback-only MongoDB service; this is a local development setup, not a cloud deployment configuration.

- API health: `http://127.0.0.1:8000/api/health`
- API documentation: `http://127.0.0.1:8000/docs`

## Start the frontend

From the repository root in terminal 2:

```powershell
conda activate beforesubmit
npm --prefix frontend run dev
```

Open `http://127.0.0.1:5173`. The app shows sign-in or restores an existing valid session. Vite proxies `/api` to the backend; browser requests do not contain MongoDB credentials.

Ports are fixed: if 8000 or 5173 is already occupied, stop the previous project process or resolve the conflict before starting another copy.

## Start the local model

```powershell
docker desktop start --detach
docker compose -f deployment/compose.local-model.yml up -d
docker compose -f deployment/compose.local-model.yml ps
```

Wait for healthy status; the first start downloads the image and model. [Model setup](../deployment/LOCAL_MODEL.md) records pinned versions and stop commands. The backend defaults to `http://127.0.0.1:8001/v1` and Qwen3-4B-Instruct-2507-FP8. If an older `.env` explicitly sets a different `VLLM_MODEL`, update that one setting to match the configured server and restart the API.

## Create the initial administrator

In an activated terminal at the repository root:

```powershell
Push-Location backend
python -m app.cli create-admin
Pop-Location
```

Choose a username and a password at the interactive prompts. Passwords are hidden and are not passed through shell arguments. The command refuses to create another administrator if one already exists. Sign in through the browser, open **Users**, and create a regular account. Usernames are case-insensitive and passwords must contain 10-128 characters. No email address is needed.

Use a separate browser profile or private window for the regular account so it does not share the administrator's session. See [the Phase 2 walkthrough](PHASE_2_VERIFICATION.md) for the access checks.

## Verify the application

The complete check, including real model inference, is:

```powershell
.\scripts\verify-local.ps1
```

It requires all local services described above. It does not modify real accounts or checklists. Use `-SkipLiveModel` only when intentionally omitting the actual inference check. For separate ordinary checks (the real-model test is skipped unless its opt-in variable is set):

From the repository root in a third activated terminal:

```powershell
python -m unittest discover -s backend/tests -v
npm --prefix frontend run test
npm --prefix frontend run build
git diff --check
```

The backend integration checks start and stop their own API processes on temporary loopback ports. They verify MongoDB health, an outage response, administrator setup, login/logout, permissions, CSRF/origin checks, deleted-account revocation, checklist ownership, source validation, pagination, revision conflicts, and real checklist persistence across an API restart. Account and checklist tests create disposable databases named `beforesubmit_test_<random-id>` and remove only those databases afterward. They do not alter real accounts or checklists.

The foundation persistence test removes only its uniquely identified temporary record; an empty `_foundation_checks` collection may remain. The outage test does not stop the shared MongoDB service. Frontend tests use simulated HTTP responses and real component interactions; backend tests exercise real processes and storage.

## Use the checklist workflow

Sign in and choose **New checklist**. If signed in as administrator, first open the **Checklists** tab. Paste instructions and give the checklist a title. **Generate checklist** calls the local model and opens supported requirements for review; **Create manually** saves an empty draft for manual entry. Edit the requirements and supporting passages, then choose **Save checklist**. Supporting passages must occur in the original instructions, allowing different whitespace from copied text. If suggestions cannot be matched, they are excluded and the interface shows a warning with their count.

Checking an item off saves its completion state immediately. Editing requirement text, passages, title, or instructions requires **Save checklist**. Unsaved work prompts before leaving or signing out. If another tab has saved a newer version, reload the saved version before making further changes.

The [current local walkthrough](LOCAL_VERIFICATION.md) includes generation, access checks, and a restart check. The earlier [Phase 3 walkthrough](PHASE_3_VERIFICATION.md) documents manual creation.

With both development servers running, also check:

```powershell
Invoke-RestMethod http://127.0.0.1:5173/api/health
```

Expected values are `status: healthy` and `database: connected`. This health route remains public for local diagnostics; account information requires a valid session.

If the backend is unavailable, account actions show a connection error. Restart the backend and retry. If MongoDB was unavailable when the API started, restart the API after restoring MongoDB so account indexes are initialized. Do not stop a shared MongoDB service just to test an outage; the isolated integration test covers it.

If a newly added route returns HTTP 404 while tests pass, stop and restart the project API explicitly; do not assume the reload watcher has loaded it. This was needed for the tool-managed server during Phase 3. Existing accounts, sessions, and checklists stay in MongoDB across the restart.

## Stop local development

Press Ctrl+C in each project server terminal. Stop the project model with `docker compose -f deployment/compose.local-model.yml stop`. Leave the existing MongoDB Windows service and unrelated Docker applications running if other projects use them. No cloud shutdown is required because this phase has not provisioned cloud resources.

The Vite preview command serves built static assets only. It does not provide the development API proxy or a production deployment; use the documented development command for the complete local foundation.
