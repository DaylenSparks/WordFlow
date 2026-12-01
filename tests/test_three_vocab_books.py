from __future__ import annotations

import asyncio
import json

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from wordflow import mcp_server as mcp
from wordflow.context import AppContext
from wordflow.extract import ExtractOptions
from wordflow.importer import Importer
from wordflow.ui.main_window import MainWindow
from tests.support import write_dictionary


def _qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _call_mcp(server, tool: str, **kwargs) -> dict:
    content = asyncio.run(server.call_tool(tool, kwargs))
    assert len(content) == 1 and len(content[0].text.encode("utf-8")) <= 8192
    return json.loads(content[0].text)


@pytest.mark.parametrize(("material_kind", "entry_kind"), [
    ("video", "video_talk"), ("audio", "audio_dialogue"), ("image", "screenshot_vocab"),
])
def test_import_plan_populates_new_words_minus_global_known(tmp_path, material_kind, entry_kind):
    dict_path = tmp_path / "dict.db"
    write_dictionary(dict_path)
    ctx = AppContext(db_path=tmp_path / "wordflow.db", dict_path=dict_path)
    try:
        # 预先把 apple（自认熟词）、bank（已验证 read 熟词）、book（词头 mastered）放入总熟词本
        apple_id = ctx.store.ensure_word("apple", "apple", ctx.dictionary.lookup("apple"))
        apple_sense = ctx.store.create_learning_sense(apple_id, pos="n", gloss_zh="苹果", source="dictionary")
        ctx.store.mark_senses_known([apple_sense["id"]])

        bank_id = ctx.store.ensure_word("bank", "bank", ctx.dictionary.lookup("bank"))
        bank_sense = ctx.store.create_learning_sense(bank_id, pos="n", gloss_zh="银行", source="dictionary")
        ctx.store.record_attempt(sense_id=bank_sense["id"], ability="read", outcome="pass")

        book_id = ctx.store.ensure_word("book", "book", ctx.dictionary.lookup("book"))
        ctx.store.move_words_to_mastered([book_id])
        music_id = ctx.store.ensure_word("music", "music", ctx.dictionary.lookup("music"))
        ctx.store.move_words_to_studying([music_id])

        # 导入学习计划（包含已知熟词 apple/bank/book 以及生词 abandon/bridge）
        importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
        res = importer.import_material(
            "Daily Dialogue", "An apple near the bank with a book will abandon the bridge. Music plays.",
            "test-three-books", None, material_kind, "packs/test-three-books", entry_kind=entry_kind,
        )
        assert res.status == "imported" and ctx.store.is_study_plan(res.document_id)

        # 导入计划后，生词本应已立即写入当前计划单词并自动扣除总熟词本中的 apple/bank/book
        assert ctx.store._has_new_word_book()
        rows, total = ctx.store.list_new_words(document_id=res.document_id)
        lemmas = {r["lemma"] for r in rows}
        extracted = {r["lemma"] for r in ctx.store.document_words(res.document_id)}
        excluded = {"apple", "bank", "book", "music"}
        assert excluded <= extracted
        assert total == len(lemmas) and lemmas == extracted - excluded
        inserted_ids = {r[0] for r in ctx.store.conn.execute(
            "SELECT word_id FROM new_word_book WHERE source_document_id = ?", (res.document_id,),
        )}
        assert inserted_ids == {r["id"] for r in rows}
        assert {"abandon", "bridge"}.issubset(lemmas)
    finally:
        ctx.close()


