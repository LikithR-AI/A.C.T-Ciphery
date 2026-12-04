"""Local cache with optional Supabase Storage durability for deployments."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

import requests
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

    def _remote_url(self, key: str) -> str:
        bucket = quote(settings.supabase_storage_bucket, safe="")
        return f"{settings.supabase_url}/storage/v1/object/{bucket}/{quote(key, safe='/')}"

    def _remote_headers(self, content_type: str | None = None) -> dict[str, str]:
        headers = {
            "apikey": settings.supabase_service_role_key,
            "Authorization": f"Bearer {settings.supabase_service_role_key}",
            "x-upsert": "false",
        }
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _upload_remote(self, path: Path, key: str, content_type: str | None = None) -> None:
        if not settings.object_storage_enabled:
            return
        try:
            with path.open("rb") as handle:
                response = requests.post(self._remote_url(key), headers=self._remote_headers(content_type), data=handle, timeout=60)
        except requests.RequestException as exc:
            raise AppError(f"Object storage upload failed: {exc}", 503, "object_storage_unavailable") from exc
        if not response.ok:
            raise AppError(f"Object storage upload failed ({response.status_code}).", 503, "object_storage_upload_failed")

    def _download_remote(self, key: str, path: Path) -> None:
        if not settings.object_storage_enabled:
            return
        try:
            response = requests.get(self._remote_url(key), headers=self._remote_headers(), timeout=60)
        except requests.RequestException as exc:
            raise AppError(f"Object storage download failed: {exc}", 503, "object_storage_unavailable") from exc
        if not response.ok:
            raise AppError("Object storage object was not found.", 404, "stored_file_missing")
        if len(response.content) > settings.max_upload_bytes:
            raise AppError("Stored object exceeds the configured size limit.", 413, "stored_file_too_large")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)

    async def save_upload(self, upload: UploadFile, category: str = "uploads") -> dict:
        key, path = self._safe_key(upload.filename or "upload.bin", category)
        content_type = getattr(upload, "content_type", None) or "application/octet-stream"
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
        # Temporary integrity uploads should not be retained remotely.
        if settings.object_storage_enabled and category != "temporary":
            try:
                self._upload_remote(path, key, content_type)
            except Exception:
                path.unlink(missing_ok=True)
                raise
        return {"storage_key": key, "path": path, "size_bytes": size, "sha256": digest.hexdigest()}

    def save_bytes(self, content: bytes, category: str, filename: str, content_type: str = "text/plain") -> dict:
        if len(content) > settings.max_upload_bytes:
            raise AppError("Generated file exceeds the configured size limit.", 413, "file_too_large")
        key, path = self._safe_key(filename, category)
        path.write_bytes(content)
        if settings.object_storage_enabled:
            try:
                self._upload_remote(path, key, content_type)
            except Exception:
                path.unlink(missing_ok=True)
                raise
        return {"storage_key": key, "path": path, "size_bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}

    def resolve(self, storage_key: str) -> Path:
        candidate = (self.root / storage_key).resolve()
        if self.root not in candidate.parents:
            raise AppError("Unsafe storage path.", 400, "unsafe_path")
        if not candidate.is_file() and settings.object_storage_enabled:
            self._download_remote(storage_key, candidate)
        return candidate


storage = LocalStorage()
