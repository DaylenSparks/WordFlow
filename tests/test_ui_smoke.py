import pytest

from wordflow.backup import backup_database
from wordflow.context import AppContext
from wordflow.extract import ExtractOptions
from wordflow.importer import Importer
from wordflow.study import StudyService
from wordflow.ui.main_window import MainWindow
from wordflow.ui.theme import build_qss
from tests.support import write_dictionary


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    monkeypatch.setenv("WORDFLOW_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance() or QApplication([])
    original_theme = application.styleSheet()
    application.setStyleSheet(build_qss("light"))
    dictionary = tmp_path / "dict.db"
    write_dictionary(dictionary)
    ctx = AppContext(db_path=tmp_path / "wordflow.db", dict_path=dictionary)
    window = MainWindow(ctx)
    window.show()
    yield application, window, ctx
    window.close()
    ctx.close()
    application.setStyleSheet(original_theme)


def test_window_pages_open(desktop):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QBoxLayout, QScrollArea

    application, window, ctx = desktop
    assert window.is_current("plans")
    for key in (
        "plans",
        "import",
        "plan_words",
        "review",
        "learn",
        "placement",
        "shadowing",
        "learning",
        "studying",
        "mastered",
        "stats",
        "coach",
        "assistant",
        "settings",
    ):
        window.go(key)
        application.processEvents()

    window.resize(980, 600)
    application.processEvents()
    assert window.width() == 980
    assert window.height() == 600

    imported = Importer(ctx.store, ctx.dictionary, ExtractOptions()).import_article("练习计划", "An apple grows here.")
    ctx.store.set_study_plan(imported.document_id, True)
    window.set_active_plan(imported.document_id)
    window.go("plans")
    plans = window.pages["plans"]
    assert plans.plan.currentData() == imported.document_id
    assert "摸底" in plans.primary_cta.text()

    window.resize(800, 480)
    application.processEvents()
    sidebar = window.findChild(QScrollArea, "sidebarScroll")
    assert [button.text() for button in window.nav_buttons.values()] == [
        "学习计划", "练习与复习", "词库与统计", "AI助教",
    ]
    assert sidebar.verticalScrollBar().maximum() == 0
    assert window.settings_button.isVisible()
    assert sidebar.geometry().bottom() < window.settings_button.geometry().top()
    window.settings_button.setFocus(Qt.TabFocusReason)
    assert window.settings_button.hasFocus()

    for section, routes in (
        ("plans", ("plans", "import")),
        ("review", ("review", "learn", "placement", "shadowing")),
        ("learning", ("learning", "studying", "mastered", "plan_words", "stats")),
        ("coach", ("coach", "assistant")),
    ):
        window.nav_buttons[section].click()
        assert window.is_current(section)
        assert {key for key, btn in window.section_buttons.items() if btn.isVisible()} == set(routes)
        for route in routes:
            window.section_buttons[route].click()
            assert window.is_current(route)
            assert window.nav_buttons[section].isChecked()
            assert window.section_buttons[route].isChecked()

    # AI助教 -> 模型接入 在 800x480 首屏可视
    window.nav_buttons["coach"].click()
    window.section_buttons["assistant"].click()
    application.processEvents()
    connection = window.pages["assistant"].connection
    viewport = window.hosts["assistant"].viewport()
    for control in (connection.provider, connection.api_key, connection.save_key):
        assert control.isVisible()
        assert viewport.rect().contains(control.mapTo(viewport, control.rect().center()))
    connection.api_key.setText("first-test-value")
    connection.save_key.click()
    connection.api_key.setText("replacement-test-value")
    connection.save_key.click()
    assert connection.key_status.isVisible()
    window.go("import")
    window.pages["import"].edit_mode.click()
    assert window.pages["import"].connection.api_key.text() == "replacement-test-value"

    # 左下角设置齿轮进入设置页
    window.settings_button.click()
    application.processEvents()
    assert window.is_current("settings")
    assert window.settings_button.isChecked()
    assert not window.section_bar.isVisible()

    for key in ("plans", "review", "shadowing", "assistant", "stats"):
        window.go(key)
        application.processEvents()
        assert window.hosts[key].horizontalScrollBar().maximum() == 0, key

    assert window.pages["stats"].details.direction() == QBoxLayout.TopToBottom
    window.go("settings")
    application.processEvents()
    host = window.stack_widget.currentWidget()
    assert host.widget() is window.pages["settings"]
    assert host.viewport().width() > 400
    assert host.horizontalScrollBar().maximum() == 0
    assert host.verticalScrollBar().maximum() > 0

    window.apply_theme("dark")
    assert ctx.settings.get("theme") == "dark"
    window.close()
    restored = MainWindow(ctx)
    assert restored.size() == window.size()
    restored.close()


def test_plan_filter_follows_a_learner_between_sections(desktop):
    _, window, ctx = desktop
    importer = Importer(ctx.store, ctx.dictionary, ctx.settings.extract_options())
    first = importer.import_article("First", "An apple grows here.").document_id
    second = importer.import_article("Second", "They abandon the plan.").document_id
    for document_id in (first, second):
        ctx.store.set_study_plan(document_id)
    window.set_active_plan(first)
    for route in ("plan_words", "stats", "review", "learning", "studying"):
        window.go(route)
        page = window.pages[route]
        picker = page.plan if route in ("plan_words", "stats") else page.document
        assert picker.currentData() == first
    picker.setCurrentIndex(picker.findData(second))
    picker.activated.emit(picker.currentIndex())
    window.go("plans")
    assert window.active_plan_id() == second
    assert window.pages["plans"].plan.currentData() == second


def test_stats_switches_between_scored_and_empty_plans(desktop):
    _, window, ctx = desktop
    importer = Importer(ctx.store, ctx.dictionary, ExtractOptions())
    imported = importer.import_article("苹果", "An apple grows here.")
    ctx.store.set_study_plan(imported.document_id)
    word = ctx.store.get_word_by_lemma("apple")
    sid = ctx.store.create_session("placement", "quiz", None, None, [{"word_id": word["id"]}])
    study = StudyService(ctx.store, ctx.dictionary)
    study.answer(sid, ctx.store.session_items(sid)[0], result="wrong", rating=None, chosen="wrong")
    other = importer.import_article("另一份计划", "They abandon the plan.")
    ctx.store.set_study_plan(other.document_id)
    window.go("stats")
    stats = window.pages["stats"]
    stats.plan.setCurrentIndex(stats.plan.findData(imported.document_id))
    assert len(stats.activity.values) == 30 and sum(stats.activity.values) == 1
    assert stats.accuracy.values == [0]
    assert stats.metrics[1][0].text() == "0.0%"
    stats.plan.setCurrentIndex(stats.plan.findData(other.document_id))
    assert sum(stats.activity.values) == 0
    assert stats.accuracy.values == []
    assert stats.metrics[1][0].text() == "—"
    stats.plan.setCurrentIndex(0)
    assert sum(stats.activity.values) == 1


def test_restore_resets_only_after_success_and_reloads_practice(desktop, tmp_path, monkeypatch):
    from wordflow.ui import settings_page

    _, window, ctx = desktop
    ctx.settings.set("auto_speak", "0")
    word_id = ctx.store.ensure_word("apple", "apple", ctx.dictionary.lookup("apple"))
    sid = ctx.store.create_session("placement", "quiz", None, None, [{"word_id": word_id}])
    study = StudyService(ctx.store, ctx.dictionary)
    study.answer(sid, ctx.store.session_items(sid)[0], result="wrong", rating=None, chosen="wrong")
    page = window.pages["placement"]
    page._finished(study.report(sid))
    page._undo_last()
    assert page.stack.currentWidget() is page.session_host
    assert page.study_widget.current["word_id"] == word_id
    backup = backup_database(ctx.store, tmp_path / "restore.db")
    ctx.settings.set("daily_new_limit", "42")
    settings = window.pages["settings"]
    monkeypatch.setattr(settings_page, "confirm", lambda *args: True)
    monkeypatch.setattr(settings_page, "tell", lambda *args: None)
    monkeypatch.setattr(settings_page.QFileDialog, "getOpenFileName", lambda *args: (str(ctx.db_path), ""))
    settings._restore()
    assert page.study_widget.service.store.get_session(sid)["status"] == "active"
    monkeypatch.setattr(settings_page.QFileDialog, "getOpenFileName", lambda *args: (str(backup), ""))
    settings._restore()
    assert ctx.settings.integer("daily_new_limit", 20) == 20
    assert page.study_widget is None
    assert page.stack.currentWidget() is page.setup
    assert page._active_id == sid
    window.go("assistant")
    connection = window.pages["assistant"].connection
    connection.api_key.setText("test-key-after-restore")
    connection.save_key.click()
    window.go("import")
    assert window.pages["import"].connection.api_key.text() == "test-key-after-restore"
