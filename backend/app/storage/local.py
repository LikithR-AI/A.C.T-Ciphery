"""Safe local filesystem storage implementation."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from backend.app.config import settings
from backend.app.core.exceptions import AppError

SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


class LocalStorage:
    def __init__(self, root: Path | None = None):
        self.root = (root or settings.storage_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_key(self, filename: str, category: str) -> tuple[str, Path]:
        name = Path(filename or "upload.bin").name
        name = SAFE_NAME.sub("_", name).strip("._") or "upload.bin"
        category = SAFE_NAME.sub("", category) or "uploads"
        key = f"{category}/{uuid4().hex}_{name}"
        path = (self.root / key).resolve()
        if self.root not in path.parents:
            raise AppError("Unsafe storage path.", 400, "unsafe_path")
        path.parent.mkdir(parents=True, exist_ok=True)
        return key, path

    async def save_upload(self, upload: UploadFile, category: str = "uploads") -> dict:
        key, path = self._safe_key(upload.filename or "upload.bin", category)
        digest = hashlib.sha256()
        size = 0
        try:
            with path.open("xb") as handle:
                while chunk := await upload.read(1024 * 1024):
                    size += len(chunk)
                    if size > settings.max_upload_bytes:
                        raise AppError("Upload exceeds the configured size limit.", 413, "upload_too_large")
                    digest.update(chunk)
                    handle.write(chunk)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        finally:
            await upload.close()
        return {"storage_key": key, "path": path, "size_bytes": size, "sha256": digest.hexdigest()}

    def resolve(self, storage_key: str) -> Path:
        candidate = (self.root / storage_key).resolve()
        if self.root not in candidate.parents:
            raise AppError("Unsafe storage path.", 400, "unsafe_path")
        return candidate


storage = LocalStorage()
