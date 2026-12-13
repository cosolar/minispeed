"""文件落盘加密：AES-256-GCM 分块流式加解密。

格式（.mspd）::

    magic(6) | file_nonce(8) | chunk*
    chunk   = ciphertext_len(4, big-endian) | ciphertext

每个分块的 AAD 绑定 magic、file_nonce 与分块序号，防止重排、截断与跨文件拼接。
分块大小 1 MiB，恒定内存占用，可处理超大文件。
"""

from __future__ import annotations

import hashlib
import os
import struct
import tempfile
from collections.abc import Iterator
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAGIC = b"MSPD1\x00"
FILE_NONCE_SIZE = 8
CHUNK_SIZE = 1024 * 1024
MAX_CHUNK_SIZE = CHUNK_SIZE + 16


class DecryptError(RuntimeError):
    """文件完整性校验失败。"""


def sha256_file(path: Path, block_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            block = handle.read(block_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _aad(file_nonce: bytes, index: int) -> bytes:
    return MAGIC + file_nonce + struct.pack(">I", index)


def encrypt_file(src: Path, dst: Path, key: bytes, file_nonce: bytes) -> int:
    """把明文文件加密为 dst，返回密文字节数。"""
    aes = AESGCM(key)
    written = 0
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(dst.parent), suffix=".part")
    try:
        with os.fdopen(fd, "wb") as out, src.open("rb") as handle:
            out.write(MAGIC + file_nonce)
            written += len(MAGIC) + len(file_nonce)
            index = 0
            while True:
                block = handle.read(CHUNK_SIZE)
                if not block:
                    break
                sealed = aes.encrypt(
                    file_nonce + struct.pack(">Q", index), block, _aad(file_nonce, index)
                )
                out.write(struct.pack(">I", len(sealed)))
                out.write(sealed)
                written += 4 + len(sealed)
                index += 1
        os.replace(tmp_name, dst)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return written


def decrypt_iter(path: Path, key: bytes) -> Iterator[bytes]:
    """流式解密，供下载接口直接推流。"""
    aes = AESGCM(key)
    with path.open("rb") as handle:
        header = handle.read(len(MAGIC) + FILE_NONCE_SIZE)
        if len(header) != len(MAGIC) + FILE_NONCE_SIZE or not header.startswith(MAGIC):
            raise DecryptError("无效的加密文件头")
        file_nonce = header[len(MAGIC) :]
        index = 0
        while True:
            raw_len = handle.read(4)
            if not raw_len:
                break
            if len(raw_len) != 4:
                raise DecryptError("加密文件被截断")
            (length,) = struct.unpack(">I", raw_len)
            if length == 0 or length > MAX_CHUNK_SIZE:
                raise DecryptError("加密分块长度异常")
            sealed = handle.read(length)
            if len(sealed) != length:
                raise DecryptError("加密文件被截断")
            try:
                yield aes.decrypt(
                    file_nonce + struct.pack(">Q", index), sealed, _aad(file_nonce, index)
                )
            except Exception as exc:  # InvalidTag
                raise DecryptError("文件校验失败，可能已被篡改") from exc
            index += 1


def new_file_key() -> tuple[bytes, bytes]:
    return AESGCM.generate_key(bit_length=256), os.urandom(FILE_NONCE_SIZE)


def wrapped_size(plain_size: int) -> int:
    """估算加密后体积。"""
    chunks = max(1, -(-plain_size // CHUNK_SIZE))
    return len(MAGIC) + FILE_NONCE_SIZE + plain_size + chunks * (16 + 4)
