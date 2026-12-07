"""Exercise the real FastMCP registry against isolated v7 databases."""
import asyncio
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

pytest.importorskip("mcp.server.fastmcp")
from starlette.testclient import TestClient

from wordflow import coach_contract as coach
from wordflow import mcp_server as mcp
from wordflow.store import Store


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    path = tmp_path / "wordflow.db"
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    monkeypatch.setenv("WORDFLOW_DB", str(path))
    return path


def make_plan(store, title, content):
    pid = store.upsert_document(dict(kind="article", title=title, content=content,
                                     imported_at="2026-01-01", updated_at="2026-01-01"))
    store.set_study_plan(pid)
    return pid


def make_sense(store, lemma, gloss):
    wid = store.ensure_word(lemma, lemma, None)
    return store.create_learning_sense(wid, pos="n", gloss_zh=gloss, source="manual")


@pytest.fixture
def library(isolated):
    store = Store(isolated)
    try:
        sentence = "The bank is near the river bank."
        plan = make_plan(store, "Bank", sentence)
        legacy = make_plan(store, "Bank extended", "An old document.")
        finance, shore = [make_sense(store, "bank", g) for g in ("银行", "河岸")]
        occs = [dict(segment_seq=0, word_id=sense["word_id"], sense_id=sense["id"], surface="bank",
                     char_start=offset, char_end=offset + 4, match_status="confirmed")
                for sense, offset in ((finance, 4), (shore, sentence.rindex("bank")))]
        store.replace_document_segments(plan, [dict(text=sentence, translation="银行在河岸边。")], occs)
        yield store, plan, legacy, finance["id"], shore["id"]
    finally:
        store.close()


@pytest.fixture
def server():
    return mcp.create_server()


def call(server, tool, **kwargs):
    content = asyncio.run(server.call_tool(tool, kwargs))
    assert len(content) == 1 and len(content[0].text.encode()) <= 8192
    return json.loads(content[0].text)


def observation(sense_id, turn=1, result="independent"):
    return dict(sense_id=sense_id, round=turn, result=result, utterance="I went to the bank.", prompt_given="")


def test_tools_and_scopes(library, server):
    store, pid, legacy, finance, shore = library
    tools = asyncio.run(server.list_tools())
    assert len(tools) == 10 and all("store" not in t.inputSchema["properties"] for t in tools)
    plans = call(server, "list_plans", query="Bank")
    assert plans["global_option"]["scope"] == "global"
    assert {r["plan_id"]: r["sense_count"] for r in plans["plans"]} == {pid: 2, legacy: 0}
    assert call(server, "start_lesson", plan_query="Ban")["error"] == "ambiguous_plan"
    assert call(server, "get_progress", plan_query="nonexistent")["error"] == "plan_not_found"
    old = call(server, "start_lesson", plan_query="extended")
    assert old["needs_material_preparation"] and not old["targets"]
    empty = make_plan(store, "Empty", "")
    prepared = call(server, "start_lesson", plan_id=empty)
    assert not prepared["targets"] and not prepared["needs_material_preparation"]
    lesson = call(server, "start_lesson", plan_query="bank", scene="river walk", request_id="same")
    assert lesson["plan"]["plan_id"] == pid and lesson["scene"] == "river walk"
    assert {t["sense_id"] for t in lesson["targets"]} == {finance, shore}
    for target in lesson["targets"]:
        assert target["example_en"] == "The bank is near the river bank."
    lid = lesson["lesson_id"]
    replay = call(server, "start_lesson", plan_id=pid, scene="river walk", request_id="same")
    assert replay["replayed"] and replay["lesson_id"] == lid
    assert call(server, "start_lesson", plan_id=pid, scene="other", request_id="same")["error"] == "request_conflict"
    assert call(server, "start_lesson", scope="global")["plan"]["plan_id"] is None
    book = call(server, "list_vocab", scope="plan", plan_query="bank", filter="to_learn")
    assert {r["sense_id"] for r in book["items"]} == {finance, shore}
    assert call(server, "get_examples", sense_id=finance, plan_id=legacy)["examples"] == []
    assert call(server, "get_examples", sense_id=shore, plan_id=pid)["examples"][0]["char_start"] == 27
    data = dict(lesson_id=lid, observations=[observation(finance)])
    assert call(server, "preview_lesson_result", **data)["ready"]
    assert not store.get_ability_state(finance, "speak")
    receipt = call(server, "commit_lesson_result", **data)
    assert call(server, "get_lesson", lesson_id=lid)["commit_receipt"] == receipt
    assert call(server, "list_vocab", filter="speak")["items"][0]["sense_id"] == finance
    progress = call(server, "get_progress", plan_query="bank")
    assert progress["ability_due_summary"]["verified_by_ability"]["speak"] == 1 and progress["streak"] == 1


