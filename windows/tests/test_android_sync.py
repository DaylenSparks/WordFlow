import json
from contextlib import closing
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from wordflow.android_sync import ANDROID_MEDIA_TYPE
from wordflow.store import Store
from wordflow.sync import capture_snapshot, sync_progress
from wordflow.sync_server import create_server


def test_android_roundtrip_with_desktop_and_transactional_undo(tmp_path):
    cloud = tmp_path / "cloud.db"
    token = "a" * 32
    with create_server(cloud, token, 0) as server, closing(Store(tmp_path / "pc.db")) as desktop:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}/sync"
        library_id = None

        def request(events=None, revision=None, secret=token, target=None):
            headers = {"Accept": ANDROID_MEDIA_TYPE, "Authorization": "Bearer " + secret}
            if revision is not None:
                headers["If-Match"] = f'"{revision}"'
            body = None if events is None else json.dumps({
                "format": "wordflow-android-attempts-1", "events": events, "library_id": target or library_id,
            }).encode()
            with urlopen(Request(url, headers=headers, data=body, method="GET" if body is None else "PUT"), timeout=5) as response:
                data = response.read()
                if data:
                    assert response.headers.get_content_type() == ANDROID_MEDIA_TYPE
                return response.headers["ETag"].strip('"'), json.loads(data) if data else None

        def fails(code, *args, **kwargs):
            with pytest.raises(HTTPError) as error:
                request(*args, **kwargs)
            assert error.value.code == code
            error.value.close()

        try:
            empty, data = request()
            library_id = data["library_id"]
            assert len(library_id) == 32
            assert empty == "empty" and data["plans"] == [] and data["format"] == "wordflow-android-progress-1"
            fails(401, secret="wrong")
            stamp = "2026-01-02T08:00:00+00:00"
            plan = desktop.upsert_document({"kind": "article", "title": "River", "content": "🌊 bank",
                                            "imported_at": stamp, "updated_at": stamp})
            desktop.set_study_plan(plan)
            word = desktop.ensure_word("bank", "bank", None)
            sense = desktop.create_learning_sense(word, pos="n", gloss_zh="河岸")["id"]
            desktop.replace_document_segments(plan, [{"text": "🌊 bank", "translation": "河岸"}], [{
                "segment_seq": 0, "word_id": word, "sense_id": sense, "surface": "bank", "char_start": 2, "char_end": 6,
                "match_status": "confirmed",
            }])
            desktop.ensure_word("word-without-senses", "word-without-senses", None)
            assert sync_progress(desktop, url, token, tmp_path).action == "uploaded"
            with closing(Store.open_existing(cloud)) as store:
                store.set_setting("ai_api_key", "device-only-value")
                store.conn.execute("CREATE TABLE custom_notes (note TEXT)")
                with store.tx():
                    store.conn.execute("INSERT INTO custom_notes VALUES ('keep me')")

            baseline, mobile = request()
            assert baseline == capture_snapshot(desktop).revision
            assert mobile["library_id"] == library_id
            assert desktop.get_setting("android_sync_library_id") is None
            assert mobile["senses"][0]["id"] == sense
            assert mobile["senses"][0]["plan_ids"] == [str(plan)] and mobile["plans"][0]["segments"][0]["text_en"] == "🌊 bank"
            assert "device-only-value" not in str(mobile)
            occ = mobile["occurrences"][0]
            assert (occ["char_start"], occ["char_end"]) == (3, 7)
            ev = {"id": "evt-001", "idempotency_key": "example:1", "sense_id": sense, "ability": "listen",
                  "outcome": "pass", "audio_source": "tts", "revealed_text": False, "occurrence_id": occ["id"], "created_at": stamp,
                  "undone": False, "speak_evidence": None, "learner_utterance": None, "lesson_id": None, "prompt_given": None}

            fails(428, [ev])
            fails(412, [ev], empty)
            fails(412, [ev], baseline, target="0" * 32)
            fails(422, [{**ev, "audio_source": None}], baseline)
            fails(422, [{**ev, "revealed_text": True}], baseline)
            fails(422, [ev, {**ev, "id": "evt-002", "ability": "speak"}], baseline)
            assert request()[0] == baseline
            revised, _ = request([ev], baseline)
            assert request([ev], revised)[0] == revised
            fails(422, [{**ev, "occurrence_id": None}], revised)
            fails(422, [{**ev, "idempotency_key": "new-key-same-id"}], revised)
            _, mobile = request()
            assert mobile["events"] == [ev]
            assert mobile["senses"][0]["abilities"]["listen"]["verified"]
            assert mobile["daily_stats"][0]["attempts"] == 1
            assert sync_progress(desktop, url, token, tmp_path).action == "downloaded"
            assert desktop.get_ability_state(sense, "listen")["last_audio_source"] == "tts"
            assert desktop.get_word_by_lemma("word-without-senses")

            undo = {**ev, "undone": True}
            undone_version, _ = request([undo], revised)
            assert request([undo], undone_version)[0] == undone_version
            assert request()[1]["events"] == [undo]
            assert not request()[1]["senses"][0]["abilities"]["listen"]["verified"]
            retry = {**ev, "id": "evt-002"}
            redone_version, _ = request([retry], undone_version)
            assert request([retry], redone_version)[0] == redone_version
            assert request([undo], redone_version)[0] == redone_version

            assisted = {**ev, "id": "evt-003", "idempotency_key": "third", "outcome": "fail", "revealed_text": True}
            latest, _ = request([assisted], redone_version)
            fails(422, [{**retry, "undone": True}], latest)
            assert assisted in request()[1]["events"]
            # 手机上先后撤销最近两笔后再作答，上传的数组仍可能按最旧记录在前。
            fresh = {**ev, "id": "evt-004", "idempotency_key": "fourth"}
            request([fresh, {**retry, "undone": True}, {**assisted, "undone": True}], latest)
            active = [e for e in request()[1]["events"] if not e["undone"]]
            assert active == [fresh]
            with closing(Store.open_existing(cloud)) as store:
                assert store.get_setting("ai_api_key") == "device-only-value"
                assert store.conn.execute("SELECT note FROM custom_notes").fetchone()[0] == "keep me"
                native = store.record_attempt(sense_id=sense, ability="read", outcome="pass", idempotency_key="desktop")
            pc_revision, mobile = request()
            pc_event = next(event for event in mobile["events"] if event["id"] == native["event_id"])
            fails(422, [{**pc_event, "undone": True}], pc_revision)
        finally:
            server.shutdown()
            thread.join(timeout=5)
