import json
from contextlib import closing
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from wordflow.store import Store
from wordflow.study import StudyService
from wordflow.sync import EMPTY_REVISION, SyncChanged, SyncError, accept_snapshot, capture_snapshot, sync_progress
from wordflow.sync_server import create_server


def test_snapshot_roundtrip_preserves_all_three_books_progress_and_local_settings(tmp_path):
    with closing(Store(tmp_path / "first.db")) as first, closing(Store(tmp_path / "second.db")) as second:
        first.set_setting("ai_api_key", "private-first-device")
        first.set_setting("cloud_sync_token", "private-sync-token")
        second.set_setting("ai_api_key", "private-second-device")
        apple = first.ensure_word("apple", "apple", None)
        peach = first.ensure_word("peach", "peach", None)
        book = first.ensure_word("book", "book", None)
        train = first.ensure_word("train", "train", None)
        first.move_words_to_new_book([peach])
        first.move_words_to_mastered([apple])
        first.move_words_to_studying([book])
        sense = first.create_learning_sense(apple, pos="n", gloss_zh="苹果")
        first.record_attempt(sense_id=sense["id"], ability="read", outcome="pass", idempotency_key="test-read")
        sid = first.create_session("placement", "quiz", None, None, [{"word_id": train}, {"word_id": peach}])
        StudyService(first, None).answer(sid, first.session_items(sid)[0], result="wrong", rating=None, chosen="书")
        snapshot = capture_snapshot(first)
        assert b"private-" not in snapshot.data
        assert capture_snapshot(second).revision == EMPTY_REVISION
        assert accept_snapshot(second, snapshot.data, EMPTY_REVISION, tmp_path) == snapshot.revision
        assert second.get_setting("ai_api_key") == "private-second-device"
        assert [(r["lemma"], r["practice_count"]) for r in second.list_studying_senses()[0]] == [("book", 1)]
        assert "peach" in {r["lemma"] for r in second.list_new_words()[0]}
        assert "apple" in {r["lemma"] for r in second.list_verified_senses(include_manual=True)[0]}
        assert second.get_ability_state(sense["id"], "read")["verified"] == 1
        assert second.get_session(sid)["status"] == "active"
        assert second.load_state(train).wrong_count == 1
        assert second.load_state(train).next_review_at == first.load_state(train).next_review_at
        assert second.session_items(sid)[0]["result"] == "wrong"

        malformed = json.loads(snapshot.data)
        malformed["tables"]["new_word_book"][0]["word_id"] = 999999
        data = json.dumps(malformed, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        with pytest.raises(SyncError):
            accept_snapshot(second, data, snapshot.revision, tmp_path)
        assert capture_snapshot(second) == snapshot


def test_two_desktops_and_phone_writes_share_server_with_conflict_protection(tmp_path):
    cloud_path = tmp_path / "server" / "cloud.db"
    token = "test-wordflow-sync-token-long-enough"
    with create_server(cloud_path, token, 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}/sync"
        try:
            with closing(Store(tmp_path / "one.db")) as one, closing(Store(tmp_path / "two.db")) as two:
                with pytest.raises(SyncError, match="拒绝"):
                    sync_progress(one, url, "wrong-token", tmp_path)
                apple = one.ensure_word("apple", "apple", None)
                assert sync_progress(one, url, token, tmp_path).action == "uploaded"
                assert sync_progress(two, url, token, tmp_path).action == "downloaded"
                assert two.get_word_by_lemma("apple")["id"] == apple

                # 手机插件使用独立连接，在云端数据库回写练习。
                with closing(Store.open_existing(cloud_path)) as mobile:
                    mobile.move_words_to_mastered([apple])
                assert sync_progress(two, url, token, tmp_path).action == "downloaded"
                assert two.load_state(apple).status == "mastered"

                one.ensure_word("local", "local", None)
                conflict = sync_progress(one, url, token, tmp_path)
                assert conflict.action == "conflict"
                assert one.get_word_by_lemma("local") and one.load_state(apple).status != "mastered"
                with closing(Store.open_existing(cloud_path)) as mobile:
                    assert mobile.get_word_by_lemma("local") is None
                    mobile.ensure_word("race", "race", None)
                with pytest.raises(SyncChanged):
                    sync_progress(one, url, token, tmp_path, choice="remote", conflict=conflict)

                request = Request(url, data=capture_snapshot(one).data, method="PUT", headers={
                    "Authorization": f"Bearer {token}", "If-Match": f'"{conflict.remote}"',
                })
                with pytest.raises(HTTPError) as error:
                    urlopen(request, timeout=5)
                assert error.value.code == 412
                error.value.close()

                latest = sync_progress(one, url, token, tmp_path)
                assert sync_progress(one, url, token, tmp_path, choice="remote", conflict=latest).action == "downloaded"
                assert one.get_word_by_lemma("race") and one.get_word_by_lemma("local") is None
                backup = tmp_path / f"wordflow-before-sync-{latest.local}.json"
                assert b'"lemma":"local"' in backup.read_bytes()
                assert sync_progress(one, url, token, tmp_path).action == "current"
        finally:
            server.shutdown()
            thread.join(timeout=5)


def test_nonlocal_http_endpoint_is_rejected_before_connecting(tmp_path):
    with closing(Store(tmp_path / "local.db")) as store:
        with pytest.raises(SyncError, match="HTTPS"):
            sync_progress(store, "http://192.0.2.1/sync", "token", tmp_path)
