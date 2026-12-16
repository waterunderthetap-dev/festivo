"""Загрузка и обработка медиа: сжатие фото, транскод видео, постер."""
from __future__ import annotations

import asyncio
import io
import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image

from app.config import settings

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_VIDEO_BYTES = 200 * 1024 * 1024


def media_root() -> Path:
    root = Path(settings.media_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def public_url(filename: str) -> str:
    return f"{settings.public_url.rstrip('/')}{settings.media_url}/{filename}"


def _compress_image(raw: bytes) -> tuple[bytes, int, int]:
    image = Image.open(io.BytesIO(raw))
    image = image.convert("RGB")
    image.thumbnail((2000, 2000), Image.LANCZOS)
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=85, optimize=True, progressive=True)
    return out.getvalue(), image.width, image.height


async def _ffmpeg(*args: str) -> None:
    if not shutil.which("ffmpeg"):
        raise HTTPException(status_code=500, detail="ffmpeg не установлен на сервере")
    process = await asyncio.create_subprocess_exec(
        "ffmpeg", "-y", "-loglevel", "error", *args,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise HTTPException(status_code=400, detail="Не удалось обработать видео: " + stderr.decode()[:200])


async def save_upload(upload: UploadFile) -> dict:
    """Сохраняет файл на диск, сжимая его. Возвращает метаданные для БД."""
    content_type = (upload.content_type or "").lower()
    raw = await upload.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Пустой файл")

    root = media_root()
    stem = uuid.uuid4().hex

    if content_type.startswith("video/"):
        if len(raw) > MAX_VIDEO_BYTES:
            raise HTTPException(status_code=413, detail="Видео больше 200 МБ")
        source = root / f"{stem}_src"
        source.write_bytes(raw)
        target_name = f"{stem}.mp4"
        target = root / target_name
        poster_name = f"{stem}_poster.jpg"
        poster = root / poster_name
        try:
            await _ffmpeg(
                "-i", str(source),
                "-vf", "scale=-2:720",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart",
                str(target),
            )
            await _ffmpeg("-ss", "1", "-i", str(source), "-frames:v", "1", str(poster))
        finally:
            source.unlink(missing_ok=True)
        return {
            "filename": target_name,
            "kind": "video",
            "mime": "video/mp4",
            "size": target.stat().st_size,
            "poster_url": public_url(poster_name) if poster.exists() else None,
            "url": public_url(target_name),
        }

    if not content_type.startswith("image/"):
        raise HTTPException(status_code=415, detail="Поддерживаются только фото и видео")

    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Фото больше 20 МБ")

    try:
        compressed, width, height = _compress_image(raw)
    except Exception:
        raise HTTPException(status_code=400, detail="Не удалось прочитать изображение")

    filename = f"{stem}.jpg"
    (root / filename).write_bytes(compressed)
    return {
        "filename": filename,
        "kind": "image",
        "mime": "image/jpeg",
        "size": len(compressed),
        "width": width,
        "height": height,
        "url": public_url(filename),
    }
