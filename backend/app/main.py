from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes.auth import router as auth_router
from app.api.routes.extract import router as extract_router
from app.api.routes.tasks import router as tasks_router
from app.core.config import get_settings
from app.core.db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Notes to Action", lifespan=lifespan)

app.include_router(extract_router)
app.include_router(tasks_router)
app.include_router(auth_router)

# Serves frontend/dist/ (built via `npm run build` in frontend/) — mounted
# last so it only catches requests the API router above didn't match.
DIST_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if DIST_DIR.is_dir():
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.port)