def test_add_known_words(library, server):
    from PySide6.QtWidgets import QApplication

    from wordflow.ui.word_list import WordListPage

    store, pid, _, finance, shore = library
    assert call(server, "list_vocab", scope="global_known")["total"] == 0
    assert not store._has_manual_known_senses()
    apple = {"lemma": " Apple ", "pos": "noun", "gloss_zh": "苹果"}
    result = call(server, "add_known_words", items=[apple, {"lemma": "bank"}])
    assert result["error"] == "invalid_request"
    assert not store.get_word_by_lemma("apple") and not store._has_manual_known_senses()

    args = {"items": [apple, {"sense_id": shore}, {"lemma": "bank", "gloss_zh": "河岸"}]}
    result = call(server, "add_known_words", **args)
    assert result["added"] == 2
    apple_id = result["items"][0]["sense_id"]
    assert result["items"][1:] == [
        {"lemma": "bank", "sense_id": shore, "added": True},
        {"lemma": "bank", "sense_id": shore, "added": False},
    ]
    replay = call(server, "add_known_words", **args)
    assert replay["added"] == 0 and replay["items"][0]["sense_id"] == apple_id
    assert call(server, "add_known_words", items=[{"lemma": "apple"}])["items"] == replay["items"][:1]
    store.delete_untouched_orphans()

    known = call(server, "list_vocab", scope="global_known")
    assert known["total"] == 2 and {r["sense_id"] for r in known["items"]} == {apple_id, shore}
    assert all(r["manual_added"] and not r["verified"] for r in known["items"])
    assert call(server, "list_vocab")["total"] == 0
    assert call(server, "list_vocab", scope="global_known", filter="read")["total"] == 0
    assert call(server, "get_progress")["verified_senses_global"] == 0
    assert call(server, "list_vocab", scope="plan", plan_id=pid, filter="to_learn")["total"] == 2
    assert store._one("SELECT count(*) n FROM ability_events")["n"] == 0
    assert store._one("SELECT count(*) n FROM ability_states")["n"] == 0

    app = QApplication.instance() or QApplication([])
    page = WordListPage(SimpleNamespace(store=store), None, "mastered")
    try:
        page.on_show()
        assert page.sense_model.rowCount() == 2
        assert page.sense_model.data(page.sense_model.index(0, 0)) == "apple（自认）"
        assert page.sense_model.data(page.sense_model.index(0, 3)) == "待验证"
        page.ability_filter.setCurrentIndex(page.ability_filter.findData("read"))
        assert page.sense_model.rowCount() == 0
    finally:
        page.close()
        app.processEvents()

    store.update_learning_sense(shore, archived=True)
    assert call(server, "add_known_words", items=[{"sense_id": shore}])["error"] == "invalid_request"
    assert call(server, "list_vocab", scope="global_known")["total"] == 1
    assert not store.get_learning_sense(finance)["archived"]


