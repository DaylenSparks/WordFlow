import json
import tempfile
import threading
import time
import wave
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTableView

from tests.support import write_dictionary
from wordflow import jobs, materials, talk_clips
from wordflow.context import AppContext
from wordflow.importer import Importer
from wordflow.ui.main_window import MainWindow
from wordflow.ui.workers import CallWorker


ENGLISH = ["We can eat an apple.", "We can read a book."]
CHINESE = ["我们可以吃一个苹果。", "我们可以读一本书。"]


@pytest.fixture
def desktop_files(monkeypatch):
    # 模拟默认短数据目录，留足 Windows 句子资源路径的长度。
    workspace = tempfile.TemporaryDirectory(prefix="wf")
    tmp_path = Path(workspace.name)
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    app = QApplication.instance() or QApplication([])
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    source = tmp_path / "A short lesson.wav"
    with wave.open(str(source), "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\0\0" * 8000 * 10)
    yield app, tmp_path / "wordflow.db", dictionary, source
    workspace.cleanup()


@contextmanager
def open_desktop(db, dictionary):
    ctx = AppContext(db_path=db, dict_path=dictionary)
    window = MainWindow(ctx)
    window.show()
    try:
        yield ctx, window
    finally:
        window.close()
        ctx.close()


def test_plan_words_follow_chosen_plan_and_recover_after_removal(desktop_files, monkeypatch):
    _, db, dictionary, _ = desktop_files
    with open_desktop(db, dictionary) as (ctx, window):
        window.go("plans")
        plans = window.pages["plans"]
        assert plans.empty.isVisible() and plans.import_button.isEnabled()
        assert not plans.findChildren(QTableView)
        plans.import_button.click()
        assert window.is_current("import")

        importer = Importer(ctx.store, ctx.dictionary, ctx.settings.extract_options())
        first = importer.import_article("第一份", "Apple apple bank.")
        second = importer.import_article("第二份", "Music music.")
        for result in (first, second):
            ctx.store.set_study_plan(result.document_id)
        bank = ctx.store.get_word_by_lemma("bank")
        state = ctx.store.load_state(bank["id"])
        state.status = "mastered"
        ctx.store.save_state(bank["id"], state)

        window.go("plan_words")
        words = window.pages["plan_words"]
        assert words.plan.currentData() == second.document_id
        assert window.active_plan_id() is None
        words.plan.activated.emit(words.plan.currentIndex())
        assert window.active_plan_id() == second.document_id
        QTest.keyClick(words.plan, Qt.Key_Down)
        assert window.active_plan_id() == first.document_id
        assert words.model.HEADERS == ["单词", "音标", "释义", "词频", "状态"]
        assert [(r["lemma"], r["frequency"], r["status"]) for r in words.model.rows] == [
            ("apple", 2, "untested"), ("bank", 1, "mastered"),
        ]
        edit_word = Mock()
        edit_word.return_value.exec.return_value = False
        monkeypatch.setattr("wordflow.ui.plans.WordDialog", edit_word)
        words.view.doubleClicked.emit(words.model.index(1, 0))
        edit_word.assert_called_once_with(ctx, bank["id"], words)
        window.go("plans")
        assert plans.plan.currentData() == first.document_id
        long_title = "This is a long title " * 20
        assert plans.apply_name(long_title)
        plans.words.click()
        assert window.is_current("plan_words")
        assert words.plan.currentText() == long_title.strip()
        assert words.plan.toolTip() == long_title.strip()

        window.go("plans")
        monkeypatch.setattr("wordflow.ui.plans.tell", lambda *args: None)
        plans.remove.click()
        window.go("plan_words")
        assert window.active_plan_id() is None
        assert words.plan.currentData() == second.document_id
        assert [r["lemma"] for r in words.model.rows] == ["music"]
        ctx.store.set_study_plan(second.document_id, False)
        words.on_show()
        assert not words.model.rows and not words.view.isVisible()
        assert not words.plan.isEnabled()


