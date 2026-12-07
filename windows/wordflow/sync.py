"""可跨设备传输的学习快照及有版本保护的同步。"""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path, PureWindowsPath
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from wordflow.db import SCHEMA_VERSION

MAX_SNAPSHOT = 64 * 1024 * 1024
EMPTY_REVISION = "empty"

# 顺序由外键依赖决定。设置、密钥、助教 Page 笔记和 AI 请求记录均留在本机。
TABLES = {
    "words": "id", "senses": "id", "documents": "id", "decks": "id",
    "learning_states": "word_id", "word_occurrences": "id", "examples": "id",
    "deck_words": "deck_id, word_id", "study_materials": "document_id",
    "learning_senses": "id", "material_segments": "id", "usage_occurrences": "id",
    "study_sessions": "id", "session_items": "id", "review_logs": "id", "daily_stats": "day",
    "ability_events": "id", "ability_states": "sense_id, ability",
    "manual_known_senses": "sense_id", "studying_senses": "sense_id", "new_word_book": "word_id",
}
LOCAL_COLUMNS = {
    "documents": {"path", "path_key", "file_size", "mtime_ns", "error_message"},
    "study_materials": {"source_path"},
    "session_items": {"audio_path"},
}


class SyncError(Exception):
    pass


class SyncChanged(SyncError):
    pass


@dataclass(frozen=True)
class Snapshot:
    data: bytes
    revision: str


@dataclass(frozen=True)
class SyncResult:
    action: str
    local: str
    remote: str


@dataclass(frozen=True)
class PendingDownload:
    snapshot: Snapshot
    expected_local: str


