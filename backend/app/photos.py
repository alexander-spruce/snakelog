import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.config import settings

MAX_BYTES = 5 * 1024 * 1024
UPLOAD_DIR = Path(settings.uploads_dir)
URL_PREFIX = "/api/uploads/"


def detect_ext(data: bytes) -> str | None:
    """Rozpoznaje format po zawartości pliku, a nie po nazwie czy nagłówku od klienta."""
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def save_photo(file: UploadFile) -> str:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Zdjęcie może mieć maksymalnie 5 MB")
    ext = detect_ext(data)
    if ext is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Dozwolone formaty: JPG, PNG, WebP")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return URL_PREFIX + name


def delete_photo(url: str | None) -> None:
    if url and url.startswith(URL_PREFIX):
        (UPLOAD_DIR / Path(url[len(URL_PREFIX):]).name).unlink(missing_ok=True)