def test_media_import_deduplicates_and_reopens_plan_reader_and_listen(desktop_files, monkeypatch):
    _, db, dictionary, source = desktop_files
    calls = []

    def transcribe(*args):
        calls.append("asr")
        return [talk_clips.Segment(text, i * 5, i * 5 + 5) for i, text in enumerate(ENGLISH)], []

    class Client:
        def complete(self, system, user, timeout):
            calls.append("translation")
            return "\n".join(f"[{i:03d}] {text}" for i, text in enumerate(CHINESE, 1))

    monkeypatch.setattr(talk_clips, "transcribe_wav", transcribe)
    monkeypatch.setattr(materials, "material_client_from_settings", lambda settings: Client())
    with open_desktop(db, dictionary) as (ctx, window):
        worker = CallWorker(lambda _: None)
        def import_source(path):
            return jobs.import_files(db, dictionary, [path], ctx.settings.extract_options(), worker, data_dir=ctx.data_dir)

        first = import_source(source).files[0]
        assert first.status == "imported", first.message
        doc_id = first.document_id
        selected = source.rename(source.with_stem("same bytes"))
        again = import_source(selected).files[0]
        assert again.duplicate and again.document_id == doc_id
        assert calls == ["asr", "translation"]
        assert [row["id"] for row in ctx.store.list_study_plans()] == [doc_id]
        assert ctx.store.get_document(doc_id)["content"] == " ".join(ENGLISH)
        assert {"apple", "book"}.issubset({item["lemma"] for item in ctx.store.document_words(doc_id)})
        record = ctx.store.get_material(doc_id)
        assert Path(record["source_path"]) == selected
        folder = ctx.data_dir / record["pack_path"]

    selected.rename(selected.with_stem("moved after closing"))
    with open_desktop(db, dictionary) as (_, window):
        window.go("plans")
        plan = window.pages["plans"]
        assert plan.plan.currentData() == doc_id
        assert plan.read.isEnabled() and plan.read.text() == "阅读原文"
        plan.read.click()
        reader = window.pages["reader"]
        assert window.stack_widget.currentWidget() is window.hosts["reader"]
        text = reader.browser.toPlainText()
        assert all(sentence in text for sentence in [*ENGLISH, *CHINESE])
        clips = reader.playback.model.rows
        assert [row["text"] for row in clips] == ENGLISH
        assert all(Path(row["path"]).is_file() and Path(row["path"]).parent == folder / "sentences_by_sentence"
                   for row in clips)
        reader.bilingual.click()
        assert reader.browser.toPlainText() == " ".join(ENGLISH)
        reader.back.click()
        assert window.is_current("plans")
        assert plan.plan.currentData() == doc_id


def test_close_while_importing_waits_for_worker_and_restores_pending_source(desktop_files, monkeypatch):
    app, db, dictionary, source = desktop_files
    entered = threading.Event()
    release = threading.Event()

    def delayed_transcription(wav, model, model_dir, progress, cancelled):
        entered.set()
        assert release.wait(10)
        assert cancelled()
        raise talk_clips.TalkError("已取消。")

    monkeypatch.setattr(talk_clips, "transcribe_wav", delayed_transcription)
    with open_desktop(db, dictionary) as (ctx, window):
        window.go("import")
        page = window.pages["import"]
        page.files = [source]
        page.start_button.click()
        try:
            assert entered.wait(10)
            assert not window.close()
            assert window.isVisible() and page.worker.cancelled()
        finally:
            release.set()
            assert page.worker.wait(10000)
        deadline = time.monotonic() + 5
        while window.isVisible() and time.monotonic() < deadline:
            app.processEvents()
            QTest.qWait(10)
        assert not window.isVisible()
        assert json.loads(ctx.settings.get("unfinished_material_import")) == [str(source)]
        assert not ctx.store.list_study_plans()
    with open_desktop(db, dictionary) as (_, window):
        window.go("import")
        assert window.pages["import"].files == [source]
        assert window.pages["import"].start_button.isEnabled()


@pytest.mark.parametrize("background", [False, True])
def test_import_from_materials_opens_reader_or_offers_ready_link(desktop_files, monkeypatch, background):
    app, db, dictionary, source = desktop_files
    monkeypatch.setattr(talk_clips, "transcribe_wav", lambda *args: (
        [talk_clips.Segment(text, i * 5, i * 5 + 5) for i, text in enumerate(ENGLISH)], [],
    ))
    with open_desktop(db, dictionary) as (_, window):
        window.nav_buttons["plans"].click()
        window.section_buttons["import"].click()
        page = window.pages["import"]
        page.files = [source]
        page.start_button.click()
        if background:
            window.nav_buttons["plans"].click()
            assert window.import_notice.isVisible()
            assert window.import_notice.text() == "查看导入进度…"
        assert page.worker.wait(10000)
        app.processEvents()
        if background:
            assert window.is_current("plans")
            assert window.import_notice.text() == "打开新导入的材料"
            window.import_notice.click()
        assert window.is_current("reader")
        assert not window.import_notice.isVisible()
        reader = window.pages["reader"]
        assert all(text in reader.browser.toPlainText() for text in ENGLISH)
        assert len(reader.playback.model.rows) == len(ENGLISH)
        reader.back.click()
        assert window.pages["plans"].plan.currentData() == page.doc_picker.currentData()