def _encode(rows: dict) -> bytes:
    return json.dumps({"format": "wordflow-study-1", "schema": SCHEMA_VERSION, "tables": rows},
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _snapshot(data: bytes, rows: dict) -> Snapshot:
    has_progress = any(records for table, records in rows.items() if table != "decks")
    has_custom_decks = any(deck.get("is_default") != 1 for deck in rows["decks"])
    return Snapshot(data, sha256(data).hexdigest() if has_progress or has_custom_decks else EMPTY_REVISION)


@contextmanager
def _read_transaction(connection):
    if connection.in_transaction:
        yield
    else:
        connection.execute("BEGIN")
        try:
            yield
        finally:
            connection.rollback()


def capture_snapshot(store) -> Snapshot:
    with _read_transaction(store.conn):
        existing = {row[0] for row in store.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        rows = {}
        for table, order in TABLES.items():
            omitted = LOCAL_COLUMNS.get(table, ())
            rows[table] = [
                {key: row[key] for key in row.keys() if key not in omitted}
                for row in store.conn.execute(f"SELECT * FROM {table} ORDER BY {order}")
            ] if table in existing else []
    data = _encode(rows)
    if len(data) > MAX_SNAPSHOT:
        raise SyncError("学习数据超过当前同步大小上限（64 MB）。")
    return _snapshot(data, rows)


def read_snapshot(data: bytes) -> tuple[Snapshot, dict]:
    if not data or len(data) > MAX_SNAPSHOT:
        raise SyncError("学习数据文件为空或超过 64 MB。")
    try:
        payload = json.loads(data)
        if not isinstance(payload, dict) or payload.get("format") != "wordflow-study-1":
            raise ValueError
        if payload.get("schema") != SCHEMA_VERSION:
            raise SyncError("云端和本机需使用支持同一学习库版本的 WordFlow。")
        tables = payload["tables"]
        if not isinstance(tables, dict) or tables.keys() != TABLES.keys():
            raise ValueError
        for records in tables.values():
            if not isinstance(records, list) or any(
                not isinstance(row, dict) or any(not isinstance(cell, (str, int, float, type(None))) for cell in row.values())
                for row in records
            ):
                raise ValueError
        if data != _encode(tables):
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise SyncError("云端学习数据格式无效或文件未完整传输。") from exc
    return _snapshot(data, tables), tables


def write_snapshot(path: Path, snapshot: Snapshot) -> Path:
    return write_atomic(path, snapshot.data)


def write_atomic(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=".wordflow-sync-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path


def _document_key(row):
    if row["fingerprint"]:
        return row["kind"], row["fingerprint"]
    return row["kind"], row["title"], row["content"]


def _apply_snapshot(store, snapshot: Snapshot, tables: dict, current: Snapshot, backup_dir: Path) -> None:
    """调用方持有写事务，读校验、替换、外键检查在同一事务内。"""
    store.mark_senses_known([])
    store._ensure_studying_senses_table()
    store._ensure_new_word_book_table()
    conn = store.conn
    columns = {}
    for table in TABLES:
        columns[table] = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")
                          if row[1] not in LOCAL_COLUMNS.get(table, ())]
        if any(row.keys() != set(columns[table]) for row in tables[table]):
            raise SyncError("云端学习数据的字段与当前版本不一致。")

    for row in tables["study_materials"]:
        value = row["pack_path"]
        if not isinstance(value, str):
            raise SyncError("云端学习数据包含无效的素材目录。")
        path = PureWindowsPath(value)
        version = row["active_clip_version"]
        if (path.anchor or not path.parts or ".." in path.parts or ":" in value
                or not isinstance(version, str) or re.fullmatch(r"[A-Za-z0-9_-]*", version) is None):
            raise SyncError("云端学习数据包含无效的素材目录。")

    local_documents = {_document_key(row): row for row in conn.execute("SELECT * FROM documents")}
    local_sources = {row[0]: row[1] for row in conn.execute("SELECT fingerprint, source_path FROM study_materials")}
    local_audio = {(row[0], row[1], row[2], row[3]): row[4] for row in conn.execute(
        "SELECT i.id, s.started_at, i.learning_sense_id, i.occurrence_id, i.audio_path FROM session_items i "
        "JOIN study_sessions s ON s.id=i.session_id WHERE i.audio_path IS NOT NULL"
    )}
    active_id = store.get_setting("active_study_plan")
    active_key = next((key for key, row in local_documents.items() if str(row["id"]) == active_id), None)
    if current.revision != EMPTY_REVISION:
        write_snapshot(backup_dir / f"wordflow-before-sync-{current.revision}.json", current)

    try:
        old_ai_links = list(conn.execute("SELECT a.id, w.lemma FROM ai_records a JOIN words w ON w.id = a.word_id"))
        for table in reversed(TABLES):
            conn.execute(f"DELETE FROM {table}")
        for table, fields in columns.items():
            marks = ",".join("?" for _ in fields)
            conn.executemany(f"INSERT INTO {table} ({','.join(fields)}) VALUES ({marks})",
                             ([row[field] for field in fields] for row in tables[table]))
        new_active = 0
        for row in tables["documents"]:
            key = _document_key(row)
            old = local_documents.get(key)
            if old:
                conn.execute("UPDATE documents SET path=?, path_key=?, file_size=?, mtime_ns=? WHERE id=?",
                             (old["path"], old["path_key"], old["file_size"], old["mtime_ns"], row["id"]))
            if key == active_key and row["study_plan"]:
                new_active = row["id"]
        if active_id is not None:
            store.set_setting("active_study_plan", str(new_active))
        for row in tables["study_materials"]:
            source = local_sources.get(row["fingerprint"])
            if source:
                conn.execute("UPDATE study_materials SET source_path=? WHERE document_id=?", (source, row["document_id"]))
        sessions = {row["id"]: row["started_at"] for row in tables["study_sessions"]}
        for row in tables["session_items"]:
            path = local_audio.get((row["id"], sessions.get(row["session_id"]), row["learning_sense_id"], row["occurrence_id"]))
            if path:
                conn.execute("UPDATE session_items SET audio_path=? WHERE id=?", (path, row["id"]))
        conn.executemany("UPDATE ai_records SET word_id=(SELECT id FROM words WHERE lemma=?) WHERE id=?",
                         ((lemma, record_id) for record_id, lemma in old_ai_links))
        if conn.execute("PRAGMA foreign_key_check").fetchone() or capture_snapshot(store).revision != snapshot.revision:
            raise SyncError("云端数据未通过学习记录一致性检查。")
    except (sqlite3.Error, OverflowError) as exc:
        raise SyncError("云端数据含无效学习记录，原有学习库已保留。") from exc


def accept_snapshot(store, data: bytes, expected: str, backup_dir: Path, *, remember: bool = False) -> str:
    snapshot, tables = read_snapshot(data)
    if snapshot.revision == EMPTY_REVISION:
        raise SyncError("空快照无法覆盖学习库。")
    with store.tx():
        current = capture_snapshot(store)
        if snapshot.revision != current.revision:
            if current.revision != expected:
                raise SyncChanged("学习数据在同步期间有更新，请重新同步。")
            _apply_snapshot(store, snapshot, tables, current, backup_dir)
        if remember:
            store.set_setting("cloud_sync_revision", snapshot.revision)
    return snapshot.revision


def normalize_endpoint(url: str) -> str:
    try:
        parts = urlsplit(url.strip())
        if (not parts.hostname or parts.username or parts.password or parts.query or parts.fragment
                or (parts.scheme != "https" and not (parts.scheme == "http" and parts.hostname in {"127.0.0.1", "::1", "localhost"}))):
            raise ValueError
        parts.port  # 校验端口格式
    except ValueError as exc:
        raise SyncError("请输入有效的 HTTPS 同步地址。本机测试可使用 HTTP 回环地址。") from exc
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/") or "/sync", "", ""))


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _request(url: str, token: str, *, data: bytes | None = None, revision: str = "",
             method: str = "GET", content_type: str = "application/json", allow_missing: bool = False):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    body = data
    if data is not None:
        headers.update({"Content-Type": content_type, "If-Match": f'"{revision}"'})
        method = "PUT"
        if content_type == "application/zip":
            headers["Content-Length"] = str(len(data))
            view = memoryview(data)
            body = (view[start:start + 65536] for start in range(0, len(data), 65536))
    try:
        return build_opener(_NoRedirect()).open(Request(url, body, headers, method=method), timeout=12)
    except HTTPError as exc:
        if exc.code == 404 and allow_missing:
            return exc
        with exc:
            if exc.code == 409:
                raise SyncError("请先在设置中同步当前学习计划，再同步它的原声。") from exc
            if exc.code == 412:
                raise SyncChanged("云端学习库刚刚更新，请重新同步。") from exc
            if exc.code == 401:
                raise SyncError("服务器拒绝了同步密钥，请检查设置。") from exc
            if exc.code == 422:
                raise SyncError("服务器未接受这份同步文件，请核对文件和两端的 WordFlow 版本。") from exc
            raise SyncError(f"同步服务器返回 HTTP {exc.code}。请检查同步地址和服务器状态。") from exc
    except (OSError, URLError, ValueError) as exc:
        raise SyncError("无法连接同步服务器，请检查网络、地址和 HTTPS 证书。") from exc


def sync_progress(store, url: str, token: str, backup_dir: Path, *, choice: str = "",
                  conflict: SyncResult | None = None, defer_download: bool = False) -> SyncResult | PendingDownload:
    url = normalize_endpoint(url)
    if not token or re.fullmatch(r"[\x21-\x7e]+", token) is None:
        raise SyncError("请填写服务器提供的同步密钥。")
    local = capture_snapshot(store)
    base = store.get_setting("cloud_sync_revision", "")
    with _request(url, token) as response:
        if response.status == 204 and response.headers.get("ETag") == '"empty"':
            remote = Snapshot(b"", EMPTY_REVISION)
        elif response.status == 200:
            try:
                remote, _ = read_snapshot(response.read(MAX_SNAPSHOT + 1))
            except (OSError, HTTPException) as exc:
                raise SyncError("云端文件下载中断，请重新同步。") from exc
            if response.headers.get("ETag") != f'"{remote.revision}"' or remote.revision == EMPTY_REVISION:
                raise SyncError("云端快照完整性校验失败，请重新同步。")
        else:
            raise SyncError("服务器未返回可识别的 WordFlow 学习文件。")

    if choice and (choice not in {"local", "remote"} or conflict != SyncResult("conflict", local.revision, remote.revision)):
        raise SyncChanged("同步冲突中的数据已更新，请重新比较本机和云端。")
    if local.revision == remote.revision:
        store.set_setting("cloud_sync_revision", local.revision)
        return SyncResult("current", local.revision, remote.revision)
    if local.revision != EMPTY_REVISION and (
        choice == "local" or (not choice and (remote.revision == base or (remote.revision == EMPTY_REVISION and not base)))
    ):
        with _request(url, token, data=local.data, revision=remote.revision) as response:
            if response.status != 204 or response.headers.get("ETag") != f'"{local.revision}"':
                raise SyncError("服务器未确认同步版本，请重新同步以核对学习库。")
        store.set_setting("cloud_sync_revision", local.revision)
        return SyncResult("uploaded", local.revision, local.revision)
    if remote.revision != EMPTY_REVISION and (choice == "remote" or (not choice and local.revision in {base, EMPTY_REVISION})):
        if defer_download:
            return PendingDownload(remote, local.revision)
        accept_snapshot(store, remote.data, local.revision, backup_dir, remember=True)
        return SyncResult("downloaded", remote.revision, remote.revision)
    return SyncResult("conflict", local.revision, remote.revision)
