# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A personal, single-user tool that turns pasted meeting notes into a checklist of action items (task, owner, deadline, confidence) plus an inferred meeting title, using a local LLM via Ollama. No user-facing auth (no login/signup) and everything else runs on localhost — but items can optionally be pushed to Google Tasks, which does mean a server-side Google OAuth flow, a Postgres database holding the connected Google credential, and outbound calls to `tasks.googleapis.com`.

The Postgres dependency exists solely to store one Google OAuth credential per application user (see "Google auth" below) — there's still no login system, and the app always operates as a single bootstrapped "default user" row. The schema is deliberately shaped as if real accounts existed so that adding them later is a swap of one constant, not a rewrite.

## Project layout

Two fully independent projects — no workspace root, no shared install step.

- `backend/` — Python + FastAPI, dependencies/venv managed by `uv`.
- `frontend/` — React + Vite + TypeScript.

## Commands

Backend (`cd backend`):
- `uv sync` — creates `.venv` and installs dependencies (`pyproject.toml` / `uv.lock`)
- `uv run uvicorn app.main:app --reload --port 3000` — dev server with autoreload
- `uv run python -m app.main` — run once, no reload (reads `PORT` from env, matches the old "just start it" flow)
- `uv run cli.py <path-to-notes.txt>` — run the extraction pipeline standalone, no server (e.g. `uv run cli.py sample-notes.txt`)

Google Tasks push requires a running local Postgres and a Google Cloud OAuth **Web application** client — see "Google auth" below. There's no setup script anymore; authorization happens by clicking "Connect to Google" in the running app.

Frontend (`cd frontend`):
- `npm install`
- `npm run dev` — Vite dev server on `:5173` with HMR; proxies `/api/*` to the backend on `:3000` (see `vite.config.ts`)
- `npm run build` — builds to `frontend/dist/`, which the backend serves in production/plain-run mode
- `npm run typecheck` — `tsc --noEmit`
- `npm run lint` / `lint:fix` — ESLint (flat config, `eslint.config.js`)
- `npm run format` / `format:check` — Prettier

There is no automated test suite in either project. `backend/sample-notes.txt` is a fixture for manually exercising the pipeline.

### Running it

A local Postgres server must be reachable at `DATABASE_URL` before the backend will boot at all — `init_db()` runs on startup and creates the `users`/`google_credentials` tables (and the bootstrapped default user row) if they don't exist yet. This is a hard dependency now, not just for the Google Tasks feature — see "Google auth" below for why.

Two modes:
1. **Dev (hot reload)**: run backend (`uv run uvicorn app.main:app --reload --port 3000`) and frontend (`npm run dev`) simultaneously in separate terminals, open `http://localhost:5173`.
2. **Plain run**: `npm run build` in `frontend/`, then `uv run python -m app.main` in `backend/`, open `http://localhost:3000`. The backend serves the built static assets itself via Starlette's `StaticFiles(html=True)`, mounted at `/` only if `frontend/dist/` exists.

Env vars (backend, case-insensitive, also loadable from `backend/.env`). Defined in `app/core/config.py` as a `pydantic-settings` `Settings` class.

Optional (have defaults): `PORT` (default `3000`), `OLLAMA_URL` (default `http://localhost:11434/api/chat`), `OLLAMA_MODEL` (default `gemma3:1b`), `FRONTEND_URL` (default `http://localhost:5173` — where `/api/auth/google/callback` sends the browser back to).

