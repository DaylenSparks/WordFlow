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


def test_plan_selection_refreshes_stats_with_shared_words_and_opens_all_words(desktop):
    from wordflow.ui.widgets import PlanItemCard

    _, window, ctx = desktop
    store = ctx.store
    importer = Importer(store, ctx.dictionary, ExtractOptions())
    first = importer.import_article("苹果和书", "An apple and a book.").document_id
    second = importer.import_article("只有苹果", "An apple.").document_id
    for plan in (first, second):
        store.set_study_plan(plan)
    apple = store.get_word_by_lemma("apple")["id"]
    book = store.get_word_by_lemma("book")["id"]
    store.move_words_to_mastered([book])
    study = StudyService(store, ctx.dictionary)
    for plan, result in ((first, "correct"), (second, "wrong")):
        session = store.create_session("placement", "quiz", plan, None, [{"word_id": apple}])
        study.answer(session, store.session_items(session)[0], result=result, rating=None, chosen="苹果")
    sense = store.create_learning_sense(apple, pos="n", gloss_zh="苹果")
    session = store.create_session("verify_read", "quiz", first, None, [
        {"word_id": apple, "learning_sense_id": sense["id"], "ability": "read"},
    ])
    item = store.session_items(session)[0]
    store.record_attempt(sense_id=sense["id"], ability="read", outcome="pass", session_id=session, session_item_id=item["id"])

    for plan, metrics, trend in ((first, ["2", "100.0%", "1"], [100]), (second, ["1", "0.0%", "0"], [0])):
        window.go("plans")
        card = next(card for card in window.pages["plans"].findChildren(PlanItemCard) if card.plan_id == plan)
        card.click()
        window.go("stats")
        stats = window.pages["stats"]
        assert stats.plan.currentData() == plan
        assert [value.text() for value, _ in stats.metrics] == metrics
        assert stats.accuracy.values == trend

    window.go("plan_words")
    words = window.pages["plan_words"]
    words.set_filter_mode("verified")
    words.search.setText("找不到这个词")
    window.go("plans")
    assert window.pages["plans"].words.text() == "查看计划全部单词"
    window.pages["plans"].words.click()
    assert window.is_current("plan_words") and words.plan.currentData() == second
    assert words.view_filter.currentData() == "all_words" and not words.search.text()
    assert words.model.rowCount() == len(store.document_words(second))


def test_paused_placement_marks_headwords_in_default_known_book(desktop):
    from PySide6.QtWidgets import QPushButton

    _, window, ctx = desktop
    ctx.settings.set("auto_speak", "0")
    store = ctx.store
    apple = store.ensure_word("apple", "apple", ctx.dictionary.lookup("apple"))
    book = store.ensure_word("book", "book", ctx.dictionary.lookup("book"))
    store.move_words_to_mastered([book])
    session = store.create_session("placement", "quiz", None, None, [
        {"word_id": apple, "correct": "苹果", "options": ["苹果", "书"]}, {"word_id": book},
    ])
    window.go("placement")
    page = window.pages["placement"]
    page._mount(session)
    widget = page.study_widget
    next(button for button in widget.findChildren(QPushButton) if button.text() == "加入熟词本").click()
    next(button for button in widget.findChildren(QPushButton) if button.text() == "暂停并退出").click()
    assert store.get_session(session)["status"] == "active"

    window.go("mastered")
    known = window.pages["mastered"]
    assert not known.legacy_mode.isChecked()
    apple_row, book_row = known.sense_model.rows
    assert (apple_row["lemma"], apple_row["sense_id"], apple_row["abilities"]) == ("apple", None, {})
    assert book_row["lemma"] == "book" and book_row["manual_added_at"]
    known.ability_filter.setCurrentIndex(known.ability_filter.findData("read"))
    assert known.sense_model.rows == []
    known.ability_filter.setCurrentIndex(0)
    known.search.setText("apple")
    known.timer.stop()
    known.reload()
    assert [row["lemma"] for row in known.sense_model.rows] == ["apple"]
    assert StudyService(store, ctx.dictionary).undo_last(session) is not None
    known.reload()
    assert known.sense_model.rows == []