def test_pools_and_utf8_budget(library, server):
    store, pid, _, finance, shore = library
    with store.tx():
        store.record_attempt(sense_id=finance, ability="read", outcome="pass")
        store.record_attempt(sense_id=shore, ability="listen", outcome="pass", audio_source="original")
        for index in range(75):
            sense = make_sense(store, f"long-{index}", "很长的中文释义" * 25)
            store.record_attempt(sense_id=sense["id"], ability="listen", outcome="pass", audio_source="tts")
            store.record_attempt(sense_id=sense["id"], ability="speak", outcome="pass")
    result = call(server, "start_lesson", plan_id=pid)
    assert "语音提问的背景词取 known_listen_pool" in result["instructions"]
    assert "主动说出的背景词取 known_speak_pool" in result["instructions"]
    assert result["known_listen_pool"][0]["audio_source"] == "original"
    for pool in ("known_listen_pool", "known_speak_pool"):
        assert result[pool] and not any(r["gloss_zh"] == "银行" for r in result[pool])
    assert result["has_more"] and len(result["targets"]) == 2
    first = call(server, "list_vocab", filter="listen_tts", limit=75)
    assert first["has_more"] and 0 < first["next_offset"] < 75
    second = call(server, "list_vocab", filter="listen_tts", offset=first["next_offset"])
    assert set(x["sense_id"] for x in first["items"]).isdisjoint(x["sense_id"] for x in second["items"])


def test_lesson_uses_headword_book_before_ability_verification(library, server):
    store, pid, _, finance, shore = library
    word_id = store.get_learning_sense(finance)["word_id"]
    store.conn.execute("UPDATE learning_states SET status='mastered' WHERE word_id=?", (word_id,))
    make_sense(store, "apple", "苹果")

    known = call(server, "list_vocab", scope="global_known")
    assert known["total"] == store.list_verified_senses(include_manual=True, include_headwords=True)[1] == 1
    assert known["items"][0]["lemma"] == "bank"
    assert known["items"][0]["record_type"] == "headword"
    assert known["items"][0]["sense_id"] is None
    assert call(server, "list_vocab", scope="global_known", filter="listen")["total"] == 0
    assert call(server, "list_vocab", scope="global_verified")["total"] == 0

    lesson = call(server, "start_lesson", scope="global", target_limit=1, request_id="known-first")
    assert lesson["targets"][0]["lemma"] == "bank"
    assert lesson["targets"][0]["familiarity"] == "headword"
    assert lesson["known_book_sample"][0]["lemma"] == "bank"
    assert lesson["pool_counts"]["known_book"] == {"available": 1, "returned": 1}
    assert lesson["known_listen_pool"] == lesson["known_speak_pool"] == []
    assert not lesson["targets"][0]["abilities"]["speak"]["verified"]
    assert call(server, "get_lesson", lesson_id=lesson["lesson_id"])["known_book_sample"] == lesson["known_book_sample"]

    call(server, "add_known_words", items=[{"sense_id": shore}])
    lesson = call(server, "start_lesson", plan_id=pid, target_limit=1)
    assert lesson["targets"][0]["sense_id"] == shore
    assert lesson["targets"][0]["familiarity"] == "sense"
    lesson = call(server, "start_lesson", plan_id=pid, target_sense_ids=[finance])
    assert lesson["targets"][0]["sense_id"] == finance
    assert lesson["targets"][0]["familiarity"] == "unmarked"
    assert store._one("SELECT count(*) n FROM ability_events")["n"] == 0