Required (no default — the app fails fast at startup if any are missing): `DATABASE_URL` (Postgres DSN, e.g. `postgresql+asyncpg://user@localhost:5432/notes_to_action`), `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` (a Web application OAuth client — see "Google auth" below), `TOKEN_ENCRYPTION_KEY` (a Fernet key encrypting stored Google tokens at rest; generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`).

## Architecture

### Backend structure (industry-standard FastAPI layout)

```
backend/
  app/
    main.py            — FastAPI() instance; lifespan hook runs init_db() on startup; mounts the
                        extract + tasks + auth routers + static files
    core/
      config.py          — Settings (pydantic-settings)
      db.py               — async SQLAlchemy engine/session factory, get_db() dependency,
                          init_db() (create_all + bootstraps the default user row)
      crypto.py            — Fernet encrypt()/decrypt() for tokens at rest
    models/
      user.py               — User (id, created_at) + DEFAULT_USER_ID
      google_credentials.py  — one row per user_id (PK == FK), holds the encrypted tokens
    schemas/
      action_item.py     — ActionItem, Confidence, ExtractRequest/Response (pydantic models)
      google_tasks.py     — PushToTasksRequest/Response, PushItemResult
    api/routes/
      extract.py           — POST /api/extract route
      tasks.py               — POST /api/push-to-tasks, GET /api/task-lists
      auth.py                 — GET /api/auth/google(/callback|/status), DELETE /api/auth/google
    services/
      ollama_client.py  — call_ollama(): the raw httpx call to Ollama + the schema + quirk normalization
      pipeline.py        — prompts + extract()/verify()/meeting_notes_to_action_items()
      google_oauth.py     — builds the OAuth consent URL, holds the in-memory CSRF state store,
                          exchanges the callback's code for credentials
      google_tasks_client.py — get_valid_credentials() (DB-backed, refreshes + re-persists
                          expired tokens) + OAuth-authenticated httpx calls to tasks.googleapis.com
  cli.py                 — standalone entry point, imports app.services.pipeline directly
```
`pipeline.py` is deliberately independent of the HTTP layer — imported by both the route and `cli.py`.

The pipeline is two sequential calls to the local model, not one:
1. `extract()` — sends the raw notes with `EXTRACT_SYSTEM_PROMPT`, told to be generous about what counts as an action item, and to also produce a `meeting_title` (inferred from the content, with a date suffix appended only if the notes state one).
2. `verify()` — sends the *original notes plus `extract()`'s output* back to the model with `VERIFY_SYSTEM_PROMPT`, which is instructed to drop unsupported guesses and add anything the first pass missed. `verify()` only corrects `action_items` — the `meeting_title` from the first pass is kept as-is; `verify()`'s own title guess (the schema still forces the model to produce one) is discarded.

Both calls share one JSON schema (`ACTION_ITEMS_SCHEMA` in `ollama_client.py`) passed as Ollama's `format` field, which constrains generation via a grammar rather than using tool-calling (`gemma3:1b` doesn't reliably do native tool calls, but does honor a JSON schema). `call_ollama()` returns `tuple[str, list[ActionItem]]` — `(meeting_title, items)`.

**Known local-model quirks handled in `call_ollama()`** — don't remove these without re-testing against the actual model:
- `deadline` and `meeting_title` are listed in the schema's `required` array even though `deadline` is semantically optional (`str | None`). Ollama compiles `format` into a generation grammar, and when a field is *not* required, small models take the cheap path and omit the key entirely instead of writing `null`. Making it required forces the key to always be present.
- After parsing the response, any `deadline` that came back as the literal string `"null"` (the model typing the word instead of emitting a JSON null) is normalized to a real `None`. Downstream code checks truthiness of `item.deadline`, so a stray string `"null"` would render as a fake deadline.
- The model doesn't reliably comply with the "append a date if the notes state one" part of `meeting_title`'s instructions — `gemma3:1b` is small enough that conditional instructions like this aren't consistently followed. Not a bug to "fix" further; just a known ceiling for this model size.

### Google auth

Google Tasks push needs a connected Google account. This is the one place the app leaves localhost, and the one place it touches Postgres.

- **OAuth client**: a Google Cloud **Web application** OAuth client (not Desktop) — `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`/`GOOGLE_REDIRECT_URI` env vars, no `credentials.json` file. The redirect URI must exactly match what's registered in Cloud Console (e.g. `http://localhost:3000/api/auth/google/callback`), and Google only redirects there directly — never through the Vite dev proxy on `:5173`.
- **Connect flow**: `GET /api/auth/google` builds the consent URL (`google_oauth.build_authorization_url()`, `google_auth_oauthlib.flow.Flow`) and 302s to Google. The `state` param is minted per attempt and held in an in-memory, short-TTL dict (`google_oauth._pending_states`) — fine for a single-process deployment, not shared across multiple workers. `GET /api/auth/google/callback` verifies that state, exchanges the code (`exchange_code()`), and upserts one `google_credentials` row (Fernet-encrypted `refresh_token`/`access_token`, via `app/core/crypto.py`) for the single bootstrapped user (`DEFAULT_USER_ID`), then redirects back to `FRONTEND_URL` (`?google=error` on failure, nothing on success — the frontend's status query just reflects the truth on mount).
- **Reading credentials**: `get_valid_credentials(db)` in `google_tasks_client.py` loads and decrypts the current user's row, refreshes the access token if expired (`credentials.refresh()`, run via `asyncio.to_thread` since it's a blocking call), and re-encrypts + persists the refreshed token back to the row. A missing row or an irrecoverable refresh (revoked grant — `RefreshError`) deletes the row and raises `RuntimeError`, which the API layer turns into a 400 the frontend maps to "Connect Google".
- **Status/disconnect**: `GET /api/auth/google/status` returns `{ connected: bool }` (row exists or not). `DELETE /api/auth/google` deletes the row.
- **Single implicit user**: there's no login system, so every request is treated as `DEFAULT_USER_ID` (bootstrapped once by `init_db()`). Every credential query is already scoped by `user_id`, though — the migration to real multi-user accounts is swapping that one constant for a session-derived id, not a schema or query rewrite.

### Google Tasks push

- **Push flow**: `POST /api/push-to-tasks` takes `{ title, items }` or `{ tasklist_id, items }`. Without a `tasklist_id` it first creates a **new Google Tasks list** named `title` (`create_tasklist()`, `POST .../tasks/v1/users/@me/lists`); with one, it reuses that existing list. Either way it then pushes every item into that list concurrently (`asyncio.gather`, one `tasks.insert` call per item — Google Tasks has no bulk-insert endpoint, so concurrency is what keeps N items from taking N sequential round-trips). Each item's `task`/`owner`/`deadline` become the Google Task's `title`/`notes` — `deadline` is folded into free-text `notes`, not Google Tasks' structured `due` field (no date-parsing exists in this app; deadlines are LLM-extracted free text like "Friday", not real dates). A list-creation failure aborts the whole push (502); per-item push failures are collected individually so partial success/failure is always visible in the response, never all-or-nothing.
- Re-pushing an already-pushed item into a freshly-created list creates a duplicate task — there's no server-side dedup of pushed items (only the Google credential itself is now persisted). The frontend's `push` slice auto-deselects successfully-pushed items specifically to avoid this in the common case.

### Backend ↔ frontend boundary

The backend's responsibilities: serve `frontend/dist/` as static files, expose `POST /api/extract` (reads `{ notes }`, runs the pipeline, returns `{ meeting_title, items }`), expose `POST /api/push-to-tasks` / `GET /api/task-lists`, and expose the `GET/DELETE /api/auth/google*` endpoints (see "Google auth" above) — the only ones that redirect the browser rather than returning JSON. It does not know about Vite, HMR, or the dev proxy — that's entirely configured on the frontend side in `frontend/vite.config.ts`.

The error response shape is hand-matched to what the frontend already expects (`{ "error": "..." }`) rather than FastAPI's default `HTTPException` body (`{ "detail": "..." }`) — see the `JSONResponse(...)` calls in the extract/tasks route files. Don't switch those to `raise HTTPException(...)` without also updating the corresponding RTK Query service's `transformErrorResponse` (see "Frontend structure" below).

The frontend has no knowledge of Ollama, the pipeline internals, or the Google Tasks API — it only talks to `/api/extract`, `/api/push-to-tasks`, `/api/task-lists`, and `/api/auth/google*` (see `frontend/src/services/`). The `ActionItem`/`Confidence` shape is duplicated (not shared/imported) between `backend/app/schemas/action_item.py` and `frontend/src/types.ts` since the two projects don't share a build graph or a language. The frontend never sees a Google token of any kind — it only ever asks its own backend "is Google connected?" via `/api/auth/google/status`.

### Frontend structure

`main.tsx` has no `App` component — it renders `<RouterProvider>` directly, wrapped in a Redux `<Provider>`. `pages/HomePage` (routed at `/`) is today's composition root, structured in three layers — **pages → containers → components** (see "Component layering" below) — rather than one component owning every hook.

```
frontend/src/
  main.tsx              — Provider + ThemeProvider + CssBaseline + ErrorBoundary + RouterProvider + registerGlobalErrorHandlers()
  router.tsx              — createBrowserRouter([...]); the route table
  theme.ts                — MUI createTheme(); spacing base set to 4 (not MUI's default 8) so
                            theme.spacing(N) matches the original design's 4px-per-step scale
  types.ts                 — ActionItem, Confidence, Status, PushStatus, ItemPushState, ExtractResult
                            (app-internal/UI-facing types only — wire-format request/response
                            shapes live in models/, see below)
  vite-env.d.ts             — `/// <reference types="vite/client" />`, needed for `import.meta.env`
  store/
    store.ts                 — configureStore(); exports AppDispatch
    rootReducer.ts             — combineReducers({ meeting, push, [baseApi.reducerPath]: baseApi.reducer });
                                exports RootState (kept separate from store.ts so other files can
                                import the type without importing the store instance)
    hooks.ts                   — typed useAppDispatch/useAppSelector (react-redux's .withTypes<>())
  features/                  — one folder per slice: X.slice.ts + X.types.ts + index.ts. Not
                              everything is a slice — the notes textarea is local useState in
                              NotesPanel, since nothing outside it reads or reacts to that value;
                              a slice here means state genuinely shared across components or
                              synced off an RTK Query action via a matcher, not just "any state."
    meeting/                    — the (editable) current meeting title; auto-populated via an
                                extraReducers matcher on extractApi's extractActionItems.matchFulfilled
    push/                      — selected: number[] (checked item indices) + pushStatusByIndex:
                                Record<number, ItemPushState> (keyed, since each entry carries its
                                own status/error, not just membership); also reset via a
                                matchFulfilled matcher whenever a fresh extraction lands
  services/                  — one folder per RTK Query API: X.service.ts + index.ts
    baseApi/                    — the empty createApi(): reducerPath, fetchBaseQuery + prepareHeaders
                                (the one place an auth header to *our own backend* would get
                                attached — there's no such token yet, so this is a scaffolded
                                no-op; unrelated to Google auth, which the frontend never touches
                                directly — see authApi below); tagTypes: ["TaskList", "GoogleAuth"]
    extractApi/                  — injects the extractActionItems mutation (POST /api/extract);
                                transformResponse maps wire snake_case -> app camelCase
    taskApi/                        — injects pushActionItemsToTasks (POST /api/push-to-tasks) and
                                    getTasklists (GET /api/task-lists, for the autocomplete's options).
                                    Pushing by creating a new list (no tasklist_id) invalidates the
                                    "TaskList" tag so getTasklists refetches and the new list shows up;
                                    pushing into an existing tasklist_id doesn't, since the set of
                                    lists hasn't changed
    authApi/                          — injects getGoogleAuthStatus (GET /api/auth/google/status,
                                      a query tagged "GoogleAuth") and disconnectGoogle (DELETE
                                      /api/auth/google, invalidates it). Connecting itself isn't
                                      an RTK Query call — it's a real browser navigation
                                      (window.location.href = API_ROUTES.googleAuth) so Google's
                                      redirect chain works, done directly in HeaderContainer
  models/                     — wire-format request/response types only (what the backend's JSON
                              actually looks like), one file per endpoint pair; both files import
                              ActionItem from types.ts rather than redefining it
  constants/
    routes.ts                — API_ROUTES (endpoint paths)
    messages.ts               — all user-facing copy, grouped by section (NAV_TEXT, NOTES_PANEL_TEXT, ...)
    confidence.ts              — CONFIDENCE_COLORS (the green/orange/red hex map)
  utils/
    confidence.ts               — getConfidenceLabel()
    status.ts                    — getConvertButtonLabel()
    pushStatus.ts                  — getPushStatusLabel()/getPushStatusColor()
    globalErrorHandlers.ts        — window "error"/"unhandledrejection" listeners
  pages/
    HomePage/                     — the "/" route; owns the two API calls (extract, push-to-tasks)
                                   — the one thing genuinely shared between the notes and results
                                   sections — and renders NotesContainer + ResultsContainer
  containers/
    NotesContainer/                 — owns convert()/fillSample(); fillSample resets the meeting/push
                                    slices too (they only reset themselves via a matcher when a new
                                    extraction succeeds, and loading a sample doesn't trigger one)
    ResultsContainer/               — owns the meeting/push slices (reads + dispatches), the Google
                                    connection status (gates the push button + shows a hint when
                                    disconnected), and the onPushSelected handler; renders the
                                    presentational ResultsPanel
    HeaderContainer/                 — owns the Google auth status query + disconnect mutation, and
                                    reads the `?google=error` marker the OAuth callback redirects
                                    back with on failure (stripped from the URL once read); renders
                                    the presentational Header
  components/
    Header/, NotesPanel/, ResultsPanel/, ActionItemRow/, ConfidenceTag/,
    ErrorBoundary/, ErrorFallback/, RouteErrorFallback/
```
`Header` is the one component with a container (`HeaderContainer`) despite looking like it should be prop-less like `HomePage` — the "always visible, independent of what page you're on" nature of the Google connection status is genuinely container-shaped business logic (an API call + derived UI state), not page-level orchestration, so it follows the same pattern as `NotesContainer`/`ResultsContainer` rather than the pathless-route convention used for pages.

**Component layering** — three layers, each with a specific job:
- **`pages/`** — one per route. Owns API calls (RTK Query mutation/query hooks) — the one thing genuinely shared between sibling containers, since they can't otherwise both read one mutation's result — and derives the plain primitives (`status`/`error`/`items`) each container needs from it. Nothing else; no orchestration logic of its own. Takes no props (rendered directly by `router.tsx`), so no `.types.ts`.
- **`containers/`** — one per meaningful chunk of business logic. Reads/dispatches Redux state via `useAppSelector`/`useAppDispatch`, and renders the matching presentational component(s) from `components/` with that state translated into props. Both `NotesContainer` and `ResultsContainer` receive their respective mutation's trigger function as a prop from the page and build their own handler logic around it — checking loading state, shaping the request, deciding *when* to actually call it — the page just calls the hook that sets the trigger up.
- **`components/`** (and `pages/*.component.tsx` for the view itself) — the smallest reusable units. UI only, plus purely local UI state (e.g. `NotesPanel`'s textarea draft) — never Redux reads/dispatches or API calls directly.

This means the "only place hooks are called" rule from earlier no longer holds — `pages/HomePage` calls the two RTK Query mutation hooks, and `containers/NotesContainer`/`containers/ResultsContainer` each independently call their own `useAppDispatch`/`useAppSelector`. What's preserved is the *direction*: state and API calls flow down from pages through containers into components, never the other way.

**State management**: Redux Toolkit + RTK Query (see the `store/`/`features/`/`services/`/`models/` tree above). Extraction and the push itself are modeled as RTK Query **mutations** (one-off submits, not cacheable-by-argument reads); `getTasklists` (see `taskApi/` below) is the one real **query**, tagged `"TaskList"` so the push mutation can invalidate it when it creates a new list. `pages/HomePage` calls both `useExtractActionItemsMutation()`/`usePushActionItemsToTasksMutation()` (the API calls stay page-owned when the result is needed by *both* sibling containers, since they can't otherwise share it) — but `useGetTasklistsQuery()` is called directly inside `ResultsContainer`, not brokered by the page, since only `ResultsContainer` needs it and derives `status`/`error`/`items` from the extract mutation's own `isLoading`/`error`/`data` — those are **not** duplicated into a slice (mirroring RTK Query's own cache into a slice via an effect is a well-known anti-pattern; the cache is already the source of truth). Each mutation's trigger function (plus, for extract, its `reset()`) gets passed down as a prop to the container that actually decides when to call it: `NotesContainer` owns `convert()`/`fillSample()` (the latter also resets the `meeting`/`push` slices — they only reset themselves via a matcher when a new extraction *succeeds*, and loading a sample doesn't trigger one, so `NotesContainer` has to do it explicitly); `ResultsContainer` owns `onPushSelected()`, reading/dispatching the `meeting`/`push` slices and building the request. Only state that's actually shared across components (or needs to sync off an RTK Query action) gets a slice — the editable meeting title and push selection/status. The notes textarea is *not* a slice: nothing outside `NotesPanel` reads it, so it's plain local `useState` there, and `onConvert` receives the current text as an argument instead of anything holding it centrally.

**Routing**: `react-router-dom` v7 (not the unified `react-router` v8 package — v8 requires React ≥19.2.7 as a peer, and this project is on React 18.3.1; installing it would force an unrelated React major upgrade). `router.tsx`'s top-level entry is a **pathless layout route** — no `path`/`element` of its own (so React Router defaults it to `<Outlet />`), existing only to hold `errorElement={<RouteErrorFallback />}` once; because `errorElement` bubbles down to every route in `children`, new pages just get added to `children` and automatically inherit the same error fallback. `main.tsx` renders `<RouterProvider router={router} />` inside `ErrorBoundary`. To add a page: create `pages/NewPage/` (same folder convention as components below), add a route entry to `router.tsx`'s `children` array.

**Component/page folder convention** — every component and page gets its own folder, e.g. `components/NotesPanel/` or `pages/HomePage/`:
- `NotesPanel.component.tsx` (or `HomePage.component.tsx`) — the component/page itself
- `NotesPanel.types.ts` — its props interface (skipped for prop-less components/pages, e.g. `Header`, `HomePage`)
- `NotesPanel.styles.ts` — its styled elements, see below
- `index.ts` — `export { default } from "./NotesPanel.component";`, so other files import `@/components/NotesPanel` or `@/pages/HomePage`, never the `.component` file directly

`containers/` follow the same shape but with `.container.tsx` instead of `.component.tsx` (e.g. `ResultsContainer.container.tsx` + `ResultsContainer.types.ts` + `index.ts`) — same folder-per-unit, typed-props, single-entry-point idea, just named for what it is.

`features/`/`services/` adapt the same "own folder, `index.ts` entry point" idea, but re-export with `export * from "./X.slice"` / `"./X.service"` instead of a `default` — slices and services have multiple named exports (reducer + action creators; the api object + generated hooks), not one canonical default.

**Styling**: MUI (`@mui/material`) for components (`Button`, `TextField`, `Chip`, `Stack`, `Typography`, `Box`), styled via MUI's own `styled()` from `@mui/material/styles` (backed by Emotion, `@emotion/react` + `@emotion/styled` — MUI's default engine, no swap) — not the `sx` prop, not Tailwind. No raw `div`/`span`/`nav` in JSX — `Box`/`Stack`/`Typography` instead, with `as="nav"` (styled-components-style polymorphism, which Emotion's `styled()` also supports) only on components that don't themselves have a conflicting special prop (see gotcha #1 below for why this matters).

Each `.styles.ts` file exports its styled elements as direct named `export const`s (e.g. `export const Panel = styled(Box)(...)`), called once at module scope (never inside a component body — calling `styled()` per-render creates a new component type every render, causing full remounts).

**Two real TypeScript/runtime gotchas worth knowing before touching any `.styles.ts` file:**
1. Passing `as="h6"` (or any tag) to a `styled(Typography)` component **bypasses `Typography` entirely** — `as` swaps out the rendered element at the `styled()` wrapper level, before `Typography`'s own variant-to-tag logic ever runs, silently losing its margin resets and leaking untranslated props onto the raw DOM node. Use MUI's own `component="h6"` prop instead — `Typography` destructures and honors it internally. The flip side: `styled()`-wrapping `Typography` and then using `component` doesn't typecheck cleanly (MUI v9's `styled()` drops `component` from the wrapped type it exposes, even though it works fine at runtime) — cast with `as typeof Typography` where a wrapped `Typography` needs `component` (see `NotesPanel.styles.ts`/`ResultsPanel.styles.ts` for examples). Plain `direction`/`spacing`/`alignItems`/etc. on `styled(Stack)` don't need any cast — that TS gap is specific to `component`.
2. MUI v9's `StackOwnProps` only exposes `direction`/`spacing`/`divider`/`useFlexGap` as top-level `Stack` props — `alignItems`/`justifyContent` aren't there. Bake them into the `.styles.ts` object instead of passing them as JSX props on a bare `Stack`.

`ConfidenceTag` maps confidence to color deliberately, not from any design source: green for `low`, orange for `medium`, red for `high` (`constants/confidence.ts`).

**Error handling**: two layers, because React error boundaries can't catch errors React Router's own data router already caught first. `RouteErrorFallback` (`components/RouteErrorFallback/`) is the router's `errorElement` (see "Routing" above) — it catches errors thrown while rendering a route, using `useRouteError()`, the router-native equivalent of `componentDidCatch`. `ErrorBoundary` (class component, `components/ErrorBoundary/`) wraps `<RouterProvider>` in `main.tsx` and only ever catches render/lifecycle errors *outside* the route tree, since anything thrown while rendering a route never reaches it. Both render the same UI, factored into `ErrorFallback` (`components/ErrorFallback/`), so the two are indistinguishable to the user. Neither catches event-handler or async errors, so `utils/globalErrorHandlers.ts` also registers `window.addEventListener("error"/"unhandledrejection")` listeners in `main.tsx`, before the render call. All three just log — there's no telemetry backend for this personal tool.
