import json
from types import SimpleNamespace
from unittest.mock import Mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from wordflow.ui.reader import ReaderPage


def test_read_and_play_indexed_audio_in_place(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    clips = tmp_path.resolve() / "materials" / "test" / "sentences_by_sentence"
    clips.mkdir(parents=True)
    rows = [
        {"id": "001", "text": "First line.", "translation": "第一句。"},
        {"id": "002", "text": "Second line.", "translation": "第二句。"},
        {"id": "003", "text": "Third line.", "translation": "第三句。"},
    ]
    (clips / "index.json").write_text(json.dumps(rows), encoding="utf-8")
    for name in ("001.mp3", "003.mp3", "unindexed.mp3"):
        (clips / name).touch()
    ctx = Mock()
    ctx.data_dir = tmp_path
    ctx.settings.flag.return_value = False
    ctx.settings.real.return_value = 1.0
    ctx.settings.get.return_value = ""
    ctx.dictionary.available = False
    ctx.store.get_document.return_value = {
        "title": "A short lesson", "content": "First line. Second line. Third line.", "status": "ok",
    }
    ctx.store.get_material.return_value = {"pack_path": "materials/test"}
    ctx.store.document_status_map.return_value = {}
    navigator = SimpleNamespace(send_coach_passage=Mock(return_value=False), reader_parent="plans", go=Mock())
    reader = ReaderPage(ctx, navigator)
    reader.load(7, sentences=True)
    reader.resize(510, 560)
    reader.show()
    app.processEvents()
    try:
        playback = reader.playback
        play_file = Mock()
        monkeypatch.setattr(playback.player, "play_file", play_file)
        browser = reader.browser
        assert browser.toPlainText().count("播放第") == 2
        assert "第 2 句 · 音频待补齐" in browser.toPlainText()
        assert reader.play_sentences.isChecked() and reader.lookup_words.isVisible()
        assert playback.auto_next.isVisible() and playback.loop.isVisible()
        playback.loop.click()
        assert playback.loop.isChecked() and not playback.auto_next.isChecked()
        playback.auto_next.click()
        assert playback.auto_next.isChecked() and not playback.loop.isChecked()
        assert reader.back.text() == "返回计划"
        assert reader.minimumSizeHint().width() <= 510

        def text_point(label, *, end=False):
            cursor = browser.document().find(label)
            assert not cursor.isNull()
            cursor.setPosition(cursor.selectionEnd() if end else cursor.selectionStart())
            return browser.cursorRect(cursor).center() + QPoint(2, 0)

        def click_link(label, href):
            point = text_point(label)
            assert browser.anchorAt(point) == href
            QTest.mouseClick(browser.viewport(), Qt.LeftButton, pos=point)

        click_link("Third", "wordflow-audio:1")
        play_file.assert_called_once_with(str(clips / "003.mp3"))
        click_link("第一句", "wordflow-audio:0")
        play_file.assert_called_with(str(clips / "001.mp3"))
        click_link("播放第 3 句", "wordflow-audio:1")
        play_file.assert_called_with(str(clips / "003.mp3"))
        # 点击句子卡片右侧空白区域（无文字链接处）同样可以直接播该句原声
        first_blank = QPoint(browser.viewport().width() - 20, text_point("First").y())
        assert browser.anchorAt(first_blank) == ""
        QTest.mouseClick(browser.viewport(), Qt.LeftButton, pos=first_blank)
        play_file.assert_called_with(str(clips / "001.mp3"))
        third_blank = QPoint(browser.viewport().width() - 20, text_point("Third").y())
        assert browser.anchorAt(third_blank) == ""
        QTest.mouseClick(browser.viewport(), Qt.LeftButton, pos=third_blank)
        play_file.assert_called_with(str(clips / "003.mp3"))
        highlights = browser.extraSelections()
        assert highlights[0].cursor.blockNumber() == 2
        assert playback.now.text() == "第 3 句"
        play_file.reset_mock()
        click_link("第二句", "")
        QTest.mousePress(browser.viewport(), Qt.LeftButton, pos=text_point("Third line."))
        QTest.mouseMove(browser.viewport(), text_point("Third line.", end=True))
        QTest.mouseRelease(browser.viewport(), Qt.LeftButton, pos=text_point("Third line.", end=True))
        play_file.assert_not_called()
        reader.send_passage.click()
        navigator.send_coach_passage.assert_called_once_with(7, "A short lesson", "Third line.")
        navigator.send_coach_passage.reset_mock()
        previous = next(b for b in playback.findChildren(QPushButton) if b.text() == "上一句")
        previous.click()
        play_file.assert_called_with(str(clips / "001.mp3"))
        playback.player.finished.emit()
        play_file.assert_called_with(str(clips / "003.mp3"))

        reader.bilingual.click()
        assert browser.toPlainText() == ctx.store.get_document.return_value["content"]
        assert playback.isVisible()
        reader.bilingual.click()
        lookup = Mock()
        monkeypatch.setattr("wordflow.ui.reader.LookupDialog", lookup)
        reader.lookup_words.setFocus()
        QTest.keyClick(reader.lookup_words, Qt.Key_Space)
        assert reader.lookup_words.isChecked()
        click_link("Second", "https://wordflow.local/second")
        lookup.assert_called_once_with(ctx, "second", 7, reader)
        click_link("播放第 1 句", "wordflow-audio:0")
        play_file.assert_called_with(str(clips / "001.mp3"))
        cursor = browser.document().find("播放第 3 句")
        cursor.setPosition(cursor.selectionStart())
        cursor.setPosition(browser.document().find("Third line.").selectionEnd(), QTextCursor.KeepAnchor)
        browser.setTextCursor(cursor)
        reader.send_passage.click()
        navigator.send_coach_passage.assert_called_once_with(7, "A short lesson", "Third line.")

        reader.back.click()
        navigator.go.assert_called_once_with("plans")
        stop = Mock()
        monkeypatch.setattr(playback.player, "stop", stop)
        reader.on_leave()
        stop.assert_called_once_with()
        reader.load(8)
        assert not reader.bilingual.isVisible() and not playback.isVisible()
        assert not playback.model.rows
        assert browser.toPlainText() == ctx.store.get_document.return_value["content"]
    finally:
        reader.close()
