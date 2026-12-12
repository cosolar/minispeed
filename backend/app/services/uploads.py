"""上传会话：分片暂存、断点续传与合并校验。"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from app.core.config import settings
from app.core.crypto import sha256_file


class UploadSessionError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class UploadSession:
    def __init__(self, upload_id: str, path: Path) -> None:
        self.id = upload_id
        self.path = path
        self.meta_path = path / "meta.json"
        self.chunk_dir = path / "chunks"

    # --- 生命周期 -------------------------------------------------
    @classmethod
    def create(cls, meta: dict) -> "UploadSession":
        upload_id, path = storage_new_dir()
        session = cls(upload_id, path)
        session.chunk_dir.mkdir(parents=True, exist_ok=True)
        meta = {**meta, "created_at": time.time()}
        session.meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        return session

    @classmethod
    def load(cls, upload_id: str) -> "UploadSession":
        if not upload_id.isalnum() or len(upload_id) < 16:
            raise UploadSessionError("上传会话无效", 404)
        path = settings.tmp_dir / upload_id
        session = cls(upload_id, path)
        if not session.meta_path.exists():
            raise UploadSessionError("上传会话不存在或已过期", 404)
        if time.time() - session.meta["created_at"] > settings.upload_session_ttl_hours * 3600:
            session.destroy()
            raise UploadSessionError("上传会话已过期，请重新上传", 410)
        return session

    @property
    def meta(self) -> dict:
        return json.loads(self.meta_path.read_text(encoding="utf-8"))

    def destroy(self) -> None:
        shutil.rmtree(self.path, ignore_errors=True)

    # --- 分片 -----------------------------------------------------
    def chunk_path(self, index: int) -> Path:
        return self.chunk_dir / f"{index:06d}.part"

    async def save_chunk(self, index: int, stream) -> int:
        meta = self.meta
        total_chunks = meta["total_chunks"]
        if index < 0 or index >= total_chunks:
            raise UploadSessionError("分片序号超出范围")
        written = 0
        tmp = self.chunk_path(index).with_suffix(".tmp")
        with tmp.open("wb") as handle:
            async for block in stream:
                written += len(block)
                if written > settings.chunk_size + 1024:
                    handle.close()
                    tmp.unlink(missing_ok=True)
                    raise UploadSessionError("分片体积超过限制")
                handle.write(block)
        tmp.replace(self.chunk_path(index))
        return written

    def uploaded_indexes(self) -> list[int]:
        return sorted(
            int(path.stem.split(".")[0])
            for path in self.chunk_dir.glob("*.part")
        )

    def assemble(self) -> Path:
        meta = self.meta
        missing = [i for i in range(meta["total_chunks"]) if not self.chunk_path(i).exists()]
        if missing:
            raise UploadSessionError(f"还有 {len(missing)} 个分片未上传完成")
        merged = self.path / "merged.bin"
        with merged.open("wb") as out:
            for index in range(meta["total_chunks"]):
                with self.chunk_path(index).open("rb") as handle:
                    shutil.copyfileobj(handle, out, length=1024 * 1024)
        size = merged.stat().st_size
        if size != meta["size"]:
            merged.unlink(missing_ok=True)
            raise UploadSessionError(f"文件大小不一致：期望 {meta['size']} 字节，实际 {size} 字节")
        actual_sha = sha256_file(merged)
        if meta.get("sha256") and actual_sha.lower() != meta["sha256"].lower():
            merged.unlink(missing_ok=True)
            raise UploadSessionError("文件校验失败，内容可能在上传过程中损坏，请重试")
        return merged


def storage_new_dir() -> tuple[str, Path]:
    import uuid

    upload_id = uuid.uuid4().hex
    path = settings.tmp_dir / upload_id
    path.mkdir(parents=True, exist_ok=True)
    return upload_id, path


def cleanup_stale_sessions() -> int:
    """清理超过 TTL 的未完成上传。"""
    removed = 0
    now = time.time()
    for path in settings.tmp_dir.iterdir():
        if not path.is_dir():
            continue
        meta_file = path / "meta.json"
        expired = True
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                expired = now - meta.get("created_at", 0) > settings.upload_session_ttl_hours * 3600
            except (json.JSONDecodeError, OSError):
                expired = True
        else:
            try:
                expired = now - path.stat().st_mtime > settings.upload_session_ttl_hours * 3600
            except OSError:
                expired = True
        if expired:
            shutil.rmtree(path, ignore_errors=True)
            removed += 1
    return removed
