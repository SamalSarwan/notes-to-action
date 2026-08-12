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
- **(Optional)** A Google Cloud project with the Tasks API enabled, if you want the "push to Google Tasks" feature — see [Google Tasks setup](#google-tasks-setup-optional) below.

## Quick start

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
| `uv run python setup_google_auth.py` | One-time interactive Google OAuth consent (only needed for the Google Tasks push feature) |

**Environment variables** (all optional, case-insensitive, loadable from `backend/.env`):

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `3000` | Port the backend listens on |
| `OLLAMA_URL` | `http://localhost:11434/api/chat` | Where to reach Ollama |
| `OLLAMA_MODEL` | `gemma3:1b` | Which local model to use |
| `GOOGLE_CREDENTIALS_PATH` | `credentials.json` | Path to the downloaded OAuth client secret (see below) |
| `GOOGLE_TOKEN_PATH` | `token.json` | Where the authorized token gets written after setup |

There's no automated test suite yet. `backend/sample-notes.txt` is a fixture for manually exercising the pipeline via the CLI.

### Google Tasks setup (optional)

Only needed if you want to push extracted action items into real Google Tasks lists.

1. In [Google Cloud Console](https://console.cloud.google.com/), create a project (or use an existing one) and enable the **Google Tasks API**.
2. Under **APIs & Services → Credentials**, create an OAuth client ID of type **Desktop app**. Download it and save it as `backend/credentials.json` (this path is gitignored — never commit it).
3. Run the one-time interactive consent flow:
   ```bash
   cd backend
   uv run python setup_google_auth.py
   ```
   This opens a browser for you to approve access, then writes `backend/token.json` (also gitignored). The running server reads and auto-refreshes this token — you don't need to repeat this step unless the token becomes invalid.
4. Push selected action items to a new or existing Google Tasks list from the results panel in the UI.

> This flow is being replaced by an in-app "Connect to Google" web OAuth flow, backed by a database instead of `token.json` — tracked separately, not yet merged.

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
