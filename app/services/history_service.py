import logging
import re
import stat
from uuid import uuid4

from sqlalchemy import func, or_, text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from config import UPLOAD_DIR
from models.truelens_model import Prediction_history
from schemas.truelens_schema import TrueLensData

UPLOAD_PREFIX = "static/uploads/"
OWNED_PREFIX = f"{UPLOAD_PREFIX}scan-user-"
OWNED_UPLOAD = re.compile(r"static/uploads/(scan-user-([1-9][0-9]*)-[0-9a-f]{32}\.(?:jpg|png|webp))")
logger = logging.getLogger("uvicorn.error")


def new_upload_name(user_id: int, extension: str) -> str:
    return f"scan-user-{user_id}-{uuid4().hex}{extension}"


def upload_reference(name: str) -> str:
    return f"{UPLOAD_PREFIX}{name}"


def owns_upload(image_path: str, user_id: int) -> bool:
    match = OWNED_UPLOAD.fullmatch(image_path)
    return match is not None and match[2] == str(user_id)


def _upload_file(image_path: str, user_id: int):
    if not owns_upload(image_path, user_id):
        raise ValueError("Referensi gambar tidak sesuai dengan akun.")
    root = UPLOAD_DIR.resolve(strict=True)
    path = root / image_path.removeprefix(UPLOAD_PREFIX)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (not stat.S_ISREG(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        or path.resolve(strict=True).parent != root):
        raise ValueError("Berkas unggahan bukan file reguler di direktori yang sah.")
    return path


def _lock_history_writes(session: Session) -> None:
    # Held through the file check. PostgreSQL releases the lock at transaction end.
    session.exec(text("LOCK TABLE scan_history IN SHARE ROW EXCLUSIVE MODE"))


def get_history(session: Session, user_id: int, status: str = "all"):
    path = Prediction_history.image_path
    statement = select(Prediction_history).where(
        or_(
            ~path.startswith(OWNED_PREFIX, autoescape=True),
            path.startswith(f"{OWNED_PREFIX}{user_id}-", autoescape=True),
        )
    ).order_by(Prediction_history.created_at.desc())
    if status in ("Real", "AI-Generated"):
        statement = statement.where(Prediction_history.predicted_label == status)
    return session.exec(statement).all()


def get_owned_prediction(session: Session, record_id: int, user_id: int):
    record = session.get(Prediction_history, record_id)
    if record is not None and owns_upload(record.image_path, user_id):
        return record
    return None


def save_prediction(session: Session, data: TrueLensData, user_id: int):
    _lock_history_writes(session)
    if _upload_file(data.image_path, user_id) is None:
        raise ValueError("Gambar pemindaian sudah tidak tersedia.")
    record = Prediction_history(**data.model_dump(), is_sample=False)
    session.add(record)
    session.commit()


def delete_prediction(session: Session, record_id: int, user_id: int) -> str | None:
    _lock_history_writes(session)
    record = get_owned_prediction(session, record_id, user_id)
    if record is None:
        return None

    image_path = record.image_path
    session.delete(record)
    session.commit()

    # Reacquire the write lock and recheck references after the delete commits.
    # A concurrent save either commits first or checks file existence after cleanup.
    try:
        with session.begin():
            _lock_history_writes(session)
            reference = session.exec(
                select(Prediction_history.id)
                .where(func.lower(Prediction_history.image_path) == image_path.lower())
                .limit(1)
            ).first()
            if reference is not None:
                return "deleted_shared"
            path = _upload_file(image_path, user_id)
            if path is None:
                return "deleted_missing"
            path.unlink()
    except FileNotFoundError:
        return "deleted_missing"
    except (OSError, ValueError, SQLAlchemyError):
        logger.exception("Pembersihan file gagal setelah riwayat %s dihapus.", record_id)
        return "deleted_file_error"
    return "deleted"