def test_strict_contract(library, server):
    store, pid, legacy, finance, shore = library
    with pytest.raises(coach.LessonError):
        coach.get_remote_lesson(store, "lesson-999999")
    for tool in ("preview_lesson_result", "commit_lesson_result"):
        assert call(server, tool, lesson_id="manual", observations=[])["error"] == "invalid_lesson"
    empty = call(server, "start_lesson", plan_id=legacy)["lesson_id"]
    assert call(server, "commit_lesson_result", lesson_id=empty, observations=[observation(finance)])["needs_review"]
    assert call(server, "commit_lesson_result", lesson_id=empty, observations=[])["status"] == "completed"

    lid = call(server, "start_lesson", plan_id=pid, target_sense_ids=[finance])["lesson_id"]
    base = observation(finance, 2)
    for invalid in (dict(base, round=0), dict(base, round=True), dict(base, round=1), dict(base, sense_id=shore),
                    dict(base, prompt_given=None), dict(base, prompt_given=" "), dict(base, utterance=""),
                    dict(base, utterance="只有中文"), {k: v for k, v in base.items() if k != "prompt_given"}):
        result = call(server, "commit_lesson_result", lesson_id=lid, observations=[observation(finance), invalid])
        assert result["needs_review"] and not result["applied"]
        assert store._one("SELECT count(*) n FROM ability_events")["n"] == 0
    actual = [observation(finance, n, kind) for n, kind in
              enumerate(("independent", "prompted", "imitated", "fail", "unobserved"), 1)]
    actual.append(dict(base, round=6, prompt_given="bank"))
    args = dict(lesson_id=lid, observations=actual, notes="课堂")
    receipt = call(server, "commit_lesson_result", **args)
    assert [r["outcome"] for r in receipt["applied"]] == ["pass", "assisted", "assisted", "fail", "unobserved", "assisted"]
    assert store._one("SELECT count(*) n FROM ability_events WHERE ability!='speak'")["n"] == 0
    assert call(server, "commit_lesson_result", **dict(args, observations=list(reversed(actual))))["idempotent_replay"]
    assert call(server, "commit_lesson_result", **dict(args, notes="new"))["conflicts"]
    assert call(server, "commit_lesson_result", **dict(args, observations=[dict(base, round=7)]))["conflicts"]
    event = receipt["applied"][-1]["event_id"]
    assert store.undo_ability_event(event)
    replay = call(server, "commit_lesson_result", **args)
    assert replay["idempotent_replay"] and replay["applied"] == receipt["applied"]
    assert store._one("SELECT count(*) n FROM ability_events WHERE undone=0")["n"] == 5


def test_invalid_snapshot(library, server):
    store, pid, *_ = library
    lid = call(server, "start_lesson", plan_id=pid)["lesson_id"]
    store.conn.execute("UPDATE study_sessions SET lesson_payload_json='{}'")
    assert call(server, "commit_lesson_result", lesson_id=lid, observations=[])["error"] == "invalid_snapshot"


def test_target_sentence_from_group_uses_occurrence_position(library, server):
    store, pid, _, finance, shore = library
    group = "The bank closed. We walked to the river bank."
    store.conn.execute("UPDATE material_segments SET text=?, translation='整组译文' WHERE document_id=?", (group, pid))
    offset = group.rindex("bank")
    store.conn.execute("UPDATE usage_occurrences SET char_start=?,char_end=? WHERE sense_id=?",
                       (offset, offset + 4, shore))
    lesson = call(server, "start_lesson", plan_id=pid)
    examples = {row["sense_id"]: row["example_en"] for row in lesson["targets"]}
    assert examples == {finance: "The bank closed.", shore: "We walked to the river bank."}
    assert all(not row["translation_zh"] for row in lesson["targets"])


def test_existing_only(isolated):
    with pytest.raises(FileNotFoundError, match="初始化"):
        Store.open_existing(isolated)
    assert not isolated.exists()
    with sqlite3.connect(isolated) as conn:
        conn.execute("PRAGMA user_version=6")
    conn.close()
    before = isolated.read_bytes()
    with pytest.raises(ValueError, match="桌面端"):
        Store.open_existing(isolated)
    assert isolated.read_bytes() == before


