# Notes to Action

Paste raw meeting notes in, get a checklist out. A local LLM (via [Ollama](https://ollama.com)) reads the notes and extracts a meeting title plus a list of action items — each with a task, owner, deadline (if stated), and a confidence level — with an optional one-click push of selected items into Google Tasks.

Personal, single-user, runs entirely on localhost. The only thing that ever leaves your machine is an optional push to `tasks.googleapis.com`.

## How it works

Two independent projects, no shared install step:

- **`backend/`** — Python + FastAPI. Runs a two-pass pipeline against a local Ollama model: an `extract` pass (generous about what counts as an action item) followed by a `verify` pass (drops unsupported guesses, adds anything missed).
- **`frontend/`** — React + Vite + TypeScript. Redux Toolkit + RTK Query for state, MUI for UI.

The backend serves the built frontend itself in production — there's no separate frontend server outside of local development.

## Prerequisites

- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)** — manages the backend's virtualenv and dependencies
- **Node.js 20+** and **npm**
- **[Ollama](https://ollama.com)** running locally, with a model pulled:
  ```bash
  ollama pull gemma3:1b
  ```
  (Or any other model — set `OLLAMA_MODEL` accordingly. `gemma3:1b` is the default because it's small and fast; it's also small enough to have a few documented quirks the backend works around, see `backend/app/services/ollama_client.py`.)
- **Postgres**, running locally and reachable. The backend won't start without it — it stores the connected Google credential (see [Google Tasks setup](#google-tasks-setup) below), and `DATABASE_URL` has no default.
- A Google Cloud project with the Tasks API enabled and a **Web application** OAuth client, for the "push to Google Tasks" feature — see [Google Tasks setup](#google-tasks-setup) below. Also required at startup (no default `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`), even if you don't end up using the push feature.

## Quick start

Create the database once (any Postgres will do — this assumes a local install):

```bash
createdb notes_to_action
```

Then set up `backend/.env` — see [Backend setup](#backend-setup) and [Google Tasks setup](#google-tasks-setup) below for what each variable needs to be before the server will boot.

Two ways to run it:

### 1. Dev mode (hot reload)

Two terminals, both running at once:

```bash
# terminal 1 — backend
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 3000

# terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. Vite proxies `/api/*` requests to the backend on `:3000` (see `frontend/vite.config.ts`).

### 2. Plain run (single process)

Build the frontend once, then run the backend, which serves the built assets itself:

```bash
cd frontend
npm install
npm run build

cd ../backend
uv sync
uv run python -m app.main
```

Open **http://localhost:3000**.

## Backend setup

```bash
cd backend
uv sync
```

This creates `.venv/` and installs everything from `pyproject.toml` / `uv.lock`.

**Commands:**

| Command | What it does |
|---|---|
| `uv run uvicorn app.main:app --reload --port 3000` | Dev server with autoreload |
| `uv run python -m app.main` | Run once, no reload (reads `PORT` from env) |
| `uv run cli.py sample-notes.txt` | Run the extraction pipeline standalone, no server — useful for iterating on prompts without the UI |

**Environment variables** (case-insensitive, loadable from `backend/.env`):

Optional, have defaults:

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `3000` | Port the backend listens on |
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Where to reach Ollama |
| `OLLAMA_MODEL` | `gemma3:1b` | Which local model to use |
| `FRONTEND_URL` | `http://localhost:5173` | Where the Google OAuth callback sends your browser back to |

Required — the backend fails fast at startup if any are missing:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres DSN, e.g. `postgresql+asyncpg://user@localhost:5432/notes_to_action` |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | From a Web application OAuth client (see below) |
| `GOOGLE_REDIRECT_URI` | Must exactly match a redirect URI registered on that client, e.g. `http://localhost:3000/api/auth/google/callback` |
| `TOKEN_ENCRYPTION_KEY` | Fernet key encrypting stored Google tokens at rest — generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |

There's no automated test suite yet. `backend/sample-notes.txt` is a fixture for manually exercising the pipeline via the CLI.

### Google Tasks setup

The push-to-Google-Tasks feature needs a connected Google account. Unlike the rest of the app, this step requires the Cloud Console — but authorizing itself happens entirely in the UI, no CLI script involved.

1. In [Google Cloud Console](https://console.cloud.google.com/), create a project (or use an existing one) and enable the **Google Tasks API**.
2. Under **APIs & Services → Credentials**, create an OAuth client ID of type **Web application** (not Desktop app — this flow needs a registered redirect URI, which Desktop clients don't support).
3. Add an authorized redirect URI matching `GOOGLE_REDIRECT_URI` exactly — for local dev, `http://localhost:3000/api/auth/google/callback` (port `3000`, the backend's own origin — Google redirects there directly, never through the Vite dev proxy).
4. Copy the **Client ID** and **Client secret** into `backend/.env` as `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`. No file to download and gitignore this time.
5. Under **OAuth consent screen**, confirm the app is in **Testing** status and your Google account is listed under **Test users** — unverified apps only let listed test users complete consent.
6. Start the app and click **Connect to Google** in the header. You'll be sent to Google, asked to approve access, and redirected back — the header then shows "Google connected." The credential (access + refresh token, encrypted at rest) is stored in Postgres against a single bootstrapped application user; there's no per-browser or per-account separation yet, since this is still a single-user tool under the hood. Click **Disconnect** to revoke it locally and reconnect (e.g. to switch Google accounts).
7. Push selected action items to a new or existing Google Tasks list from the results panel — the button is disabled with a hint until step 6 is done.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

**Commands:**

| Command | What it does |
|---|---|
| `npm run dev` | Vite dev server on `:5173` with HMR, proxies `/api/*` to the backend |
| `npm run build` | Production build to `frontend/dist/` |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run lint` / `npm run lint:fix` | ESLint |
| `npm run format` / `npm run format:check` | Prettier |

No automated test suite on the frontend either — verify changes manually via the dev server.

## Project structure

See [`CLAUDE.md`](./CLAUDE.md) for the full architecture writeup (pipeline internals, Google Tasks integration details, frontend state management, component layering conventions, etc.) — kept in sync as the project evolves.

## License

Personal project — no license specified.
