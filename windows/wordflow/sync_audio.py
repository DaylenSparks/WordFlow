"""传输学习计划当前版本的句子 MP3 与索引。"""

from __future__ import annotations

import json
import re
import shutil
from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZIP_STORED, BadZipFile, ZipFile, ZipInfo

from wordflow.sync import EMPTY_REVISION, SyncChanged, SyncError, _request, normalize_endpoint

MAX_AUDIO_PACKAGE = 128 * 1024 * 1024
_MAX_INDEX = 8 * 1024 * 1024
_CLIP_ID = re.compile(r"[0-9]{1,8}")
_HASH = re.compile(r"[0-9a-f]{64}")
AUDIO_ROUTE = re.compile(r"/sync/media/([0-9a-f]{64})/([0-9a-f]{64})")


def audio_key(material: dict | None) -> tuple[str, str] | None:
    if not material or material["material_kind"] != "media":
        return None
    fingerprint = material["fingerprint"]
    version = material.get("active_clip_version") or ""
    if not _HASH.fullmatch(fingerprint) or not re.fullmatch(r"[A-Za-z0-9_-]*", version):
        return None
    version_data = json.dumps([version, material.get("content_version") or 1]).encode("ascii")
    return fingerprint, sha256(version_data).hexdigest()


def _clip_names(index: bytes) -> list[str]:
    try:
        if not index or len(index) > _MAX_INDEX:
            raise ValueError
        rows = json.loads(index)
        if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
            raise ValueError
        names = []
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("text"), str):
                raise ValueError
            clip_id = str(row.get("id", ""))
            if not _CLIP_ID.fullmatch(clip_id):
                raise ValueError
            names.append(f"{clip_id}.mp3")
        if len(set(names)) != len(names):
            raise ValueError
        return names
    except (ValueError, TypeError, RecursionError) as exc:
        raise SyncError("逐句原声索引不完整或包含无效的片段编号。") from exc


def _mp3_header(header: bytes) -> bool:
    return len(header) >= 3 and (header[:3] == b"ID3" or (header[0] == 0xFF and header[1] & 0xE0 == 0xE0))


def pack_audio(folder: Path) -> tuple[bytes, int]:
    index_path = folder / "index.json"
    if index_path.is_symlink() or not index_path.is_file():
        raise SyncError("本机没有这一版原声。可从云端下载，或在原电脑生成后上传。")
    with index_path.open("rb") as handle:
        index = handle.read(_MAX_INDEX + 1)
    names = _clip_names(index)
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED) as archive:
        archive.writestr(ZipInfo("index.json"), index)
        for name in names:
            path = folder / name
            if path.is_symlink() or not path.is_file():
                raise SyncError("本机原声片段不完整。请先补齐素材或从云端下载。")
            if path.stat().st_size + output.tell() >= MAX_AUDIO_PACKAGE:
                raise SyncError("此计划的原声包超过 128 MiB 同步上限。")
            with path.open("rb") as source:
                header = source.read(3)
                if not _mp3_header(header):
                    raise SyncError("本机有无法识别的 MP3 片段。请先补齐素材。")
                # 固定条目元数据，同一组文件在不同设备上得到相同的摘要。
                with archive.open(ZipInfo(name), "w") as member:
                    member.write(header)
                    shutil.copyfileobj(source, member)
    if output.tell() > MAX_AUDIO_PACKAGE:
        raise SyncError("此计划的原声包超过 128 MiB 同步上限。")
    return output.getvalue(), len(names)


