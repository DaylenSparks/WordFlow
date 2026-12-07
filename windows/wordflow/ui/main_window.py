"""主窗口：4 个核心学习导航 + 左下角设置齿轮。"""

from __future__ import annotations

import ctypes
import logging
import sys

from PySide6.QtCore import QByteArray, QSize, QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from wordflow.materials import material_folder, sentence_rows
from wordflow.ui.assistant import AssistantPage
from wordflow.ui.coach_records import CoachRecordsWidget
from wordflow.ui.common import app_icon, nav_icon
from wordflow.ui.import_page import ImportPage
from wordflow.ui.plans import PlanPage, PlanWordsPage
from wordflow.ui.practice import PracticePage
from wordflow.ui.reader import ReaderPage
from wordflow.ui.settings_page import SettingsPage
from wordflow.ui.shadowing import ShadowingPage
from wordflow.ui.stats_page import StatsPage
from wordflow.ui.theme import build_qss, nav_icon_colors, sidebar_color, sidebar_is_light
from wordflow.ui.word_list import WordListPage

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35
DWMWA_TEXT_COLOR = 36

# 左侧 4 个核心学习入口；设置固定在侧栏最左下角齿轮入口。
NAV_SECTIONS = (
    ("学习计划", (("plans", "我的计划"), ("import", "导入新计划"))),
    ("练习与复习", (("review", "复习"), ("learn", "新学"), ("placement", "摸底测试"), ("shadowing", "跟读训练"))),
    ("词库与统计", (("learning", "生词本"), ("studying", "在学本"), ("mastered", "熟词本"), ("plan_words", "计划单词"), ("stats", "学习统计"))),
    ("AI助教", (("coach", "口语陪练"), ("assistant", "模型接入"))),
)


class PageStack(QStackedWidget):
    """页面很高时仍允许窗口缩小，多出来的内容在滚动区域里看。"""

    def minimumSizeHint(self) -> QSize:
        return QSize(420, 300)

    def sizeHint(self) -> QSize:
        return QSize(980, 660)


