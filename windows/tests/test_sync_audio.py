import json
from contextlib import closing
from io import BytesIO
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pytest

from wordflow.dictionary import Dictionary
from wordflow.extract import ExtractOptions
from wordflow.importer import Importer
from wordflow.materials import active_clip_dir, sentence_rows
from wordflow.store import Store
from wordflow.sync import SyncError, sync_progress
from wordflow.sync_audio import audio_key, pack_audio, sync_plan_audio, validate_audio
from wordflow.sync_server import create_server


def _write_clip(folder: Path, text: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.json").write_text(json.dumps([
        {"id": "001", "text": text, "translation": "苹果", "audio_source": "original"},
    ]), encoding="utf-8")
    (folder / "001.mp3").write_bytes(b"ID3-test-original")


def test_audio_sync_uses_plan_version_and_restores_only_playback_files(tmp_path):
    cloud = tmp_path / "server" / "cloud.db"
    token = "test-wordflow-audio-token-long-enough"
    with create_server(cloud, token, 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}/sync"
        try:
            with closing(Store(tmp_path / "one.db")) as one, closing(Store(tmp_path / "two.db")) as two:
                plan_id = Importer(one, Dictionary(None), ExtractOptions()).import_article("A test plan", "An apple.").document_id
                one.set_study_plan(plan_id)
                fingerprint = "a" * 64
                pack_path = f"materials/{fingerprint}"
                one.link_material(plan_id, fingerprint, "source.mp4", "media", pack_path, entry_kind="video_talk")
                one.update_material_config(plan_id, active_clip_version="v-current")
                source, destination = (tmp_path / "one"), (tmp_path / "two")
                folder = source / pack_path
                _write_clip(folder / "sentences_by_sentence", "Outdated clip.")
                active = folder / "clip_sets" / "v-current"
                _write_clip(active, "An apple.")
                (folder / "talk.wav").write_bytes(b"RIFF")
                (active / "notes.txt").write_text("not for playback", encoding="utf-8")

                with pytest.raises(SyncError, match="先在设置中同步"):
                    sync_plan_audio(one, source, plan_id, url, token, upload=True)
                assert sync_progress(one, url, token, tmp_path).action == "uploaded"
                assert sync_progress(two, url, token, tmp_path).action == "downloaded"
                with pytest.raises(SyncError, match="还没有这一版"):
                    sync_plan_audio(two, destination, plan_id, url, token, upload=False)

                assert sync_plan_audio(one, source, plan_id, url, token, upload=True) == ("uploaded", 1)
                assert sync_plan_audio(one, source, plan_id, url, token, upload=True) == ("current", 1)
                remote_folder = destination / pack_path
                _write_clip(remote_folder / "sentences_by_sentence", "Different locally cached version.")
                assert not sentence_rows(remote_folder, "v-current")
                assert sync_plan_audio(two, destination, plan_id, url, token, upload=False) == ("downloaded", 1)
                restored = active_clip_dir(remote_folder, "v-current")
                assert sorted(p.name for p in restored.iterdir()) == ["001.mp3", "index.json"]
                assert (restored / "001.mp3").read_bytes() == (active / "001.mp3").read_bytes()
                assert sentence_rows(remote_folder, "v-current")[0]["text"] == "An apple."
                assert (remote_folder / "sentences_by_sentence" / "001.mp3").is_file()
                assert sync_plan_audio(two, destination, plan_id, url, token, upload=False) == ("current", 1)

                key = audio_key(one.get_material(plan_id))
                request = Request(f"{url}/media/{'/'.join(key)}", data=pack_audio(active)[0], method="PUT",
                                  headers={"If-Match": '"empty"', "Authorization": f"Bearer {token}"})
                with urlopen(request, timeout=5) as response:
                    assert response.status == 204  # 同一内容的重试可安全成功
                _write_clip(active, "Changed index.")
                request.data = pack_audio(active)[0]
                with pytest.raises(HTTPError) as exc:
                    urlopen(request, timeout=5)
                assert exc.value.code == 412
                exc.value.close()

                assert sync_plan_audio(one, source, plan_id, url, token, upload=True) == ("uploaded", 1)
                assert sync_plan_audio(two, destination, plan_id, url, token, upload=False) == ("downloaded", 1)
                assert sentence_rows(remote_folder, "v-current")[0]["text"] == "Changed index."
                prior = next(restored.parent.glob(".v-current-previous-*"))
                assert "An apple." in (prior / "index.json").read_text(encoding="utf-8")

                one.update_material_config(plan_id, active_clip_version="v-next")
                assert sync_progress(one, url, token, tmp_path).action == "uploaded"
                with pytest.raises(SyncError, match="先在设置中同步"):
                    sync_plan_audio(two, destination, plan_id, url, token, upload=False)
        finally:
            server.shutdown()
            thread.join(timeout=5)


def test_audio_validator_rejects_other_paths_and_unlisted_files(tmp_path):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("index.json", '[{"id":"001","text":"An apple."}]')
        archive.writestr("001.mp3", b"ID3-test-original")
        archive.writestr("../outside.mp3", b"ID3-extraneous")
    with pytest.raises(SyncError, match="原声包未通过校验"):
        validate_audio(stream.getvalue(), tmp_path)
    assert not list(tmp_path.iterdir())
