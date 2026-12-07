import json
from types import SimpleNamespace

from PIL import Image
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QFileDialog

from tests.support import write_dictionary
from wordflow.constants import ENTRY_SCREENSHOT_VOCAB
from wordflow.context import AppContext
from wordflow.extract import ExtractOptions
from wordflow.importer import Importer
from wordflow.materials import has_media_source_cache, material_folder
from wordflow.ui.main_window import MainWindow


def test_paste_screenshot_once_and_open_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    app = QApplication.instance() or QApplication([])
    dictionary = tmp_path / "test-dictionary.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    window = MainWindow(ctx)
    image = QImage(200, 100, QImage.Format_RGB32)
    image.fill(0xFFFFFF)
    monkeypatch.setattr(QApplication, "clipboard", lambda: SimpleNamespace(image=lambda: image))
    monkeypatch.setattr("wordflow.image_material.recognize_image", lambda _: "apple apple bank")
    page = window.pages["import"]
    window.go("import")
    try:
        page.paste.click()
        assert page.worker.wait(10000)
        app.processEvents()
        assert page.doc_picker.count() == 1
        document_id = page.doc_picker.currentData()
        assert page.plan_button.text() == "打开学习材料"
        assert window.is_current("plans")
        plan = window.pages["plans"]
        assert plan.plan.currentData() == document_id
        assert "2 个词待生成例句" in plan.material_status.text()
        assert plan.read.text() == "阅读原文"
        plan.words.click()
        assert window.is_current("plan_words")
        word_page = window.pages["plan_words"]
        assert word_page.plan.currentData() == document_id
        assert [(row["lemma"], row["frequency"]) for row in word_page.model.rows] == [("apple", 2), ("bank", 1)]
        window.go("import")
        page.paste.click()
        assert page.worker.wait(10000)
        app.processEvents()
        assert page.doc_picker.currentData() == document_id
        assert len(ctx.store.list_study_plans()) == 1
    finally:
        window.close()
        ctx.close()


def test_multiple_screenshots_make_one_plan_and_reuse_ocr_on_retry(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    app = QApplication.instance() or QApplication([])
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    window = MainWindow(ctx)
    first, second = tmp_path / "first.png", tmp_path / "second.jpg"
    Image.new("RGB", (120, 60), "black").save(first)
    Image.new("RGB", (120, 60), "white").save(second)
    paths = [str(first), str(second)]
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *_: (paths, ""))
    calls = []
    second_text = "只有中文"

    def recognize(bitmap):
        is_first = bitmap.getpixel((0, 0))[0] < 128
        calls.append(is_first)
        return "apple bank" if is_first else second_text

    monkeypatch.setattr("wordflow.image_material.recognize_image", recognize)
    page = window.pages["import"]
    window.go("import")
    page._entry_cards[ENTRY_SCREENSHOT_VOCAB].click()
    page.browse.click()
    assert "2 张截图，将合并为一个计划" in page.path_label.text()

    def import_selection():
        page.start_button.click()
        assert page.worker.wait(10000)
        app.processEvents()

    try:
        import_selection()
        assert not ctx.store.list_study_plans()
        assert "second.jpg" in page.log.toPlainText()
        assert json.loads(ctx.settings.get("unfinished_material_import")) == paths

        second_text = "apple book"
        import_selection()
        assert window.is_current("plans") and page.doc_picker.count() == 1
        document_id = page.doc_picker.currentData()
        assert [row["id"] for row in ctx.store.list_study_plans()] == [document_id]
        assert ctx.store.get_document(document_id)["content"] == "apple bank\napple book"
        words = {row["lemma"]: row["frequency"] for row in ctx.store.document_words(document_id)}
        assert words == {"apple": 2, "bank": 1, "book": 1}
        assert ctx.store.plan_sense_book(document_id)["counts"]["needs_confirmation"] == 4
        assert json.loads(ctx.settings.get("unfinished_material_import")) == []

        window.go("import")
        import_selection()
        assert page.doc_picker.currentData() == document_id
        assert calls == [True, False, False]
        assert len(ctx.store.list_study_plans()) == 1
    finally:
        window.close()
        ctx.close()


def test_resume_screenshot_from_db_after_backup_restored(tmp_path, monkeypatch):
    from wordflow.materials import import_material_file

    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path))
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    try:
        importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
        original = tmp_path / "moved.png"
        fingerprint = "a" * 64
        result = importer.import_material("截图", "apple bank", fingerprint, original, "image",
                                          f"materials/{fingerprint}")
        record = ctx.store.get_material(result.document_id)
        assert not material_folder(tmp_path, record["pack_path"]).exists()
        retry = import_material_file(importer, original, tmp_path, lambda _: None, lambda: False, record)
        assert retry.document_id == result.document_id
        assert "例句待生成" in retry.message
        assert len(ctx.store.list_study_plans()) == 1
    finally:
        ctx.close()


def test_missing_original_can_only_be_replaced_by_complete_audio_cache(tmp_path):
    folder = tmp_path / "pack"
    output = folder / "output"
    output.mkdir(parents=True)
    (output / "word_timeline.json").write_text("{}")
    assert not has_media_source_cache(folder)
    (output / "material_talk.json").write_text('{"spans": [{}, {}]}')
    clips = folder / "sentences_by_sentence"
    clips.mkdir()
    (clips / "001.mp3").write_bytes(b"first clip")
    assert not has_media_source_cache(folder)
    (clips / "002.mp3").write_bytes(b"second clip")
    assert has_media_source_cache(folder)
