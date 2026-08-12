---
name: update-claude-md
description: Review this repo's CLAUDE.md against the current codebase and update it when architecture, commands, or scripts have drifted. Use when the user asks to update, refresh, sync, audit, or check CLAUDE.md — or right after a change that touches something it documents (package.json scripts, the backend/frontend split, the extract/verify pipeline, env var defaults).
---

# Update CLAUDE.md

Keep `CLAUDE.md` accurate as this project changes. Don't run this speculatively on every turn — only when the user asks, or immediately after a change you just made that visibly affects something CLAUDE.md claims.

## What to check

1. **Commands** — does `backend/pyproject.toml` (deps, not scripts — this is a `uv` project, not npm) and `frontend/package.json` `scripts` still match the "Commands" section? Read both and diff against what's documented, don't assume from memory.
2. **Pipeline architecture** — does the extract → verify description still match `backend/app/services/pipeline.py` and `backend/app/services/ollama_client.py`? In particular:
   - the two-call shape (`extract()` then `verify()` fed the first pass's output)
   - the shared `ACTION_ITEMS_SCHEMA` passed as Ollama's `format`
   - the `deadline` field being force-`required` to stop the local model from omitting it
   - the `"null"`-string-to-real-`None` normalization in `call_ollama()`
   If any of these was removed, fixed differently, or a new quirk was added, update or remove the corresponding bullet — don't leave stale warnings about bugs that no longer exist.
3. **Backend ↔ frontend boundary** — does `backend/app/main.py` still mount `frontend/dist/` at that relative path? Does `frontend/vite.config.ts` still proxy `/api` to the same port the backend actually listens on? Does the error response shape (`{"error": ...}`) in `app/api/routes/extract.py` still match what `frontend/src/api/extractActionItems.ts` expects?
4. **Env vars and defaults** — do `PORT`, `OLLAMA_URL`, `OLLAMA_MODEL` defaults in `backend/app/core/config.py` still match what's documented?
5. **Frontend structure** — does `frontend/src/` still match the documented tree (component-per-folder under `components/`, `constants/`, `utils/`, `hooks/`, `api/`)? If a new component was added without following the `.component.tsx`/`.types.ts`/`.styles.ts`/`index.ts` convention, or a new hardcoded string/route slipped in outside `constants/`, flag it rather than silently documenting the drift as if it were the standard.
6. **Routing** — does `frontend/src/router.tsx` still list every page under `frontend/src/pages/`, and does each page folder follow the same `.component.tsx`/`.types.ts`/`.styles.ts`/`index.ts` convention as `components/`? Does `main.tsx` still render `<RouterProvider>` directly (no `App` component)? If `react-router-dom` gets bumped to the unified `react-router` package, check its React peer-dependency floor against whatever React version is actually installed before documenting it as safe — v8 requires React ≥19.

## How to update

- Edit only the sections that actually drifted — this file should stay short; don't rewrite it wholesale for a one-line change.
- Match the existing voice and structure. Don't invent new sections ("Tips", "FAQ", "Support") unless the user asks for them.
- A gotcha that's been fixed upstream should be deleted, not kept "just in case."
- After editing, give the user a one- or two-sentence summary of what changed — not a full diff dump — unless they ask to see it.
