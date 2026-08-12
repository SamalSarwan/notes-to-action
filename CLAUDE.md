# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A personal, single-user tool that turns pasted meeting notes into a checklist of action items (task, owner, deadline, confidence) plus an inferred meeting title, using a local LLM via Ollama. No database, no user-facing auth, everything else runs on localhost — but items can optionally be pushed to Google Tasks, which does mean a server-side Google OAuth flow and outbound calls to `tasks.googleapis.com`.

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
- `uv run python setup_google_auth.py` — one-time interactive OAuth consent for Google Tasks access; only needed before using the push-to-Google-Tasks feature (see "Google Tasks integration" below)

Frontend (`cd frontend`):
- `npm install`
- `npm run dev` — Vite dev server on `:5173` with HMR; proxies `/api/*` to the backend on `:3000` (see `vite.config.ts`)
- `npm run build` — builds to `frontend/dist/`, which the backend serves in production/plain-run mode
- `npm run typecheck` — `tsc --noEmit`
- `npm run lint` / `lint:fix` — ESLint (flat config, `eslint.config.js`)
- `npm run format` / `format:check` — Prettier

There is no automated test suite in either project. `backend/sample-notes.txt` is a fixture for manually exercising the pipeline.

### Running it

Two modes:
1. **Dev (hot reload)**: run backend (`uv run uvicorn app.main:app --reload --port 3000`) and frontend (`npm run dev`) simultaneously in separate terminals, open `http://localhost:5173`.
2. **Plain run**: `npm run build` in `frontend/`, then `uv run python -m app.main` in `backend/`, open `http://localhost:3000`. The backend serves the built static assets itself via Starlette's `StaticFiles(html=True)`, mounted at `/` only if `frontend/dist/` exists.

Env vars (backend, all optional, case-insensitive, also loadable from `backend/.env`): `PORT` (default `3000`), `OLLAMA_URL` (default `http://localhost:11434/api/chat`), `OLLAMA_MODEL` (default `gemma3:1b`), `GOOGLE_CREDENTIALS_PATH` (default `credentials.json`), `GOOGLE_TOKEN_PATH` (default `token.json`). Defined in `app/core/config.py` as a `pydantic-settings` `Settings` class.

## Architecture

### Backend structure (industry-standard FastAPI layout)

```
backend/
  app/
    main.py            — FastAPI() instance, mounts the extract + push-to-tasks routers + static files
    core/config.py      — Settings (pydantic-settings)
    schemas/
      action_item.py     — ActionItem, Confidence, ExtractRequest/Response (pydantic models)
      google_tasks.py     — PushToTasksRequest/Response, PushItemResult
    api/routes/
      extract.py           — POST /api/extract route
      push_to_tasks.py      — POST /api/push-to-tasks route
    services/
      ollama_client.py  — call_ollama(): the raw httpx call to Ollama + the schema + quirk normalization
      pipeline.py        — prompts + extract()/verify()/meeting_notes_to_action_items()
      google_tasks_client.py — OAuth-authenticated httpx calls to tasks.googleapis.com
  cli.py                 — standalone entry point, imports app.services.pipeline directly
  setup_google_auth.py    — standalone one-time OAuth consent script (see below)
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

### Google Tasks integration

Selected action items can be pushed to the user's real Google Tasks. This is the one place the app leaves localhost.

- **Auth**: `credentials.json` (a Desktop-app OAuth client downloaded from Google Cloud Console, gitignored) plus a one-time `uv run python setup_google_auth.py` run (opens a browser, completes consent via `google_auth_oauthlib`'s `InstalledAppFlow.run_local_server()`, writes a local `token.json`, also gitignored). The FastAPI server never runs that interactive flow itself — it only reads/refreshes `token.json` (`get_valid_credentials()` in `google_tasks_client.py`), raising a `RuntimeError` naming the setup command if the token file is missing or unrecoverable.
- **Push flow**: `POST /api/push-to-tasks` takes `{ title, items }`. It first creates a **new Google Tasks list** named `title` (`create_tasklist()`, `POST .../tasks/v1/users/@me/lists`), then pushes every item into that new list concurrently (`asyncio.gather`, one `tasks.insert` call per item — Google Tasks has no bulk-insert endpoint, so concurrency is what keeps N items from taking N sequential round-trips). Each item's `task`/`owner`/`deadline` become the Google Task's `title`/`notes` — `deadline` is folded into free-text `notes`, not Google Tasks' structured `due` field (no date-parsing exists in this app; deadlines are LLM-extracted free text like "Friday", not real dates). A list-creation failure aborts the whole push (502); per-item push failures are collected individually so partial success/failure is always visible in the response, never all-or-nothing.
- Re-pushing an already-pushed item creates a duplicate task (and a duplicate list, since `title` produces a fresh list every call) — there's no server-side dedup, matching the "no database" design. The frontend's `push` slice auto-deselects successfully-pushed items specifically to avoid this in the common case.

### Backend ↔ frontend boundary

The backend has three responsibilities: serve `frontend/dist/` as static files, expose `POST /api/extract` (reads `{ notes }`, runs the pipeline, returns `{ meeting_title, items }`), and expose `POST /api/push-to-tasks` (reads `{ title, items }`, pushes to Google Tasks, returns `{ results }`). It does not know about Vite, HMR, or the dev proxy — that's entirely configured on the frontend side in `frontend/vite.config.ts`.

The error response shape is hand-matched to what the frontend already expects (`{ "error": "..." }`) rather than FastAPI's default `HTTPException` body (`{ "detail": "..." }`) — see the `JSONResponse(...)` calls in both route files. Don't switch those to `raise HTTPException(...)` without also updating the corresponding RTK Query service's `transformErrorResponse` (see "Frontend structure" below).

The frontend has no knowledge of Ollama, the pipeline internals, or the Google Tasks API — it only talks to `/api/extract` and `/api/push-to-tasks` (see `frontend/src/services/`). The `ActionItem`/`Confidence` shape is duplicated (not shared/imported) between `backend/app/schemas/action_item.py` and `frontend/src/types.ts` since the two projects don't share a build graph or a language.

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
                                (the one place an auth header would get attached — there's no token
                                to attach yet, so this is a scaffolded no-op today)
    extractApi/                  — injects the extractActionItems mutation (POST /api/extract);
                                transformResponse maps wire snake_case -> app camelCase
    taskApi/                        — injects pushActionItemsToTasks (POST /api/push-to-tasks) and
                                    getTasklists (GET /api/task-lists, for the autocomplete's options).
                                    Pushing by creating a new list (no tasklist_id) invalidates the
                                    "TaskList" tag so getTasklists refetches and the new list shows up;
                                    pushing into an existing tasklist_id doesn't, since the set of
                                    lists hasn't changed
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
    ResultsContainer/               — owns the meeting/push slices (reads + dispatches) and the
                                    onPushSelected handler; renders the presentational ResultsPanel
  components/
    Header/, NotesPanel/, ResultsPanel/, ActionItemRow/, ConfidenceTag/,
    ErrorBoundary/, ErrorFallback/, RouteErrorFallback/
```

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