class MainWindow(QMainWindow):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("WordFlow 词流")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(800, 480)
        self.resize(self.ctx.settings.integer("window_width", 1220), self.ctx.settings.integer("window_height", 780))
        saved_geometry = self.ctx.settings.get("window_geometry", "")
        if saved_geometry:
            self.restoreGeometry(QByteArray.fromHex(saved_geometry.encode("ascii", errors="ignore")))

        self.pages = {
            "plans": PlanPage(ctx, self),
            "import": ImportPage(ctx, self),
            "plan_words": PlanWordsPage(ctx, self),
            "reader": ReaderPage(ctx, self),
            "review": PracticePage(ctx, self, "review"),
            "learn": PracticePage(ctx, self, "learn"),
            "placement": PracticePage(ctx, self, "placement"),
            "shadowing": ShadowingPage(ctx, self),
            "learning": WordListPage(ctx, self, "learning"),
            "studying": WordListPage(ctx, self, "studying"),
            "mastered": WordListPage(ctx, self, "mastered"),
            "stats": StatsPage(ctx, self),
            "coach": CoachRecordsWidget(ctx),
            "assistant": AssistantPage(ctx, self),
            "settings": SettingsPage(ctx, self),
        }
        self.nav_buttons: dict[str, QPushButton] = {}
        self.section_buttons: dict[str, QPushButton] = {}
        self.route_section: dict[str, str] = {"settings": "settings"}
        self.current_route: str | None = None
        self.reader_parent = "plans"
        self.import_in_progress = False
        self._exit_sync_finished = False
        self.ready_material = None

        # 总熟词本（mastered）固定全局范围，不接入活动计划筛选。
        self.plan_filters = {
            key: self.pages[key].document for key in ("review", "learn", "placement", "learning", "studying")
        }
        for combo in self.plan_filters.values():
            combo.activated.connect(lambda _index, picker=combo: self.set_active_plan(picker.currentData()))

        self._build()
        self.pages["import"].import_started.connect(self._import_started)
        self.pages["import"].import_result.connect(self._import_result)
        self._tray()
        self.go("plans")
        coach = self.pages["coach"]
        coach.passage_finished.connect(self._coach_passage_finished)
        QTimer.singleShot(0, coach, coach.sync)

    def _build(self) -> None:
        host = QWidget()
        host.setObjectName("shell")
        layout = QHBoxLayout(host)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ---- 加宽左侧栏（4 核心项 + 底部设置齿轮）----
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(228)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 20, 16, 16)
        side.setSpacing(4)

        brand = QHBoxLayout()
        brand.setSpacing(11)
        mark = QLabel("词")
        mark.setObjectName("brandMark")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(38, 38)
        names = QVBoxLayout()
        names.setSpacing(1)
        title = QLabel("WordFlow")
        title.setObjectName("appTitle")
        subtitle = QLabel("词流 · 英语学习")
        subtitle.setObjectName("muted")
        names.addWidget(title)
        names.addWidget(subtitle)
        brand.addWidget(mark)
        brand.addLayout(names, 1)
        side.addLayout(brand)
        side.addSpacing(22)

        nav_host = QWidget()
        nav_host.setObjectName("navHost")
        nav_layout = QVBoxLayout(nav_host)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(6)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for label, routes in NAV_SECTIONS:
            key = routes[0][0]
            self.route_section.update((route, key) for route, _label in routes)
            button = QPushButton(label)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setIconSize(QSize(19, 19))
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            button.setMinimumHeight(max(42, button.fontMetrics().height() + 18))
            button.clicked.connect(lambda _checked=False, name=key: self.go(name))
            self._nav_group.addButton(button)
            self.nav_buttons[key] = button
            nav_layout.addWidget(button)
        nav_layout.addStretch(1)

        self.nav_scroll = QScrollArea()
        self.nav_scroll.setObjectName("sidebarScroll")
        self.nav_scroll.setWidgetResizable(True)
        self.nav_scroll.setFrameShape(QFrame.NoFrame)
        self.nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.nav_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.nav_scroll.setWidget(nav_host)
        self.nav_scroll.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        side.addWidget(self.nav_scroll, 1)

        self.import_notice = QPushButton()
        self.import_notice.setObjectName("importNotice")
        self.import_notice.setCursor(Qt.PointingHandCursor)
        self.import_notice.clicked.connect(self._show_import_result)
        self.import_notice.hide()
        side.addWidget(self.import_notice)

        divider = QFrame()
        divider.setObjectName("sideDivider")
        side.addSpacing(4)
        side.addWidget(divider)
        side.addSpacing(6)

        self.dict_state = QLabel()
        self.dict_state.setWordWrap(True)
        self.dict_state.setObjectName("dictChip")
        self.dict_state.setMinimumHeight(self.dict_state.fontMetrics().height() + 14)
        side.addWidget(self.dict_state)
        side.addSpacing(4)

        # 左下角固定设置齿轮入口
        self.settings_button = QPushButton("设置")
        self.settings_button.setObjectName("settingsNav")
        self.settings_button.setAccessibleName("设置")
        self.settings_button.setToolTip("通用设置、语音朗读与数据备份")
        self.settings_button.setCheckable(True)
        self.settings_button.setCursor(Qt.PointingHandCursor)
        self.settings_button.setIconSize(QSize(18, 18))
        self.settings_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.settings_button.setMinimumHeight(max(36, self.settings_button.fontMetrics().height() + 14))
        self.settings_button.clicked.connect(lambda: self.go("settings"))
        self._nav_group.addButton(self.settings_button)
        side.addWidget(self.settings_button)

        self._apply_nav_icons(self.ctx.settings.get("theme", "light"))

        # ---- 右侧主舞台 ----
        stage_host = QWidget()
        stage_host.setObjectName("shell")
        stage_margin = QVBoxLayout(stage_host)
        stage_margin.setContentsMargins(6, 10, 12, 12)
        stage = QFrame()
        stage.setObjectName("stage")
        content_layout = QVBoxLayout(stage)
        content_layout.setContentsMargins(24, 16, 24, 18)
        content_layout.setSpacing(12)

        self.section_bar = self._section_navigation()
        content_layout.addWidget(self.section_bar)

        self.hosts: dict[str, QScrollArea] = {}
        self.stack_widget = PageStack()
        self.stack_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        for key in self.pages:
            self.stack_widget.addWidget(self._host(key))
        content_layout.addWidget(self.stack_widget, 1)
        stage_margin.addWidget(stage)

        layout.addWidget(sidebar)
        layout.addWidget(stage_host, 1)
        self.setCentralWidget(host)
        self._refresh_dict_state()

    def _section_navigation(self) -> QWidget:
        host = QFrame()
        host.setObjectName("sectionBarHost")
        outer = QHBoxLayout(host)
        outer.setContentsMargins(0, 0, 0, 2)
        outer.setSpacing(0)
        track = QFrame()
        track.setObjectName("segmentedTrack")
        row = QHBoxLayout(track)
        row.setContentsMargins(4, 4, 4, 4)
        row.setSpacing(4)
        for _label, routes in NAV_SECTIONS:
            for route, title in routes:
                button = QPushButton(title)
                button.setObjectName("sectionTab")
                button.setCheckable(True)
                button.setCursor(Qt.PointingHandCursor)
                button.clicked.connect(lambda _checked=False, name=route: self.go(name))
                self.section_buttons[route] = button
                row.addWidget(button)
        outer.addWidget(track)
        outer.addStretch(1)
        return host

    def _host(self, key: str) -> QScrollArea:
        page = self.pages[key]
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        area.setWidget(page)
        area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.hosts[key] = area
        return area

    def _refresh_dict_state(self) -> None:
        if self.ctx.dictionary.available:
            count = self.ctx.dictionary.entry_count
            label = f"本地词典 · {count // 10000}万+ 词" if count >= 10000 else f"本地词典 · {count} 词"
            self.dict_state.setText(label)
        else:
            self.dict_state.setText("本地词典未加载")

    def go(self, key: str) -> None:
        if key == "home":
            key = "plans"
        elif key == "listen":
            key = "shadowing"
        page = self.pages[key]
        return_to_plan = key == "plans" and self.current_route == "reader" and self.reader_parent == "plans"
        if self.current_route and self.current_route != key:
            leave = getattr(self.pages[self.current_route], "on_leave", None)
            if leave:
                leave()
        self.current_route = key
        if key == "import":
            self.import_notice.hide()
            self.ready_material = None
        elif self.import_in_progress:
            self.import_notice.show()
        self.stack_widget.setCurrentWidget(self.hosts[key])
        if key in {"assistant", "settings"}:
            self.hosts[key].verticalScrollBar().setValue(0)

        tab = self.reader_parent if key == "reader" else key
        section = self.route_section.get(tab, "plans")
        if section == "settings":
            self.settings_button.setChecked(True)
            self.section_bar.setVisible(False)
        else:
            self.nav_buttons[section].setChecked(True)
            self.nav_scroll.ensureWidgetVisible(self.nav_buttons[section], 0, 0)
            self.section_bar.setVisible(key != "reader")
            for name, button in self.section_buttons.items():
                button.setVisible(self.route_section.get(name) == section)
                button.setChecked(name == tab)

        refresher = getattr(page, "on_show", None)
        if refresher:
            refresher()
        if return_to_plan and self.active_plan_id() in (None, self.pages["reader"].document_id):
            page.select_plan(self.pages["reader"].document_id)
        if key in self.plan_filters and not getattr(page, "study_widget", None):
            combo = self.plan_filters[key]
            index = combo.findData(self.active_plan_id())
            if index >= 0:
                combo.setCurrentIndex(index)

    def active_plan_id(self) -> int | None:
        plan_id = self.ctx.settings.integer("active_study_plan")
        if not plan_id:
            return None
        if self.ctx.store.is_study_plan(plan_id):
            return plan_id
        self.set_active_plan(None)
        return None

    def set_active_plan(self, document_id: int | None) -> None:
        value = document_id or 0
        if self.ctx.settings.integer("active_study_plan") != value:
            self.ctx.settings.set("active_study_plan", value)

    def open_plan_words(self, document_id: int, *, filter_mode: str | None = None) -> None:
        self.set_active_plan(document_id)
        self.go("plan_words")
        if filter_mode:
            page = self.pages["plan_words"]
            if filter_mode == "all_words":
                page.search.clear()
            page.set_filter_mode(filter_mode)

    def is_current(self, key: str) -> bool:
        return self.current_route == key

    def _import_started(self) -> None:
        self.import_in_progress = True
        self.ready_material = None
        self.import_notice.setText("查看导入进度…")
        self.import_notice.setVisible(not self.is_current("import"))

    def _import_result(self, document_id: int | None) -> None:
        self.import_in_progress = False
        self.ready_material = document_id
        self.import_notice.setText("打开新导入的材料" if document_id else "查看导入结果")
        self.import_notice.setVisible(not self.is_current("import"))

    def _show_import_result(self) -> None:
        document_id = self.ready_material
        self.import_notice.hide()
        self.ready_material = None
        if document_id:
            self.open_material(document_id, from_import=True)
        else:
            self.go("import")

    def open_material(self, document_id: int, *, from_import: bool = False) -> None:
        self.set_active_plan(document_id)
        material = self.ctx.store.get_material(document_id)
        if material and (self.is_current("import") or from_import):
            if not sentence_rows(material_folder(self.ctx.data_dir, material["pack_path"]), material.get("active_clip_version") or ""):
                self.go("plans")
                self.pages["plans"].select_plan(document_id)
                return
        self.open_reader(document_id, sentences=bool(material), return_to="plans")

    def open_listen(self, folder) -> None:
        self.pages["shadowing"].open_folder(folder)
        self.go("shadowing")

    def open_reader(self, document_id: int, *, sentences: bool | None = None, return_to: str = "plans") -> None:
        self.reader_parent = return_to
        if sentences is None:
            sentences = bool(self.ctx.store.get_material(document_id))
        self.pages["reader"].load(document_id, sentences=sentences)
        self.go("reader")

    def send_coach_passage(self, document_id: int, title: str, text: str) -> bool:
        return self.pages["coach"].send(document_id, title, text)

    def _coach_passage_finished(self, message: str) -> None:
        for reader in (self.pages["reader"], self.pages["shadowing"].reader):
            reader.set_coach_sending(False)
            reader.notice.setTextFormat(Qt.PlainText)
            reader.notice.setText(message)

    def open_learn_words(self, word_ids: list[int]) -> None:
        self.go("learn")
        self.pages["learn"].start_with_words(word_ids)

    def open_review_words(self, word_ids: list[int]) -> None:
        self.go("review")
        self.pages["review"].start_with_words(word_ids)

    def open_placement(self, document_id: int | None = None) -> None:
        self.set_active_plan(document_id)
        self.go("placement")
        self.pages["placement"].select_plan(document_id)

    def open_ability_verification(self, ability: str, document_id: int | None = None) -> None:
        self.set_active_plan(document_id)
        self.go("review")
        self.pages["review"].start_ability(ability, document_id)

    def open_coach_lesson(self, document_id: int | None = None) -> None:
        self.set_active_plan(document_id)
        self.go("coach")
        self.pages["coach"].generate_lesson(document_id)

    def _apply_nav_icons(self, mode: str) -> None:
        off, on = nav_icon_colors(mode)
        icon_map = {"plans": "plans", "review": "review", "learning": "learning", "coach": "coach"}
        for key, button in self.nav_buttons.items():
            button.setIcon(nav_icon(icon_map.get(key, key), off, on))
        self.settings_button.setIcon(nav_icon("gear", off, on))

    def apply_theme(self, mode: str) -> None:
        self.ctx.settings.set("theme", mode)
        QApplication.instance().setStyleSheet(build_qss(mode))
        self._apply_nav_icons(mode)
        for page in self.pages.values():
            on_theme = getattr(page, "on_theme", None)
            if on_theme:
                on_theme()
        if self.isVisible():
            self._tint_title_bar(mode)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._tint_title_bar(self.ctx.settings.get("theme", "light"))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.current_route:
            page = self.pages[self.current_route]
            hook = getattr(page, "_apply_responsive", None)
            if hook:
                hook()
            relayout = getattr(page, "_relayout_modes", None)
            if relayout:
                w = self.width()
                relayout(4 if w >= 1120 else (2 if w >= 900 else 1))

    def _tint_title_bar(self, mode: str) -> None:
        if sys.platform != "win32" or QApplication.platformName() != "windows":
            return
        hwnd = ctypes.c_void_p(int(self.winId()))
        set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
        color = QColor(sidebar_color(mode))
        colorref = color.red() | (color.green() << 8) | (color.blue() << 16)
        caption = ctypes.c_uint32(colorref)
        if set_attribute(hwnd, DWMWA_CAPTION_COLOR, ctypes.byref(caption), ctypes.sizeof(caption)) != 0:
            return
        light_caption = sidebar_is_light(mode)
        dark_flag = 0 if light_caption else 1
        text_color = 0x2A170F if light_caption else 0xFFFFFF
        for attribute, value in (
            (DWMWA_USE_IMMERSIVE_DARK_MODE, dark_flag),
            (DWMWA_BORDER_COLOR, colorref),
            (DWMWA_TEXT_COLOR, text_color),
        ):
            setting = ctypes.c_uint32(value)
            set_attribute(hwnd, attribute, ctypes.byref(setting), ctypes.sizeof(setting))
        self.setWindowTitle(" ")

    def _tray(self) -> None:
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip("WordFlow")
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
            QTimer.singleShot(1200, self._remind)

    def _remind(self) -> None:
        if not self.ctx.settings.flag("reminder"):
            return
        data = self.ctx.store.dashboard(self.ctx.settings.integer("daily_new_limit", 20))
        if data["due_total"] and self.tray.isVisible():
            self.tray.showMessage("WordFlow", f"今天有 {data['due_total']} 个单词到了复习时间。", QSystemTrayIcon.Information, 4000)

    def closeEvent(self, event) -> None:
        settings = self.pages["settings"]
        if self.pages["plans"].audio_sync_in_progress() or self.pages["import"].cancel_on_close():
            event.ignore()
            return
        if settings.sync_in_progress():
            if self.isEnabled():
                self.setEnabled(False)
                settings.sync_stopped.connect(self.close, Qt.SingleShotConnection)
            event.ignore()
            return
        if not self._exit_sync_finished and settings.try_auto_sync():
            self.setEnabled(False)
            settings.sync_stopped.connect(self._close_after_sync, Qt.SingleShotConnection)
            event.ignore()
            return
        settings.auto_sync_timer.stop()
        try:
            self.ctx.settings.set("window_geometry", bytes(self.saveGeometry().toHex()).decode("ascii"))
        except Exception:
            pass
        for page in self.pages.values():
            shutdown = getattr(page, "shutdown", None)
            if shutdown:
                shutdown()
        try:
            self.pages["settings"].maybe_backup()
        except Exception:
            logging.getLogger("wordflow").exception("退出备份失败")
        event.accept()

    def _close_after_sync(self) -> None:
        self._exit_sync_finished = True
        self.close()