def validate_audio(data: bytes, destination: Path | None = None) -> int:
    """检查文件清单、MP3 文件头和 ZIP 校验和，可写入空的暂存目录。"""
    if not 0 < len(data) <= MAX_AUDIO_PACKAGE:
        raise SyncError("原声同步文件超出大小限制。")
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if (sum(item.file_size for item in entries) > MAX_AUDIO_PACKAGE
                    or any(item.compress_type != ZIP_STORED or item.flag_bits & 1 for item in entries)):
                raise ValueError
            index_info = archive.getinfo("index.json")
            if index_info.file_size > _MAX_INDEX:
                raise ValueError
            index = archive.read(index_info)
            names = _clip_names(index)
            if len(entries) != len(names) + 1 or set(archive.namelist()) != set(names) | {"index.json"}:
                raise ValueError
            for name in names:
                with archive.open(name) as source:
                    header = source.read(3)
                    if not _mp3_header(header):
                        raise ValueError
                    if destination is None:
                        while source.read(1024 * 1024):
                            pass
                    else:
                        with (destination / name).open("xb") as sink:
                            sink.write(header)
                            shutil.copyfileobj(source, sink)
            if destination is not None:
                (destination / "index.json").write_bytes(index)
    except (BadZipFile, EOFError, KeyError, ValueError, RuntimeError, NotImplementedError) as exc:
        raise SyncError("原声包未通过校验，已有原声已保留。") from exc
    return len(names)


@contextmanager
def _material_lock(folder: Path):
    from PySide6.QtCore import QLockFile

    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "import.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise SyncError("这份素材正在处理，请稍后再同步原声。")
    try:
        yield
    finally:
        lock.unlock()


def _install_audio(data: bytes, target: Path) -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent, prefix=".wordflow-audio-") as temporary:
        stage = Path(temporary)
        count = validate_audio(data, stage)
        previous = None
        if target.exists():
            previous = target.with_name(f".{target.name}-previous-{uuid4().hex[:10]}")
            target.rename(previous)
        try:
            stage.rename(target)
        except OSError:
            if previous is not None:
                previous.rename(target)
            raise
    return count


def sync_plan_audio(store, data_dir: Path, plan_id: int, url: str, token: str, *, upload: bool) -> tuple[str, int]:
    from wordflow.materials import active_clip_dir, material_folder

    url = normalize_endpoint(url)
    material = store.get_material(plan_id)
    key = audio_key(material)
    if not key or not store.is_study_plan(plan_id):
        raise SyncError("这份学习计划没有可同步的音视频原声。")
    folder = material_folder(data_dir, material["pack_path"])
    target = active_clip_dir(folder, material.get("active_clip_version") or "")
    if target.is_symlink() or not target.resolve().is_relative_to(folder):
        raise SyncError("本机原声目录无效。")
    endpoint = f"{url}/media/{key[0]}/{key[1]}"
    with _request(endpoint, token, method="HEAD", allow_missing=True) as response:
        if response.status == 404:
            remote = EMPTY_REVISION
        elif response.status == 200 and re.fullmatch(r'"[0-9a-f]{64}"', response.headers.get("ETag", "")):
            remote = response.headers["ETag"][1:-1]
        else:
            raise SyncError("服务器未返回有效的原声版本。")

    local = b""
    count = 0
    if upload or target.is_dir():
        with _material_lock(folder):
            try:
                local, count = pack_audio(target)
            except SyncError:
                if upload:
                    raise
    if local and sha256(local).hexdigest() == remote:
        return "current", count
    if upload:
        with _request(endpoint, token, data=local, revision=remote, content_type="application/zip") as response:
            if response.status != 204 or response.headers.get("ETag") != f'"{sha256(local).hexdigest()}"':
                raise SyncError("服务器未确认原声版本，请重试以核对。")
        return "uploaded", count
    if remote == EMPTY_REVISION:
        raise SyncError("云端还没有这一版原声。请在保存原声的电脑上传。")
    try:
        with _request(endpoint, token) as response:
            data = response.read(MAX_AUDIO_PACKAGE + 1)
            if response.status != 200 or response.headers.get("ETag") != f'"{sha256(data).hexdigest()}"':
                raise SyncError("下载的原声包未通过完整性校验。")
    except (OSError, HTTPException) as exc:
        raise SyncError("原声下载中断，请重试。") from exc
    with _material_lock(folder), store.tx():
        current = store.get_material(plan_id)
        if not store.is_study_plan(plan_id) or audio_key(current) != key or current["pack_path"] != material["pack_path"]:
            raise SyncChanged("学习计划的切句版本已更新，请重新下载原声。")
        return "downloaded", _install_audio(data, target)
