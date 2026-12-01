"""摸底、新词和复习三个入口。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from wordflow.constants import OUTCOME_ASSISTED, OUTCOME_FAIL
from wordflow.jobs import start_session
from wordflow.study import StudyService
from wordflow.ui.common import card, fill_study_plan_combo, page_header, section_title, tell
from wordflow.ui.study_widget import StudyWidget
from wordflow.ui.widgets import ActionTile
from wordflow.ui.workers import CallWorker


class PracticePage(QWidget):
    def __init__(self, ctx, navigator, kind: str):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self.kind = kind
        self.worker: CallWorker | None = None
        self.preset_ids: list[int] | None = None
        self.study_widget: StudyWidget | None = None
        titles = {
            "placement": ("摸底测试", "先判断哪些词已经认识。学习计划中的正确项按句子里的用法选择。答错或选「不认识」会进入在学本，也可以手动加入在学本或熟词本。"),
            "learn": ("学习新词", "优先学习还没正式学过、掌握程度低、在你的材料里更常见的词。"),
            "review": ("今日复习", "优先复习在学本中到期的词。答错会缩短间隔，答对会逐渐拉长。"),
        }
        layout = QVBoxLayout(self)
        layout.addWidget(page_header(*titles[kind]))
        self.stack = QStackedWidget()
        self.setup = QWidget()
        self.session_host = QWidget()
        self.session_layout = QVBoxLayout(self.session_host)
        self.report = QWidget()
        self._build_setup()
        self._build_report()
        self.stack.addWidget(self.setup)
        self.stack.addWidget(self.session_host)
        self.stack.addWidget(self.report)
        self.stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.stack, 1)

    def _build_setup(self) -> None:
        layout = QVBoxLayout(self.setup)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(14)

        # 继续上次横幅（仅在存在未完成会话时显示）
        self.resume_card = QFrame()
        self.resume_card.setObjectName("softPanel")
        r_row = QHBoxLayout(self.resume_card)
        r_row.setContentsMargins(16, 12, 16, 12)
        r_row.setSpacing(10)
        self.resume_label = QLabel()
        self.resume_label.setWordWrap(True)
        self.resume_button = QPushButton("继续上次")
        self.resume_button.setObjectName("primary")
        self.resume_button.clicked.connect(self._resume)
        self.abandon_button = QPushButton("放弃上次")
        self.abandon_button.setObjectName("ghostButton")
        self.abandon_button.clicked.connect(self._abandon)
        r_row.addWidget(self.resume_label, 1)
        r_row.addWidget(self.resume_button)
        r_row.addWidget(self.abandon_button)
        self.resume_card.hide()
        layout.addWidget(self.resume_card)

        # 顶部范围与状态主卡片
        scope_card, scope_box = card()
        scope_box.setContentsMargins(20, 16, 20, 16)
        scope_box.setSpacing(10)
        scope_row = QHBoxLayout()
        scope_row.setSpacing(12)
        scope_lbl = QLabel("当前范围")
        scope_lbl.setObjectName("sectionTitle")
        self.document = QComboBox()
        self.document.setMinimumContentsLength(10)
        self.document.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.deck = QComboBox()
        self.deck.setMinimumContentsLength(8)
        self.deck.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        scope_row.addWidget(scope_lbl)
        scope_row.addWidget(self.document, 1)
        scope_row.addWidget(self.deck)
        scope_box.addLayout(scope_row)

        self.due_label = QLabel()
        self.due_label.setWordWrap(True)
        self.due_label.setObjectName("muted")
        scope_box.addWidget(self.due_label)
        layout.addWidget(scope_card)

        # 隐藏但保持同步的 mode combo（兼容所有调用与测试）
        self.mode = QComboBox()
        self._mode_specs = (
            ("card", "单词卡片", "看词回想，按掌握度自评", "read", "#2563EB", "#EFF6FF"),
            ("quiz", "四选一", "快速匹配最贴合的中文释义", "read", "#059669", "#ECFDF5"),
            ("spell", "拼写默写", "看释义与音标拼出英文", "text", "#D97706", "#FFFBEB"),
            ("cloze", "语境填空", "在真实原句里还原目标词", "text", "#4F46E5", "#EEF2FF"),
            ("verify_read", "看拼写验证", "词义级：写入拼写能力账本", "read", "#047857", "#ECFDF5"),
            ("verify_listen", "盲听验证", "先听原声或朗读，不看原文", "listen", "#1D4ED8", "#EFF6FF"),
            ("listen", "听音选义", "听发音快速辨义", "listen", "#0284C7", "#F0F9FF"),
        )
        for key, label, _desc, _icon, _fg, _bg in self._mode_specs:
            self.mode.addItem(label, key)
        self.mode.hide()

        self._mode_tiles: dict[str, ActionTile] = {}
        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)
        self.mode_card, mode_box = card()
        mode_box.setContentsMargins(20, 16, 20, 16)
        mode_box.setSpacing(12)
        mode_box.addWidget(section_title("选择练习方式"))
        self._mode_grid = QGridLayout()
        self._mode_grid.setSpacing(10)
        self._mode_tile_list: list[ActionTile] = []
        for idx, (key, label, desc, icon_kind, fg, bg) in enumerate(self._mode_specs):
            tile = ActionTile(label, desc, icon_kind=icon_kind, accent_fg=fg, accent_bg=bg, checkable=True)
            tile.clicked.connect(lambda _c=False, k=key: self._pick_mode(k))
            self._mode_group.addButton(tile)
            self._mode_tiles[key] = tile
            self._mode_tile_list.append(tile)
        self._mode_cols = 0
        self._relayout_modes(4)
        mode_box.addLayout(self._mode_grid)
        self.mode.currentIndexChanged.connect(self._sync_mode_tiles)
        self.mode_card.setVisible(self.kind != "placement")
        layout.addWidget(self.mode_card)

        # 底部题量胶囊与开始栏
        launch_card, launch_box = card()
        launch_box.setContentsMargins(20, 16, 20, 16)
        launch_box.setSpacing(12)

        count_row = QHBoxLayout()
        count_row.setSpacing(8)
        count_lbl = QLabel("本次题量")
        count_lbl.setObjectName("sectionTitle")
        count_row.addWidget(count_lbl)
        self._count_pills: dict[int, QPushButton] = {}
        self._count_group = QButtonGroup(self)
        self._count_group.setExclusive(False)
        for preset in (10, 20, 30, 50):
            chip = QPushButton(f"{preset}")
            chip.setObjectName("pillChip")
            chip.setCheckable(True)
            chip.setCursor(Qt.PointingHandCursor)
            chip.clicked.connect(lambda _c=False, n=preset: self.count.setValue(n))
            self._count_pills[preset] = chip
            count_row.addWidget(chip)
        self.count = QSpinBox()
        self.count.setRange(1, 200)
        self.count.setSuffix(" 词")
        self.count.setMaximumWidth(104)
        self.count.valueChanged.connect(self._sync_count_pills)
        count_row.addWidget(self.count)
        count_row.addStretch(1)
        launch_box.addLayout(count_row)

        self.pending = QCheckBox("包含待确认的词")
        self.pending.setChecked(True)
        self.mistakes = QCheckBox("只复习错题")
        options_row = QHBoxLayout()
        options_row.setSpacing(12)
        if self.kind == "placement":
            options_row.addWidget(self.pending)
        if self.kind == "review":
            options_row.addWidget(self.mistakes)
        options_row.addStretch(1)

        cta_text = {"review": "开始复习", "learn": "开始新学", "placement": "开始摸底测试"}[self.kind]
        self.start_button = QPushButton(cta_text)
        self.start_button.setObjectName("primary")
        self.start_button.setMinimumWidth(124)
        self.start_button.setMinimumHeight(40)
        self.start_button.setCursor(Qt.PointingHandCursor)
        self.start_button.clicked.connect(self._start)
        options_row.addWidget(self.start_button)
        launch_box.addLayout(options_row)

        self.note = QLabel()
        self.note.setObjectName("muted")
        self.note.setWordWrap(True)
        launch_box.addWidget(self.note)
        layout.addWidget(launch_card)
        layout.addStretch(1)

    def _relayout_modes(self, cols: int) -> None:
        if cols == self._mode_cols:
            return
        self._mode_cols = cols
        while self._mode_grid.count():
            self._mode_grid.takeAt(0)
        for c in range(4):
            self._mode_grid.setColumnStretch(c, 1 if c < cols else 0)
            self._mode_grid.setColumnMinimumWidth(c, 0)
        for idx, tile in enumerate(self._mode_tile_list):
            self._mode_grid.addWidget(tile, idx // cols, idx % cols)
        self._mode_grid.invalidate()
        self.mode_card.updateGeometry()
        self.setup.updateGeometry()
        self.updateGeometry()
        self.adjustSize()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        win_w = self.window().width() if self.window() else self.width()
        self._relayout_modes(4 if win_w >= 1120 else (2 if win_w >= 900 else 1))

    def _pick_mode(self, key: str) -> None:
        idx = self.mode.findData(key)
        if idx >= 0:
            self.mode.setCurrentIndex(idx)

    def _sync_mode_tiles(self) -> None:
        key = self.mode.currentData()
        if key in self._mode_tiles:
            self._mode_tiles[key].setChecked(True)

    def _sync_count_pills(self, value: int) -> None:
        for preset, chip in self._count_pills.items():
            chip.setChecked(preset == value)

    def _build_report(self) -> None:
        layout = QVBoxLayout(self.report)
        self.report_title = QLabel("本次结果")
        self.report_title.setObjectName("pageTitle")
        self.report_body = QLabel()
        self.report_body.setTextFormat(Qt.PlainText)
        self.report_body.setWordWrap(True)
        layout.addWidget(self.report_title)
        layout.addWidget(self.report_body)
        row = QHBoxLayout()
        self.learn_button = QPushButton("学习本次错词")
        self.learn_button.setObjectName("primary")
        self.learn_button.clicked.connect(self._learn_wrong)
        back = QPushButton("返回")
        back.clicked.connect(self._back_to_setup)
        undo = QPushButton("撤销上一题")
        undo.clicked.connect(self._undo_last)
        row.addWidget(self.learn_button)
        row.addWidget(undo)
        row.addWidget(back)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)
        self._learning_ids: list[int] = []
        self._report_session_id: int | None = None

    def on_show(self) -> None:
        win_w = self.window().width() if self.window() else self.width()
        self._relayout_modes(4 if win_w >= 1120 else (2 if win_w >= 900 else 1))
        if self.study_widget is not None:
            return
        self._fill_filters()
        self._show_resume()
        if self.kind == "review":
            data = self.ctx.store.dashboard(self.ctx.settings.integer("daily_new_limit", 20))
            self.due_label.setText(
                f"在学词到期 {data['due_learning']} 个，熟词抽查 {data['due_mastered']} 个。"
                "选择某一份学习计划时，只复习那份文档里到期的词。"
            )
            self.count.setValue(self.ctx.settings.integer("review_limit", 50))
            saved = self.ctx.settings.get("review_mode", "card")
        elif self.kind == "learn":
            data = self.ctx.store.dashboard(self.ctx.settings.integer("daily_new_limit", 20))
            remain = max(0, data["daily_goal"] - data["new_today"])
            hint = f"今日新词目标 {data['daily_goal']} 个，已经学习 {data['new_today']} 个，还剩 {remain} 个。"
            hint += " 选「全部」时学习生词本里的新词；选某一份计划时，只从那份文档里挑。"
            self.due_label.setText(hint)
            self.count.setValue(max(1, remain or data["daily_goal"]))
            saved = self.ctx.settings.get("learn_mode", "card")
        else:
            self.due_label.setText("没有可靠中文释义的单词不会出题，也不会编造选项。")
            self.count.setValue(self.ctx.settings.integer("placement_count", 20))
            saved = "quiz"
        index = self.mode.findData(saved)
        if index >= 0:
            self.mode.setCurrentIndex(index)
        self._sync_mode_tiles()
        self._sync_count_pills(self.count.value())

    def focus_document(self, document_id: int, limit: int | None = None) -> None:
        self.study_widget = None
        self.stack.setCurrentWidget(self.setup)
        self._fill_filters()
        index = self.document.findData(document_id)
        if index < 0:
            document = self.ctx.store.get_document(document_id)
            if document:
                self.document.addItem(document["title"], document["id"])
                index = self.document.findData(document_id)
        if index >= 0:
            self.document.setCurrentIndex(index)
        if limit is not None:
            self.count.setValue(max(1, min(200, int(limit))))
        self._start()

    def start_with_words(self, word_ids: list[int]) -> None:
        self.preset_ids = list(word_ids)
        self._start()

    def start_ability(self, ability: str, document_id: int | None = None) -> None:
        self.study_widget = None
        self.stack.setCurrentWidget(self.setup)
        self._fill_filters()
        if document_id is not None:
            index = self.document.findData(document_id)
            if index < 0:
                document = self.ctx.store.get_document(document_id)
                if document:
                    self.document.addItem(document["title"], document["id"])
                    index = self.document.findData(document_id)
            if index >= 0:
                self.document.setCurrentIndex(index)
        mode_key = "verify_read" if ability == "read" else "verify_listen"
        m_idx = self.mode.findData(mode_key)
        if m_idx >= 0:
            self.mode.setCurrentIndex(m_idx)
        self._start()

    def select_plan(self, plan_id: int | None) -> None:
        if self.study_widget and self.study_widget.session["document_id"] != plan_id:
            self.study_widget.sentence_player.stop()
            self._paused()
        if self.stack.currentWidget() is self.report:
            self._back_to_setup()
        self._restore(self.document, plan_id)

    def _fill_filters(self) -> None:
        current_doc = self.document.currentData()
        current_deck = self.deck.currentData()
        fill_study_plan_combo(self.document, self.ctx.store, current_doc, all_label="全部")
        self.deck.blockSignals(True)
        self.deck.clear()
        self.deck.addItem("全部词库", None)
        decks = self.ctx.store.list_decks()
        custom_decks = [d for d in decks if not d.get("is_default")]
        for deck in decks:
            self.deck.addItem(deck["name"], deck["id"])
        self._restore(self.deck, current_deck)
        self.deck.blockSignals(False)
        self.deck.setVisible(bool(custom_decks))

    def _restore(self, combo: QComboBox, value) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _show_resume(self) -> None:
        kinds: str | tuple[str, ...] = (
            (self.kind, "verify_read", "verify_listen") if self.kind in {"learn", "review"} else self.kind
        )
        active = self.ctx.store.get_active_session(kinds)
        visible = active is not None
        self.resume_card.setVisible(visible)
        self._active_id = active["id"] if active else None
        if active:
            self.resume_label.setText("有一份还没做完的练习，可以继续，也可以放弃后重新开始。已回答的题目已经保存。")

    def _resume(self) -> None:
        if self._active_id:
            self._mount(self._active_id)

    def _abandon(self) -> None:
        if self._active_id:
            StudyService(self.ctx.store, self.ctx.dictionary).abandon(self._active_id)
        self._show_resume()

    def _start(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        mode = self.mode.currentData() if self.kind != "placement" else "quiz"
        limit = self.count.value()
        document_id = self.document.currentData()
        deck_id = self.deck.currentData()
        preset = self.preset_ids
        self.preset_ids = None
        session_kind = self.kind
        if self.kind == "placement":
            payload = {
                "limit": limit,
                "document_id": document_id,
                "deck_id": deck_id,
                "include_pending": self.pending.isChecked(),
            }
        elif mode in {"verify_read", "verify_listen"} and not preset:
            session_kind = mode
            payload = {
                "limit": limit,
                "document_id": document_id,
                "due_only": self.kind == "review" and self.mistakes.isChecked(),
            }
        elif self.kind == "learn":
            payload = {
                "mode": mode,
                "limit": limit,
                "document_id": document_id,
                "deck_id": deck_id,
                "word_ids": preset,
            }
            self.ctx.settings.set("learn_mode", mode)
        else:
            payload = {
                "mode": mode,
                "limit": max(limit, len(preset or [])),
                "deck_id": deck_id,
                "document_id": document_id,
                "mistakes_only": self.mistakes.isChecked() and not preset,
                "word_ids": preset,
            }
            self.ctx.settings.set("review_mode", mode)
        self.start_button.setEnabled(False)
        self.note.setText("正在准备题目…")

        def job(_worker):
            return start_session(
                self.ctx.db_path, self.ctx.dict_path, session_kind, payload, data_dir=self.ctx.data_dir
            )

        self.worker = CallWorker(job, self)
        self.worker.succeeded.connect(self._started)
        self.worker.failed.connect(self._failed)
        self.worker.start()

    def _started(self, result: dict) -> None:
        self.start_button.setEnabled(True)
        self.note.setText(result.get("message") or "")
        if not result.get("session_id"):
            tell(self, result.get("message") or "没有可开始的单词。", "warn")
            return
        self._mount(result["session_id"])

    def _failed(self, message: str) -> None:
        self.start_button.setEnabled(True)
        self.note.setText(message)
        tell(self, message, "error")

    def _mount(self, session_id: int) -> None:
        while self.session_layout.count():
            item = self.session_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.study_widget = StudyWidget(self.ctx, session_id, self)
        self.study_widget.finished.connect(self._finished)
        self.study_widget.paused.connect(self._paused)
        self.session_layout.addWidget(self.study_widget, 1)
        if self.study_widget.done:
            self._finished(StudyService(self.ctx.store, self.ctx.dictionary).report(session_id))
            return
        self.stack.setCurrentWidget(self.session_host)
        if self.study_widget.spell.isVisible():
            self.study_widget.spell.setFocus()
        else:
            self.study_widget.setFocus()

    def _paused(self) -> None:
        self.study_widget = None
        self.stack.setCurrentWidget(self.setup)
        self._show_resume()

    def _finished(self, report: dict) -> None:
        self.study_widget = None
        self._report_session_id = report["session"]["id"]
        self._learning_ids = report.get("learning_ids") or []
        lines = [
            f"题目 {report['total']} 道",
            f"正确 {report['correct']}，错误 {report['wrong']}，不认识 {report['unknown']}，跳过 {report['skip']}",
            f"正确率 {report['accuracy']}%（按实际作答计算）",
            f"标记已掌握 {report['mastered']}，待巩固 {len(self._learning_ids)}",
        ]
        if report.get("studying"):
            lines.append(f"直接加入在学本 {report['studying']} 个")
        preview = report["review_preview"]
        if preview:
            labels = {"wrong": "答错", "unknown": "不认识", OUTCOME_FAIL: "答错", OUTCOME_ASSISTED: "借助提示"}
            heading = "本次待巩固"
            if len(preview) < len(self._learning_ids):
                heading += f"（显示前 {len(preview)} 题）"
            lines.append("")
            lines.append(heading)
            for item in preview:
                lines.append(f"· {item['lemma']}  {item['gloss']}  （{labels[item['result']]}）")
        self.report_body.setText("\n".join(lines))
        self.learn_button.setVisible(self.kind == "placement" and bool(self._learning_ids))
        self.stack.setCurrentWidget(self.report)

    def _undo_last(self) -> None:
        if self._report_session_id is None:
            return
        result = StudyService(self.ctx.store, self.ctx.dictionary).undo_last(self._report_session_id)
        if not result:
            tell(self, "这场练习没有可撤销的作答，或该词已有更新的学习记录。", "warn")
            return
        self._mount(self._report_session_id)

    def _learn_wrong(self) -> None:
        if self._learning_ids:
            self.navigator.open_learn_words(self._learning_ids)

    def _back_to_setup(self) -> None:
        self.stack.setCurrentWidget(self.setup)
        self.on_show()

    def reset_after_restore(self) -> None:
        # 已暂停或完成的页面也可能保留旧题目和已关闭的数据库连接。
        for widget in self.session_host.findChildren(StudyWidget):
            widget.sentence_player.stop()
            self.session_layout.removeWidget(widget)
            widget.deleteLater()
        self.study_widget = None
        self._report_session_id = None
        self._learning_ids = []
        self.preset_ids = None
        self.document.setCurrentIndex(0)
        self.deck.setCurrentIndex(0)
        self._back_to_setup()

    def shutdown(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.wait(1500)