def test_http_auth_and_readonly(library):
    server = mcp.create_server(read_only=True)
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "start_lesson", "arguments": {"scope": "global"}}}
    headers = {"Accept": "application/json, text/event-stream"}
    with TestClient(mcp.BearerAuth(server.streamable_http_app(), "secret"), base_url="http://127.0.0.1:8765") as client:
        for auth in ({}, {"Authorization": "Bearer wrong"}):
            assert client.post("/mcp", json=request, headers={**headers, **auth}).status_code == 401
        response = client.post("/mcp", json=request, headers={**headers, "Authorization": "Bearer secret"})
        assert response.status_code == 200 and "read_only" in response.text
    assert call(server, "commit_lesson_result", lesson_id="lesson-1", observations=[])["error"] == "read_only"


def test_two_connections_and_retry(library, server):
    store, pid, _, finance, _ = library
    with ThreadPoolExecutor(max_workers=2) as pool:
        with store.tx():
            # WAL reader still sees the last committed state during a desktop write transaction.
            pending = pool.submit(call, server, "get_progress")
            assert pending.result(timeout=5)["verified_senses_global"] == 0
            future = pool.submit(call, server, "start_lesson", plan_id=pid, request_id="same")
        second = pool.submit(call, server, "start_lesson", plan_id=pid, request_id="same")
        first, other = future.result(), second.result()
        assert first["lesson_id"] == other["lesson_id"] and first["replayed"] != other["replayed"]
        args = dict(lesson_id=first["lesson_id"], observations=[observation(finance)])
        receipts = [pool.submit(call, server, "commit_lesson_result", **args) for _ in range(2)]
        assert sorted(r.result()["idempotent_replay"] for r in receipts) == [False, True]
    assert store._one("SELECT count(*) n FROM ability_events")["n"] == 1


def test_db_busy_retry_without_partial_writes(library, server, monkeypatch):
    store, pid, *_ = library
    open_existing = Store.open_existing

    def open_with_short_timeout(path):
        connection = open_existing(path)
        connection.conn.execute("PRAGMA busy_timeout=5")
        return connection

    monkeypatch.setattr(Store, "open_existing", staticmethod(open_with_short_timeout))
    args = dict(plan_id=pid, request_id="busy-retry")
    with store.tx():
        busy = call(server, "start_lesson", **args)
        assert busy["error"] == "db_busy" and busy["retryable"]
        assert store._one("SELECT count(*) n FROM study_sessions")["n"] == 0
    assert call(server, "start_lesson", **args)["status"] == "active"


@pytest.mark.parametrize("read_only", [False, True])
def test_stdio_entry_point(library, isolated, read_only):
    import os
    import sys
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def round_trip():
        args = ["-m", "wordflow.mcp_server"] + (["--read-only"] if read_only else [])
        params = StdioServerParameters(command=sys.executable, args=args,
                                      env={**os.environ, "WORDFLOW_DB": str(isolated)})
        async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert len(tools.tools) == 10
            add = next(tool for tool in tools.tools if tool.name == "add_known_words")
            assert not add.annotations.readOnlyHint
            result = await session.call_tool("list_plans", {})
            assert not result.isError and json.loads(result.content[0].text)["total"] == 2
            result = await session.call_tool("add_known_words", {"items": [{"lemma": "desk", "gloss_zh": "书桌"}]})
            assert not result.isError
            receipt = json.loads(result.content[0].text)
            if read_only:
                assert receipt["error"] == "read_only"
                rejected = await session.call_tool("start_lesson", {"scope": "global"})
                assert json.loads(rejected.content[0].text)["error"] == "read_only"
            else:
                book = await session.call_tool("list_vocab", {"scope": "global_known", "query": "desk"})
                assert json.loads(book.content[0].text)["items"][0]["sense_id"] == receipt["items"][0]["sense_id"]

    asyncio.run(round_trip())


def test_http_refuses_public_unauthenticated_bind(isolated, monkeypatch):
    import sys
    monkeypatch.delenv("WORDFLOW_MCP_TOKEN", raising=False)
    monkeypatch.setattr(sys, "argv", ["wordflow.mcp_server", "--transport", "streamable-http", "--host", "0.0.0.0"])
    with pytest.raises(SystemExit) as rejected:
        mcp.main()
    assert rejected.value.code == 2
