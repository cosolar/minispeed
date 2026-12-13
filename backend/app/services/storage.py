"""存储层：内容寻址 + 落盘加密 + 引用计数。"""

from __future__ import annotations

import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core import crypto
from app.core.config import settings
from app.core.security import _fernet
from app.models import Blob


@dataclass
class StoreResult:
    blob: Blob
    created: bool


def _blob_path(sha256: str) -> Path:
    return settings.blob_dir / sha256[:2] / sha256[2:4] / f"{sha256}.mspd"


def rel_path_of(path: Path) -> str:
    return path.relative_to(settings.data_dir).as_posix()


def abs_path(rel: str) -> Path:
    return settings.data_dir / rel


def register_blob(db: Session, tmp_file: Path, sha256: str, plain_size: int) -> StoreResult:
    existing = db.scalar(select(Blob).where(Blob.sha256 == sha256))
    if existing is not None:
        # 原子自增，避免并发上传同一文件时引用计数丢失更新
        bumped = db.execute(
            update(Blob).where(Blob.id == existing.id).values(ref_count=Blob.ref_count + 1)
        )
        if bumped.rowcount:
            tmp_file.unlink(missing_ok=True)
            db.refresh(existing)
            return StoreResult(blob=existing, created=False)

    key, file_nonce = crypto.new_file_key()
    target = _blob_path(sha256)
    written = crypto.encrypt_file(tmp_file, target, key, file_nonce)
    tmp_file.unlink(missing_ok=True)

    blob = Blob(
        sha256=sha256,
        size=plain_size,
        stored_size=written,
        rel_path=rel_path_of(target),
        key_enc=_fernet.encrypt(key).decode(),
        ref_count=1,
    )
    db.add(blob)
    db.flush()
    return StoreResult(blob=blob, created=True)


def decrypted_stream(blob: Blob):
    key = _fernet.decrypt(blob.key_enc.encode())
    return crypto.decrypt_iter(abs_path(blob.rel_path), key)


def delete_blob_file(blob: Blob) -> int:
    path = abs_path(blob.rel_path)
    freed = blob.stored_size
    path.unlink(missing_ok=True)
    parent = path.parent
    for _ in range(2):
        try:
            parent.rmdir()
        except OSError:
            break
        parent = parent.parent
    return freed


def release_blob(db: Session, blob: Blob | None) -> int:
    """分享删除时释放引用，引用归零则删除密文文件。"""
    if blob is None:
        return 0
    # 原子自减后再判断是否归零，避免并发释放时重复删除或残留
    db.execute(update(Blob).where(Blob.id == blob.id).values(ref_count=Blob.ref_count - 1))
    db.flush()
    remaining = db.scalar(select(Blob.ref_count).where(Blob.id == blob.id))
    if remaining is None:
        return 0
    if remaining <= 0:
        removed = db.execute(delete(Blob).where(Blob.id == blob.id, Blob.ref_count <= 0))
        if removed.rowcount:
            freed = delete_blob_file(blob)
            db.expunge(blob)
            return freed
    return 0


def storage_usage(db: Session) -> dict:
    from sqlalchemy import func

    total_blobs, total_bytes, total_stored = db.execute(
        select(
            func.count(Blob.id),
            func.coalesce(func.sum(Blob.size), 0),
            func.coalesce(func.sum(Blob.stored_size), 0),
        )
    ).one()

    usage = shutil.disk_usage(settings.data_dir)
    # 目录实际占用（用于校准数据库与磁盘差异）
    actual = 0
    for root, _dirs, files in os.walk(settings.blob_dir):
        for name in files:
            try:
                actual += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return {
        "blob_count": int(total_blobs or 0),
        "blob_bytes": int(total_bytes or 0),
        "stored_bytes": int(total_stored or 0),
        "actual_bytes": actual,
        "disk_total": usage.total,
        "disk_used": usage.used,
        "disk_free": usage.free,
        "disk_percent": round(usage.used / usage.total * 100, 1) if usage.total else 0,
    }


def new_upload_dir() -> tuple[str, Path]:
    upload_id = uuid.uuid4().hex
    path = settings.tmp_dir / upload_id
    path.mkdir(parents=True, exist_ok=True)
    return upload_id, path
