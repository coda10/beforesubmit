# Frontend

React, TypeScript, and Vite provide the frontend. Current screens support accounts, administrator user management, and manually prepared checklists. AI extraction is not implemented yet.

## Run locally

From the repository root, with Node.js 22 available through the Conda environment:

```powershell
conda activate beforesubmit
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. Run the Python API on `127.0.0.1:8000` in another terminal. Vite proxies `/api` to it; the browser does not connect directly to MongoDB.

```powershell
npm run build
npm run test
```

The build command checks TypeScript and creates `dist/`. `npm run preview` previews static assets only; it is not the full application server and does not proxy API requests. Use `npm run dev` for this phase's integrated local workflow.

Current views:

- Username/password login and logout.
- Personal checklist list with progress counts and pagination.
- New checklist form for pasting assignment instructions.
- Checklist editor for title, instructions, requirements, and supporting passages.
- Checklist view with expandable passages and completion checkboxes that save immediately.
- Administrator controls to create and delete regular accounts.

Database credentials and private model access belong on the Python server, never in frontend environment variables or source.

Sessions use HttpOnly cookies. The frontend holds the user and CSRF token in memory and restores them through `/api/auth/me`; it does not put passwords or session credentials in localStorage. It rechecks access on window focus, when the tab becomes visible, and every 30 seconds while visible and signed in. The server denies a deleted account immediately on its next protected request.

Tests use mocked HTTP responses to exercise login, wrong credentials, logout, role-specific screens, user creation/deletion confirmation, and session revocation. Backend integration tests separately exercise real account permissions and persistence against MongoDB.

Checklist text edits require **Save checklist**. Completion checkboxes save progress immediately and show a saved status. Unsaved drafts prompt before leaving, signing out, or changing the admin workspace tab. Supporting passages are checked against the supplied instructions by the server. Conflicting edits from another tab require reloading rather than silently overwriting saved progress. Checklist deletion requires explicit confirmation.

Checklist interaction tests cover create/edit/save/reopen, progress saving, rejected passages, revision conflicts, unsaved changes, and deletion confirmation. The current item entry is manual; the UI does not present a simulated model result.
