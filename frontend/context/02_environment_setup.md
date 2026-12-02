# 02 — Frontend Environment Setup

## Prerequisites
- Node.js current supported **LTS** and npm; verify `node --version` and `npm --version`.
- Git, VS Code (optional), Docker Desktop for the existing PostgreSQL container, Python backend virtual environment already configured.
- Run all commands **from the IncidentIQ repository root**, not from this documentation package's directory unless it is already the repository's `frontend/` directory.

## Avoid overwriting this handoff package
If the repository already has a `frontend/` folder containing these docs, **do not** run Vite scaffolding directly into a nonempty directory without inspecting it. Recommended workflow:

```bash
# From repo root: create a temporary scaffold, then merge its app files into frontend/
npm create vite@latest frontend-scaffold -- --template react-ts
cd frontend-scaffold
npm install
cd ..
# Copy scaffold source/config files into frontend/ without overwriting README.md, docs/, designs/.
# After verifying, remove frontend-scaffold/.
```

Alternatively, if `frontend/` does not yet exist in the repository, scaffold it directly:

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

## Core dependencies

```bash
npm install react-router-dom axios lucide-react @tanstack/react-query
npm install tailwindcss @tailwindcss/vite
```

Configure the Tailwind Vite plugin in `vite.config.ts` and add `@import "tailwindcss";` to the main CSS file (Tailwind v4 approach). Follow the official [Tailwind Vite guide](https://tailwindcss.com/docs/installation/using-vite) if the installed major version differs.

Initialize shadcn/ui using its current Vite setup guide at https://ui.shadcn.com/docs/installation/vite. Confirm `@/*` TypeScript alias and Vite alias before adding components. Install only needed shadcn components (button, card, input, textarea, select, badge, table, separator, tooltip, skeleton). Optional later: React Hook Form, Zod, Sonner, Recharts; don't add packages until a feature needs them.

## Frontend environment variables
Create `frontend/.env.example` (commit this file):

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

Create `frontend/.env.local` (DO NOT commit):

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

Vite exposes `VITE_` variables in browser bundles. **Never place Gemini/Google API keys, DB passwords, or other secrets in frontend environment variables.** Ensure `.env.local` is gitignored.

## Start local services

```bash
# Terminal A, repo root
docker compose up -d postgres

# Terminal B, repo root, activate existing backend .venv first
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal C, repo root
cd frontend
npm run dev
```

Backend startup command may need adjustment to actual repository entry point. Verify `http://127.0.0.1:8000/health` and `http://localhost:5173`.

## CORS
Backend `settings.CORS_ORIGINS` should include `http://localhost:5173` and `http://127.0.0.1:5173`. Avoid wildcard CORS in production. Frontend API client should read `import.meta.env.VITE_API_BASE_URL` and normalize paths to avoid duplicate `/api/v1`.

## Completion criteria
Vite loads, Tailwind styles render, API health request works, no credentials leak into client bundle, `.env.local` ignored.