def test_mcp_three_book_workflow_new_to_studying_to_known(tmp_path, monkeypatch):
    pytest.importorskip("mcp.server.fastmcp")
    db_path = tmp_path / "wordflow.db"
    dict_path = tmp_path / "dict.db"
    write_dictionary(dict_path)
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    monkeypatch.setenv("WORDFLOW_DB", str(db_path))

    ctx = AppContext(db_path=db_path, dict_path=dict_path)
    try:
        # 预置熟词 apple
        apple_id = ctx.store.ensure_word("apple", "apple", ctx.dictionary.lookup("apple"))
        apple_ls = ctx.store.create_learning_sense(apple_id, pos="n", gloss_zh="苹果", source="dictionary")
        ctx.store.mark_senses_known([apple_ls["id"]])

        # 导入学习计划（包含已知熟词 apple、单义生词 music、以及多义待确认生词 abandon）
        importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
        res = importer.import_article("Coffee Chat", "An apple and music can abandon fear.")
        ctx.store.set_study_plan(res.document_id, True)
        pid = res.document_id
        assert pid is not None
    finally:
        ctx.close()

    server = mcp.create_server()

    # 1) ChatGPT 读取生词本：应自动排除总熟词本里的 apple，同时包含单义词 music 与多义词 abandon
    new_words = _call_mcp(server, "list_vocab", scope="new_words", plan_id=pid)
    new_lemmas = {item["lemma"] for item in new_words["items"]}
    assert "apple" not in new_lemmas
    assert {"music", "abandon"}.issubset(new_lemmas)
    music_sid = next(item["sense_id"] for item in new_words["items"] if item["lemma"] == "music")
    assert music_sid

    # 2) 第一次对话后，ChatGPT 调用 add_studying_words 把 music 放入「在学本」，不能进熟词本
    rec1 = _call_mcp(
        server,
        "add_studying_words",
        items=[{"sense_id": music_sid}],
        notes="咖啡店日常对话第1次",
    )
    assert rec1["added"] == 1 and rec1["updated"] == 0
    assert rec1["items"][0]["practice_count"] == 1

    # 确认 music 离开生词本、进入在学本、未进入总熟词本
    new_after = _call_mcp(server, "list_vocab", scope="new_words", plan_id=pid)
    assert all(item["sense_id"] != music_sid for item in new_after["items"])

    studying = _call_mcp(server, "list_vocab", scope="studying")
    assert studying["total"] == 1
    assert studying["items"][0]["sense_id"] == music_sid
    assert studying["items"][0]["practice_count"] == 1

    known = _call_mcp(server, "list_vocab", scope="global_known")
    assert all(item["sense_id"] != music_sid for item in known["items"])

    # 3) 第二次对话巩固：practice_count 累加为 2
    rec2 = _call_mcp(server, "add_studying_words", items=[{"sense_id": music_sid}], notes="第2次巩固")
    assert rec2["added"] == 0 and rec2["updated"] == 1
    assert rec2["items"][0]["practice_count"] == 2

    # 4) 正式课次中 prompted 观察也会自动归入在学本
    lesson = _call_mcp(server, "start_lesson", plan_id=pid, target_sense_ids=[music_sid], request_id="r-prompt")
    receipt = _call_mcp(
        server,
        "commit_lesson_result",
        lesson_id=lesson["lesson_id"],
        observations=[
            {
                "round": 1,
                "sense_id": music_sid,
                "result": "prompted",
                "utterance": "I enjoy soft music in the morning.",
                "prompt_given": "首字母 mu...",
            }
        ],
    )
    assert receipt["applied"][0]["outcome"] == "assisted"
    studying_after_prompt = _call_mcp(server, "list_vocab", scope="studying")
    assert studying_after_prompt["items"][0]["practice_count"] == 3

    # 5) 最终多次熟练后晋升总熟词本：自动移出在学本和生词本
    promoted = _call_mcp(server, "add_known_words", items=[{"sense_id": music_sid}])
    assert promoted["added"] == 1
    assert _call_mcp(server, "list_vocab", scope="studying")["total"] == 0
    known_after = _call_mcp(server, "list_vocab", scope="global_known")
    assert any(item["sense_id"] == music_sid for item in known_after["items"])


def test_desktop_ui_three_vocab_books_transitions(tmp_path):
    _qapp()
    dict_path = tmp_path / "dict.db"
    write_dictionary(dict_path)
    ctx = AppContext(db_path=tmp_path / "wordflow.db", dict_path=dict_path)
    try:
        importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
        res = importer.import_article("UI Plan", "An apple can abandon fear.")
        ctx.store.set_study_plan(res.document_id, True)

        window = MainWindow(ctx)
        window.show()
        try:
            # 总熟词本固定全局，不接入 plan_filters；生词本与在学本接入 plan_filters
            assert "learning" in window.plan_filters
            assert "studying" in window.plan_filters
            assert "mastered" not in window.plan_filters

            window.set_active_plan(res.document_id)
            window.go("learning")
            QApplication.processEvents()
            new_page = window.pages["learning"]
            lemmas_new = [r["lemma"] for r in new_page.model.rows]
            assert "apple" in lemmas_new and "abandon" in lemmas_new
            assert new_page.to_studying_btn.isVisible()
            assert not new_page.to_learn_btn.isVisible()

            # 选中 apple -> 移入在学本
            apple_row = next(i for i, r in enumerate(new_page.model.rows) if r["lemma"] == "apple")
            new_page.view.selectRow(apple_row)
            new_page.to_studying_btn.click()
            QApplication.processEvents()
            assert all(r["lemma"] != "apple" for r in new_page.model.rows)

            # 打开「在学本」确认 apple 在其中并显示在学×1
            window.go("studying")
            QApplication.processEvents()
            studying_page = window.pages["studying"]
            assert [r["lemma"] for r in studying_page.model.rows] == ["apple"]
            badge = studying_page.model.data(studying_page.model.index(0, 3), Qt.DisplayRole)
            assert "在学×1" in badge

            # 选中 apple -> 移入熟词本
            studying_page.view.selectRow(0)
            studying_page.to_known_btn.click()
            QApplication.processEvents()
            assert studying_page.model.rowCount() == 0

            # 打开「熟词本」确认 apple 已立即出现（自认熟词，0 条虚假能力事件）
            window.go("mastered")
            QApplication.processEvents()
            mastered_page = window.pages["mastered"]
            assert any(r["lemma"] == "apple" for r in mastered_page.sense_model.rows)
            assert ctx.store.conn.execute("SELECT COUNT(*) FROM ability_events").fetchone()[0] == 0
        finally:
            window.close()
    finally:
        ctx.close()