def test_placement_report_previews_only_this_session_in_question_order(desktop):
    _, window, ctx = desktop
    store = ctx.store
    importer = Importer(store, ctx.dictionary, ExtractOptions())
    older = importer.import_article("旧材料", "A book.").document_id
    book = store.get_word_by_lemma("book")["id"]
    apple = store.ensure_word("apple", "apple", ctx.dictionary.lookup("apple"))
    previous_only = store.ensure_word("tree", "tree", ctx.dictionary.lookup("tree"))
    store.add_occurrence(book, older, "book", 51)
    assert store.frequency_of(book) == 51

    study = StudyService(store, ctx.dictionary)
    earlier = store.create_session("placement", "quiz", older, None, [{"word_id": previous_only}])
    study.answer(earlier, store.session_items(earlier)[0], result="wrong", rating=None, chosen=None)
    current = store.create_session("placement", "quiz", None, None, [
        {"word_id": apple, "correct": "苹果"}, {"word_id": book, "correct": "书"},
    ])
    first, last = store.session_items(current)
    study.answer(current, first, result="wrong", rating=None, chosen="书")
    study.answer(current, last, result="unknown", rating=None, chosen=None)

    window.go("placement")
    page = window.pages["placement"]
    page._finished(study.report(current))
    text = page.report_body.text()
    assert "错误 1，不认识 1" in text
    assert "本次待巩固" in text
    assert text.index("apple  苹果  （答错）") < text.index("book  书  （不认识）")
    assert "tree" not in text and "51" not in text
    assert page._learning_ids == [apple, book]

    assert study.undo_last(current) is not None
    study.answer(current, last, result="correct", rating=None, chosen="书")
    page._finished(study.report(current))
    assert "book" not in page.report_body.text()
    assert page._learning_ids == [apple]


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


def test_sync_settings_run_in_background_and_restore_local_snapshot(desktop, tmp_path, monkeypatch):
    from contextlib import closing
    from threading import Thread
    from time import monotonic, sleep

    from PySide6.QtWidgets import QPushButton

    from wordflow.store import Store
    from wordflow.sync_server import create_server
    from wordflow.ui import settings_page

    app, window, ctx = desktop
    cloud = tmp_path / "cloud.db"
    token = "test-wordflow-cloud-settings-42-safe"
    window.go("settings")
    page = window.pages["settings"]
    apple = ctx.store.ensure_word("apple", "apple", ctx.dictionary.lookup("apple"))
    button = next(btn for btn in page.findChildren(QPushButton) if btn.text() == "同步学习进度")

    def wait_for_sync():
        deadline = monotonic() + 15
        while page._sync_worker is not None and monotonic() < deadline:
            app.processEvents()
            sleep(0.02)
        assert page._sync_worker is None

    with create_server(cloud, token, 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            page.sync_url.setText(f"http://127.0.0.1:{server.server_port}/sync")
            page.sync_token.setText(token)
            button.click()
            wait_for_sync()
            assert "已把" in page.sync_status.text()
            with closing(Store.open_existing(cloud)) as mobile:
                mobile.move_words_to_mastered([apple])
            button.click()
            wait_for_sync()
            assert "已从云端" in page.sync_status.text()
            assert ctx.store.load_state(apple).status == "mastered"
            backup = next(ctx.backup_path.glob("wordflow-before-sync-*.json"))
            monkeypatch.setattr(settings_page, "confirm", lambda *_args: True)
            monkeypatch.setattr(settings_page.QFileDialog, "getOpenFileName", lambda *_args: (str(backup), ""))
            page._restore_sync_snapshot()
            assert ctx.store.load_state(apple).status != "mastered"
            assert ctx.settings.get("cloud_sync_token") == token
            assert "已从学习数据文件恢复" in page.sync_status.text()
        finally:
            server.shutdown()
            thread.join(timeout=5)
