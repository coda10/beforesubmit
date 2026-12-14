# Local development

Phase 1 runs entirely on this computer. No AWS resources or model server are needed yet.

## Prerequisites

- Conda environment `beforesubmit`, with Python 3.11 and Node.js 22.
- A local MongoDB server on `127.0.0.1:27017`. On this development machine, the existing MongoDB Windows service provides it.
- Git for the incremental development history.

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

Open `http://127.0.0.1:5173`. The connection panel checks `/api/health` through Vite's development proxy. The server reports whether MongoDB responds. Browser requests do not contain MongoDB credentials.

Ports are fixed: if 8000 or 5173 is already occupied, stop the previous project process or resolve the conflict before starting another copy.

## Verify the foundation

From the repository root in a third activated terminal:

```powershell
python -m unittest discover -s backend/tests -v
npm --prefix frontend run build
git diff --check
```

The backend integration checks start and stop their own API processes on temporary loopback ports. They verify a real MongoDB connection, a controlled database-outage response, and persistence of a temporary MongoDB record across an API process restart. The outage test does not stop the existing MongoDB service. The persistence test deletes only its own uniquely identified record afterward; an empty `_foundation_checks` collection may remain.

This verifies the storage foundation, not saving actual user checklists or account security. Those arrive in later phases.

With both development servers running, also check:

```powershell
Invoke-RestMethod http://127.0.0.1:5173/api/health
```

Expected values are `status: healthy` and `database: connected`. In the browser, the panel should show **Your local setup is connected**. Use **Check connection again** to repeat the request.

To manually check an unavailable API, stop only this project's backend with Ctrl+C and click the connection button; the panel should show an API connection problem. Restart the backend and check again. Do not stop a shared MongoDB service just to test an outage; the isolated integration test covers the API's database-outage response.

## Stop local development

Press Ctrl+C in each project server terminal. Leave the existing MongoDB Windows service running if other projects use it. No cloud shutdown is required because this phase has not provisioned cloud resources.

The Vite preview command serves built static assets only. It does not provide the development API proxy or a production deployment; use the documented development command for the complete local foundation.
