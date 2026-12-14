# Frontend

React, TypeScript, and Vite provide the frontend. The current screens support sign-in, sign-out, session restoration, and administrator management of regular user accounts. Checklist generation is not implemented yet.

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
- An empty checklist workspace, ready for the next phase.
- Administrator controls to create and delete regular accounts.

Database credentials and private model access belong on the Python server, never in frontend environment variables or source.

Sessions use HttpOnly cookies. The frontend holds the user and CSRF token in memory and restores them through `/api/auth/me`; it does not put passwords or session credentials in localStorage. It rechecks access on window focus, when the tab becomes visible, and every 30 seconds while visible and signed in. The server denies a deleted account immediately on its next protected request.

Tests use mocked HTTP responses to exercise login, wrong credentials, logout, role-specific screens, user creation/deletion confirmation, and session revocation. Backend integration tests separately exercise real account permissions and persistence against MongoDB.
