# Frontend

React, TypeScript, and Vite provide the frontend foundation. The current screen checks API and MongoDB connectivity and explains the planned workflow. It does not generate checklists or manage accounts yet.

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
```

The build command checks TypeScript and creates `dist/`. `npm run preview` previews static assets only; it is not the full application server and does not proxy API requests. Use `npm run dev` for this phase's integrated local workflow.

Planned views:

- Username/password login and logout.
- Paste instructions and review an extracted checklist with supporting passages.
- Saved checklists with editable completion status.
- Administrator controls to create and delete regular accounts.

Database credentials and private model access belong on the Python server, never in frontend environment variables or source.
