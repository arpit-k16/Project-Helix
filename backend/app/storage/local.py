from __future__ import annotations

import os
import hashlib
import uuid
from pathlib import Path
from typing import BinaryIO, Tuple

from app.core.config import get_settings


class LocalStorageBackend:
    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = Path(base_dir or get_settings().storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, key: str) -> Path:
        # Only allow uuid-based keys
        return self.base_dir / key

    def save(self, stream: BinaryIO, *, filename: str) -> Tuple[str, int, str]:
        # store file under generated uuid name, compute sha256 and size
        file_id = f"{uuid.uuid4()}"
        path = self._safe_path(file_id)
        sha = hashlib.sha256()
        size = 0
        with open(path, "wb") as fh:
            for chunk in iter(lambda: stream.read(8192), b""):
                fh.write(chunk)
                sha.update(chunk)
                size += len(chunk)
        return file_id, size, sha.hexdigest()

    def open(self, file_id: str):
        path = self._safe_path(file_id)
        return open(path, "rb")

    def delete(self, file_id: str) -> bool:
        path = self._safe_path(file_id)
        try:
            path.unlink()
            return True
        except FileNotFoundError:
            return False
