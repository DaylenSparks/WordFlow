import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from tests.support import write_dictionary
from wordflow.ai import AIClient, material_client_from_settings
from wordflow.context import AppContext
from wordflow.importer import Importer, ScanReport
from wordflow.ui.assistant import AssistantPage
from wordflow.ui.import_page import ImportPage


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    dictionary = tmp_path / "dictionary.db"
    write_dictionary(dictionary)
    ctx = AppContext(tmp_path / "study.db", dictionary)
    try:
        yield app, ctx
    finally:
        ctx.close()


def test_permission_is_explicit_and_shared_across_pages(desktop, monkeypatch):
    app, ctx = desktop
    page = ImportPage(ctx, None)
    page.on_show()
    page.show()
    page.edit_mode.click()
    assert not page.mode_options.isHidden()
    assert page.connection.api_key.echoMode() == QLineEdit.Password
    page.allow_online.click()
    assert "API Key" in page.connection_feedback.text()
    assert not ctx.settings.flag("ai_enabled")
    app.clipboard().setText("test-key")
    page.connection.api_key.setFocus()
    monkeypatch.setattr("wordflow.ui.import_page.tell", lambda *args: pytest.fail("密钥粘贴误触截图导入"))
    QTest.keyClick(page.connection.api_key, Qt.Key_V, Qt.ControlModifier)
    assert page.connection.api_key.text() == "test-key"
    ping = Mock(return_value="OK")
    monkeypatch.setattr(AIClient, "complete", ping)
    page.connection.test.click()
    assert QThreadPool.globalInstance().waitForDone(2000)
    app.processEvents()
    assert ping.call_args.args == ("你是连接测试。", "只回复 OK。")
    assert page.connection_feedback.text() == "连接成功。"
    assert material_client_from_settings(ctx.settings) is None
    page.allow_online.click()
    assert page.mode_options.isHidden()
    assert "DeepSeek" in page.mode_status.text()
    assert material_client_from_settings(ctx.settings).api_key == "test-key"
    assistant = AssistantPage(ctx, None)
    assistant.on_show()
    assert all(box.isChecked() for box in (assistant.enabled, assistant.consent, assistant.material_consent))
    page.edit_mode.click()
    page.local_only.click()
    assert material_client_from_settings(ctx.settings) is None
    assert ctx.settings.flag("ai_consent") and ctx.settings.flag("ai_enabled")
    page.edit_mode.click()
    page.allow_online.click()
    page.edit_mode.click()
    page.connection.provider.setCurrentIndex(page.connection.provider.findData("openai"))
    assert page.connection.api_key.text() == ""
    assert material_client_from_settings(ctx.settings) is None
    assistant.on_show()
    assert assistant.provider.currentData() == "openai" and not assistant.material_consent.isChecked()


def test_close_during_connection_check_is_independent_of_imports(desktop, monkeypatch):
    app, ctx = desktop
    page = ImportPage(ctx, None)
    entered, release = threading.Event(), threading.Event()
    def ping(*args, **kwargs):
        entered.set()
        assert release.wait(3)
        return "OK"
    monkeypatch.setattr(AIClient, "complete", ping)
    events = []
    page.import_started.connect(lambda: events.append("started"))
    page.import_result.connect(events.append)
    page.edit_mode.click()
    page.connection.api_key.setText("test-key")
    page.connection.test.click()
    try:
        assert entered.wait(2)
        assert page.worker is None and page.start_button.isEnabled()
        assert not page.cancel_on_close()
        page.shutdown()
    finally:
        release.set()
        assert QThreadPool.globalInstance().waitForDone(2000)
    app.processEvents()
    assert not events
    assert material_client_from_settings(ctx.settings) is None


def test_open_only_single_finished_foreground_material(desktop, tmp_path):
    _, ctx = desktop
    navigator = SimpleNamespace(is_current=Mock(return_value=True), open_material=Mock())
    page = ImportPage(ctx, navigator)
    notifications = []
    page.import_result.connect(notifications.append)
    importer = Importer(ctx.store, ctx.dictionary, ctx.settings.extract_options())
    first = tmp_path / "train.png"
    second = tmp_path / "bus.png"
    results = [
        importer.import_material(path.stem, word, fingerprint, path, "image", f"materials/{fingerprint}")
        for path, word, fingerprint in ((first, "apple", "a" * 64), (second, "bank", "b" * 64))
    ]
    page.files = [first]
    page._done(ScanReport([results[0]]))
    assert notifications[-1] == results[0].document_id
    navigator.is_current.assert_called_with("import")
    navigator.open_material.assert_called_once_with(results[0].document_id)
    navigator.open_material.reset_mock()
    navigator.is_current.return_value = False
    page._done(ScanReport([results[0]]))
    assert notifications[-1] == results[0].document_id
    navigator.open_material.assert_not_called()
    navigator.is_current.return_value = True
    page._done(ScanReport([results[0]], cancelled=True))
    assert notifications[-1] is None
    navigator.open_material.assert_not_called()
    page.files = [first, second]
    page._done(ScanReport(results))
    assert notifications[-1] is None
    navigator.open_material.assert_not_called()
    assert page.doc_picker.count() == 2
    page.doc_picker.setCurrentIndex(page.doc_picker.findData(results[1].document_id))
    page.plan_button.click()
    navigator.open_material.assert_called_once_with(results[1].document_id)
