from __future__ import annotations

import json
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from wordflow.ai import (
    AI_CONNECT_ERROR_MESSAGE,
    AIClient,
    AIError,
    has_configured_api_key,
    save_provider_connection,
)
from wordflow.builtin_plans import BUILTIN_BASIC850_TITLE, ensure_default_basic850_plan
from wordflow.context import AppContext
from wordflow.dictionary import DictEntry, DictSense
from wordflow.plan_optimizer import optimize_plan_words, parse_optimization_response
from wordflow.ui.main_window import MainWindow


def _qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _wait_worker(page, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        QApplication.processEvents()
        worker = getattr(page, "_ai_worker", None)
        if worker is None or not worker.isRunning():
            QApplication.processEvents()
            return
        time.sleep(0.02)
    QApplication.processEvents()


def _seed_plan(ctx: AppContext) -> tuple[int, dict[str, int], dict[str, str]]:
    doc_id = ctx.store.upsert_document(
        {
            "kind": "article",
            "title": "Polysemy Test Plan",
            "path": None,
            "path_key": None,
            "tags": "",
            "content": "The bank by the river opens in spring with a brandnew customword.",
            "file_size": None,
            "mtime_ns": None,
            "fingerprint": "polysemy-test-fp",
            "status": "active",
            "error_message": None,
            "word_count": 4,
            "unique_count": 4,
            "imported_at": "2026-01-01T00:00:00+08:00",
            "updated_at": "2026-01-01T00:00:00+08:00",
        }
    )
    ctx.store.set_study_plan(doc_id, True)

    bank_id = ctx.store.ensure_word(
        "bank",
        "bank",
        DictEntry(word="bank", phonetic="", senses=[DictSense(pos="n", gloss_zh="银行", gloss_en="")]),
    )
    spring_id = ctx.store.ensure_word(
        "spring",
        "spring",
        DictEntry(word="spring", phonetic="sprɪŋ", senses=[DictSense(pos="n", gloss_zh="春天", gloss_en="the season")]),
    )
    custom_id = ctx.store.ensure_word("customword", "customword", None)
    ctx.store.update_phonetic(custom_id, "mænjʊəl", "manual")
    ctx.store.replace_senses(custom_id, [{"pos": "n", "gloss_zh": "我的手工释义", "gloss_en": "my manual", "is_primary": 1}])
    brandnew_id = ctx.store.ensure_word("brandnew", "brandnew", None)

    for wid, surface in ((bank_id, "bank"), (spring_id, "spring"), (custom_id, "customword"), (brandnew_id, "brandnew")):
        ctx.store.add_occurrence(wid, doc_id, surface, 1)

    bank_ls = ctx.store.create_learning_sense(bank_id, pos="n", gloss_zh="银行", source="dictionary")
    brandnew_ls = ctx.store.create_learning_sense(brandnew_id, pos="", gloss_zh="", source="dictionary")

    return (
        doc_id,
        {"bank": bank_id, "spring": spring_id, "customword": custom_id, "brandnew": brandnew_id},
        {"bank": bank_ls["id"], "brandnew": brandnew_ls["id"]},
    )


def test_parse_optimization_response_variants():
    fenced = """```json
    [
      {"lemma": "Bank", "phonetic": "/bæŋk/", "senses": [
        {"pos": "n.", "gloss_zh": "银行", "gloss_en": "financial institution"},
        {"pos": "noun", "gloss_zh": "河岸", "gloss_en": "land beside a river"}
      ]},
      {"lemma": "badipa", "phonetic": "不是音标", "senses": [{"pos": "n", "gloss_zh": "测试"}]}
    ]
    ```"""
    parsed = parse_optimization_response(fenced)
    assert len(parsed) == 2
    assert parsed[0]["lemma"] == "bank"
    assert parsed[0]["phonetic"] == "bæŋk"
    assert [s["pos"] for s in parsed[0]["senses"]] == ["n", "n"]
    assert parsed[1]["phonetic"] == ""

    wrapped = json.dumps({"words": [{"lemma": "book", "phonetic": "[bʊk]", "senses": [{"pos": "v", "gloss_zh": "预订"}]}]})
    parsed_wrapped = parse_optimization_response(wrapped)
    assert len(parsed_wrapped) == 1
    assert parsed_wrapped[0]["phonetic"] == "bʊk"


def test_ai_optimize_button_disabled_without_api_key_and_enabled_with_key(tmp_path):
    _qapp()
    ctx = AppContext(tmp_path / "wordflow.db")
    try:
        doc_id, _ids, _ls = _seed_plan(ctx)
        window = MainWindow(ctx)
        try:
            window.open_plan_words(doc_id)
            page = window.pages["plan_words"]
            QApplication.processEvents()

            # 默认未配置 API Key -> 置灰不可点击
            assert not has_configured_api_key(ctx.settings)
            assert not page.ai_optimize_button.isEnabled()

            # 切换到 custom 但未填 API Key -> 依然置灰
            save_provider_connection(ctx.settings, "custom", "https://example.com/v1", "gpt-4o-mini", "")
            page.on_show()
            assert not has_configured_api_key(ctx.settings)
            assert not page.ai_optimize_button.isEnabled()

            # 填好 API Key -> 按钮可用
            save_provider_connection(ctx.settings, "deepseek", "", "deepseek-chat", "sk-valid-test")
            page.on_show()
            assert has_configured_api_key(ctx.settings)
            assert page.ai_optimize_button.isEnabled()

            # 清空 API Key -> 重新置灰
            save_provider_connection(ctx.settings, "deepseek", "", "deepseek-chat", "")
            page.on_show()
            assert not page.ai_optimize_button.isEnabled()
        finally:
            window.close()
    finally:
        ctx.close()


def test_ai_optimize_connection_failure_shows_exact_message(tmp_path, monkeypatch):
    _qapp()
    ctx = AppContext(tmp_path / "wordflow.db")
    try:
        doc_id, _ids, _ls = _seed_plan(ctx)
        save_provider_connection(ctx.settings, "deepseek", "", "deepseek-chat", "sk-bad-key")

        def fail_complete(self, system, user, *, timeout=None):
            raise AIError("无法连接模型服务：timed out")

        monkeypatch.setattr(AIClient, "complete", fail_complete)
        warnings: list[tuple[str, str]] = []
        monkeypatch.setattr("wordflow.ui.plans.tell", lambda _p, msg, kind="info": warnings.append((msg, kind)))

        window = MainWindow(ctx)
        try:
            window.open_plan_words(doc_id)
            page = window.pages["plan_words"]
            QApplication.processEvents()
            assert page.ai_optimize_button.isEnabled()

            page.ai_optimize_button.click()
            _wait_worker(page)

            assert warnings
            assert warnings[-1] == (AI_CONNECT_ERROR_MESSAGE, "warn")
            assert page.ai_status.text() == "大模型连接失败，请检查您的网关和密钥"
            assert page.ai_optimize_button.isEnabled()
        finally:
            window.close()
    finally:
        ctx.close()


def test_ai_optimize_enriches_phonetics_and_polysemy_respecting_manual_and_v7(tmp_path, monkeypatch):
    _qapp()
    ctx = AppContext(tmp_path / "wordflow.db")
    try:
        doc_id, word_ids, ls_ids = _seed_plan(ctx)
        save_provider_connection(ctx.settings, "deepseek", "", "deepseek-chat", "sk-ok-key")

        def fake_complete(self, system, user, *, timeout=None):
            if "连接测试" in system:
                return "OK"
            return json.dumps(
                [
                    {
                        "lemma": "bank",
                        "phonetic": "/bæŋk/",
                        "senses": [
                            {"pos": "n", "gloss_zh": "银行", "gloss_en": "an institution for money"},
                            {"pos": "n", "gloss_zh": "河岸；堤岸", "gloss_en": "the land alongside a river"},
                            {"pos": "v", "gloss_zh": "把钱存入银行；依赖", "gloss_en": "deposit money or rely on"},
                        ],
                    },
                    {
                        "lemma": "spring",
                        "phonetic": "sprɪŋ",
                        "senses": [
                            {"pos": "n", "gloss_zh": "春天", "gloss_en": "the season after winter"},
                            {"pos": "n", "gloss_zh": "泉水", "gloss_en": "a natural flow of water"},
                            {"pos": "n", "gloss_zh": "弹簧", "gloss_en": "an elastic metal coil"},
                        ],
                    },
                    {
                        "lemma": "customword",
                        "phonetic": "oʊvərraɪd",
                        "senses": [{"pos": "n", "gloss_zh": "试图覆盖手工词义"}],
                    },
                    {
                        "lemma": "brandnew",
                        "phonetic": "ˌbrændˈnjuː",
                        "senses": [{"pos": "adj", "gloss_zh": "全新的", "gloss_en": "completely new"}],
                    },
                ],
                ensure_ascii=False,
            )

        monkeypatch.setattr(AIClient, "complete", fake_complete)
        notices: list[tuple[str, str]] = []
        monkeypatch.setattr("wordflow.ui.plans.tell", lambda _p, msg, kind="info": notices.append((msg, kind)))

        window = MainWindow(ctx)
        try:
            window.open_plan_words(doc_id)
            page = window.pages["plan_words"]
            QApplication.processEvents()

            page.ai_optimize_button.click()
            _wait_worker(page)

            # 1) bank 补全音标并展示多个常见义项
            bank_word = ctx.store.get_word(word_ids["bank"])
            assert bank_word["phonetic"] == "bæŋk"
            assert bank_word["phonetic_source"] == "ai"
            bank_senses = ctx.store.senses_of(word_ids["bank"])
            bank_glosses = [s["gloss_zh"] for s in bank_senses]
            assert "银行" in bank_glosses
            assert "河岸；堤岸" in bank_glosses
            assert "把钱存入银行；依赖" in bank_glosses

            # 计划词典表格里直接显示多义词的多个义项
            bank_row_idx = next(i for i, r in enumerate(page.model.rows) if r["lemma"] == "bank")
            displayed_gloss = page.model.data(page.model.index(bank_row_idx, 2), Qt.DisplayRole)
            assert "银行" in displayed_gloss
            assert "河岸；堤岸" in displayed_gloss

            # 2) spring 保留原有词典音标，新增多义项
            spring_word = ctx.store.get_word(word_ids["spring"])
            assert spring_word["phonetic"] == "sprɪŋ"
            assert spring_word["phonetic_source"] == "dictionary"
            spring_glosses = [s["gloss_zh"] for s in ctx.store.senses_of(word_ids["spring"])]
            assert {"春天", "泉水", "弹簧"}.issubset(set(spring_glosses))

            # 3) 手工音标与手工释义完全受保护
            custom_word = ctx.store.get_word(word_ids["customword"])
            assert custom_word["phonetic"] == "mænjʊəl"
            assert custom_word["phonetic_source"] == "manual"
            custom_senses = ctx.store.senses_of(word_ids["customword"])
            assert [s["gloss_zh"] for s in custom_senses] == ["我的手工释义"]

            # 4) brandnew 补全音标与首条释义，同时原地补全空白 learning_senses 且不换 UUID
            brandnew_word = ctx.store.get_word(word_ids["brandnew"])
            assert brandnew_word["phonetic"] == "ˌbrændˈnjuː"
            assert [s["gloss_zh"] for s in ctx.store.senses_of(word_ids["brandnew"])] == ["全新的"]

            # 5) v7 红线：learning_senses UUID 保持不变，ability_events 严格为 0
            assert ctx.store.get_learning_sense(ls_ids["bank"])["id"] == ls_ids["bank"]
            brandnew_ls_after = ctx.store.get_learning_sense(ls_ids["brandnew"])
            assert brandnew_ls_after["id"] == ls_ids["brandnew"]
            assert brandnew_ls_after["gloss_zh"] == "全新的"
            ability_events_count = ctx.store.conn.execute("SELECT COUNT(*) FROM ability_events").fetchone()[0]
            assert ability_events_count == 0
            assert notices and notices[-1][1] == "info"
        finally:
            window.close()
    finally:
        ctx.close()


def test_optimize_plan_words_cancellation_keeps_completed_batches(tmp_path):
    ctx = AppContext(tmp_path / "wordflow.db")
    try:
        doc_id, word_ids, _ls = _seed_plan(ctx)
        calls = {"count": 0}
        stop = {"flag": False}

        class FakeClient(AIClient):
            def complete(self, system: str, user: str, *, timeout: int | None = None) -> str:
                if "连接测试" in system:
                    return "OK"
                calls["count"] += 1
                stop["flag"] = True
                return json.dumps(
                    [{"lemma": "bank", "phonetic": "bæŋk", "senses": [{"pos": "n", "gloss_zh": "河岸"}]}],
                    ensure_ascii=False,
                )

        client = FakeClient(base_url="https://api.deepseek.com", api_key="sk-test", model="deepseek-chat")
        result = optimize_plan_words(
            ctx.store,
            doc_id,
            client,
            batch_size=1,
            cancelled=lambda: stop["flag"],
        )
        assert result["cancelled"] is True
        assert calls["count"] == 1
        assert result["processed_words"] == 1
        assert ctx.store.get_word(word_ids["bank"])["phonetic"] == "bæŋk"
    finally:
        ctx.close()


def test_builtin_basic850_renamed_and_disables_ai_optimize(tmp_path):
    _qapp()
    ctx = AppContext(tmp_path / "wordflow.db")
    try:
        builtin_id = ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings)
        assert builtin_id is not None
        assert BUILTIN_BASIC850_TITLE == "常用英语850词"
        assert ctx.store.get_document(builtin_id)["title"] == "常用英语850词"

        # 模拟旧库标题「蒸馏英语 850 词」，启动检查会自动迁移为「常用英语850词」
        ctx.store.update_document_meta(builtin_id, "蒸馏英语 850 词", "默认计划")
        ensure_default_basic850_plan(ctx.store, ctx.dictionary, ctx.settings)
        assert ctx.store.get_document(builtin_id)["title"] == "常用英语850词"

        custom_doc_id, _ids, _ls = _seed_plan(ctx)
        save_provider_connection(ctx.settings, "deepseek", "", "deepseek-chat", "sk-valid-test")

        window = MainWindow(ctx)
        try:
            window.open_plan_words(builtin_id)
            page = window.pages["plan_words"]
            QApplication.processEvents()

            # 下拉框足够宽且选中内置默认计划时 AI 一键优化置灰
            assert page.plan.minimumWidth() >= 210
            assert page.plan.currentText() == "常用英语850词"
            assert not page.ai_optimize_button.isEnabled()

            # 切到普通用户计划后恢复可用
            window.open_plan_words(custom_doc_id)
            QApplication.processEvents()
            assert page.ai_optimize_button.isEnabled()
        finally:
            window.close()
    finally:
        ctx.close()
