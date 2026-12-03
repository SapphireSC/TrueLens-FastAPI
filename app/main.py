from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from sqlmodel import SQLModel

from config import APP_NAME, APP_DESCRIPTION, APP_VERSION, SESSION_SECRET, engine
from routes.auth import router as auth_router
from routes.history import router as history_router
from routes.pages import router as pages_router
from routes.scan import router as scan_router
from services.prediction_service import load_detector


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_detector()
    # Otomatis memastikan tabel database siap saat aplikasi dijalankan.
    try:
        SQLModel.metadata.create_all(engine)
    except Exception as exc:
        print(f"[Info Database] Pastikan PostgreSQL aktif dan database sudah dibuat: {exc}")
    yield


app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
)

BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

app.include_router(auth_router)
app.include_router(pages_router)
app.include_router(scan_router)
app.include_router(history_router)
