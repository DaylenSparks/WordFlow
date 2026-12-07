"""单用户同步服务。只监听本机，由已有 HTTPS 反向代理提供远程接入。"""

from __future__ import annotations

import argparse
import hmac
import os
import re
import shutil
import sqlite3
from contextlib import closing
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from wordflow.android_sync import ANDROID_MEDIA_TYPE, android_library_id, android_progress, apply_android_attempts
from wordflow.paths import database_path
from wordflow.store import Store
from wordflow.sync import EMPTY_REVISION, MAX_SNAPSHOT, SyncChanged, SyncError, accept_snapshot, capture_snapshot, write_atomic
from wordflow.sync_audio import AUDIO_ROUTE, MAX_AUDIO_PACKAGE, audio_key, validate_audio


def create_server(db_path: Path, token: str, port: int) -> ThreadingHTTPServer:
    if re.fullmatch(r"[A-Za-z0-9_~-]{32,256}", token) is None:
        raise ValueError("WORDFLOW_SYNC_TOKEN 需要至少 32 位随机字符。")
    with closing(Store(db_path)):
        pass
    backup_dir = db_path.parent / "sync-history"
    audio_dir = db_path.parent / "sync-media"

    class Handler(BaseHTTPRequestHandler):
        def setup(self) -> None:
            super().setup()
            self.connection.settimeout(20)

        def _reply(self, status: int, revision: str = "", data: bytes = b"", *, media_type: str = "application/json") -> None:
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            if revision:
                self.send_header("ETag", f'"{revision}"')
            if data:
                self.send_header("Content-Type", f"{media_type}; charset=utf-8")
            self.end_headers()
            if data:
                self.wfile.write(data)

        def _authorized(self) -> bool:
            if self.path != "/sync" and AUDIO_ROUTE.fullmatch(self.path) is None:
                self._reply(404)
                return False
            authorization = self.headers.get("Authorization", "").encode("utf-8")
            if not hmac.compare_digest(authorization, f"Bearer {token}".encode("ascii")):
                self._reply(401)
                return False
            return True

        def do_GET(self) -> None:
            if not self._authorized():
                return
            route = AUDIO_ROUTE.fullmatch(self.path)
            if route:
                self._get_audio(route.groups())
                return
            try:
                with closing(Store.open_existing(db_path)) as store:
                    library_id = android_library_id(store) if self.headers.get("Accept") == ANDROID_MEDIA_TYPE else None
                    snapshot = capture_snapshot(store)
                if library_id:
                    self._reply(200, snapshot.revision, android_progress(snapshot, library_id), media_type=ANDROID_MEDIA_TYPE)
                    return
            except (SyncError, OSError, sqlite3.Error):
                self._reply(503)
                return
            if snapshot.revision == EMPTY_REVISION:
                self._reply(204, EMPTY_REVISION)
            else:
                self._reply(200, snapshot.revision, snapshot.data)

        def _read_body(self, maximum: int) -> bytes | None:
            length = self.headers.get("Content-Length", "")
            if self.headers.get("Transfer-Encoding") or not length.isascii() or not length.isdecimal() or len(length) > 9:
                self._reply(411)
                return
            size = int(length)
            if not 0 < size <= maximum:
                self._reply(413)
                return
            data = self.rfile.read(size)
            if len(data) != size:
                self._reply(400)
                return None
            return data

        def do_PUT(self) -> None:
            if not self._authorized():
                return
            expected = re.fullmatch(r'"(empty|[0-9a-f]{64})"', self.headers.get("If-Match", ""))
            if expected is None:
                self._reply(428)
                return
            route = AUDIO_ROUTE.fullmatch(self.path)
            try:
                data = self._read_body(MAX_AUDIO_PACKAGE if route else MAX_SNAPSHOT)
                if data is None:
                    return
                if route:
                    self._put_audio(route.groups(), expected.group(1), data)
                    return
                with closing(Store.open_existing(db_path)) as store:
                    if self.headers.get("Accept") == ANDROID_MEDIA_TYPE:
                        revision = apply_android_attempts(store, data, expected.group(1))
                    else:
                        revision = accept_snapshot(store, data, expected.group(1), backup_dir)
            except SyncChanged:
                self._reply(412)
                return
            except SyncError:
                self._reply(422)
                return
            except (OSError, sqlite3.Error, UnicodeError):
                self._reply(503)
                return
            self._reply(204, revision)

        def do_HEAD(self) -> None:
            if self._authorized():
                route = AUDIO_ROUTE.fullmatch(self.path)
                if route:
                    self._get_audio(route.groups(), head=True)
                else:
                    self._reply(405)

        def _audio_current(self, store, key: tuple[str, str]) -> bool:
            material = store.find_material(key[0])
            return audio_key(material) == key and store.is_study_plan(material["document_id"])

        def _audio_files(self, key: tuple[str, str]) -> tuple[Path, str]:
            reference = audio_dir / f"{sha256(''.join(key).encode('ascii')).hexdigest()}.ref"
            try:
                revision = reference.read_text(encoding="ascii")
            except FileNotFoundError:
                revision = EMPTY_REVISION
            if not re.fullmatch(r"empty|[0-9a-f]{64}", revision):
                raise OSError("Invalid audio revision")
            return reference, revision

        def _get_audio(self, key: tuple[str, str], *, head: bool = False) -> None:
            try:
                with closing(Store.open_existing(db_path)) as store:
                    with store.tx():
                        if not self._audio_current(store, key):
                            self._reply(409)
                            return
                        _, revision = self._audio_files(key)
                if revision == EMPTY_REVISION:
                    self._reply(404)
                    return
                path = audio_dir / f"{revision}.zip"
                with path.open("rb") as archive:
                    self.send_response(200)
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(os.fstat(archive.fileno()).st_size))
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("ETag", f'"{revision}"')
                    self.end_headers()
                    if not head:
                        shutil.copyfileobj(archive, self.wfile)
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                return
            except (OSError, sqlite3.Error, UnicodeError):
                self._reply(503)

        def _put_audio(self, key: tuple[str, str], expected: str, data: bytes) -> None:
            validate_audio(data)
            revision = sha256(data).hexdigest()
            with closing(Store.open_existing(db_path)) as store, store.tx():
                if not self._audio_current(store, key):
                    self._reply(409)
                    return
                reference, current = self._audio_files(key)
                if current != revision:
                    if current != expected:
                        raise SyncChanged("原声包版本已变化。")
                    archive = audio_dir / f"{revision}.zip"
                    if not archive.is_file():
                        write_atomic(archive, data)
                    write_atomic(reference, revision.encode("ascii"))
            self._reply(204, revision)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--db", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with create_server(args.db or database_path(), os.environ.get("WORDFLOW_SYNC_TOKEN", ""), args.port) as server:
            server.serve_forever()
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
