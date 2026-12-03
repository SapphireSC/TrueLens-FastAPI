import os
import secrets
from pathlib import Path
from sqlmodel import Session, create_engine

APP_NAME = "TrueLens AI"
APP_DESCRIPTION = "Sistem Klasifikasi Gambar Asli vs Buatan AI dengan Database PostgreSQL"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("Set DATABASE_URL sebelum menjalankan TrueLens AI.")

SESSION_SECRET = os.environ.get("TRUELENS_SESSION_SECRET") or secrets.token_urlsafe(32)
engine = create_engine(DATABASE_URL)


def get_session():
    with Session(engine) as session:
        yield session
