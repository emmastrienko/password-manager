"""Local file storage for uploaded images (user photos, source logos).

Stored paths are always generated here, relative to MEDIA_DIR; client-supplied names
and content types are never used, so uploads cannot choose where they land.
"""

import secrets
from dataclasses import dataclass
from pathlib import Path

from starlette.concurrency import run_in_threadpool

from src.storage.config import storage_settings
from src.storage.constants import ImageFormat, StorageFolder
from src.storage.exceptions import ImageTooLarge, InvalidImage, StoredFileNotFound


@dataclass(frozen=True, slots=True)
class StoredFile:
    path: Path
    media_type: str


def detect_image_format(data: bytes) -> ImageFormat | None:
    """Identify an image by its magic bytes."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ImageFormat.PNG
    if data.startswith(b"\xff\xd8\xff"):
        return ImageFormat.JPEG
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ImageFormat.WEBP
    return None


def _absolute(relative_path: str) -> Path:
    root = storage_settings.MEDIA_DIR.resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root):  # defence in depth: paths come from our own DB
        raise StoredFileNotFound
    return path


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


async def save_image(data: bytes, folder: StorageFolder, owner: str) -> str:
    """Validate and store an image; returns its path relative to MEDIA_DIR."""
    if len(data) > storage_settings.MAX_IMAGE_BYTES:
        raise ImageTooLarge
    image_format = detect_image_format(data)
    if image_format is None:
        raise InvalidImage

    # A fresh random name per upload also prevents stale browser caches.
    relative_path = f"{folder.value}/{owner}-{secrets.token_hex(8)}.{image_format.value}"
    await run_in_threadpool(_write, _absolute(relative_path), data)
    return relative_path


async def delete(relative_path: str) -> None:
    await run_in_threadpool(_absolute(relative_path).unlink, missing_ok=True)


def open_image(relative_path: str) -> StoredFile:
    path = _absolute(relative_path)
    image_format = detect_image_format(path.read_bytes()[:12]) if path.is_file() else None
    if image_format is None:
        raise StoredFileNotFound
    return StoredFile(path=path, media_type=image_format.media_type)
