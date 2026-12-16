"""Object storage interface. Only a LOCAL DISK adapter (development) exists; an S3-compatible adapter
with encryption and signed URLs is still to be written (OPEN_DECISIONS 9)."""
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class ObjectStorage(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> None: ...
    def get(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...


class LocalDiskStorage:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if self.root not in p.parents:
            raise ValueError("invalid storage key")
        return p

    def put(self, key: str, data: bytes, content_type: str) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


def get_storage() -> ObjectStorage:
    s = get_settings()
    if s.storage_backend == "local" and s.app_env == "development":
        return LocalDiskStorage(s.storage_local_root)
    raise RuntimeError("No production-grade storage adapter is configured yet.")
