"""学习计划工作台：左栏计划清单 + 右栏进度环与行动中心 + 计划词表钻取视图。"""

from __future__ import annotations

import json
from contextlib import closing
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QBoxLayout,
    QButtonGroup,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from wordflow.ai import (
    AI_CONNECT_ERROR_MESSAGE,
    AIError,
    configured_client,
    has_configured_api_key,
    material_client_from_settings,
)
from wordflow.plan_optimizer import optimize_plan_words
from wordflow.builtin_plans import BUILTIN_BASIC850_FINGERPRINT, ensure_default_basic850_plan
from wordflow.constants import (
    ABILITY_LISTEN,
    ABILITY_READ,
    ABILITY_SPEAK,
    AUDIO_SOURCE_LABELS,
    ENTRY_AUDIO_DIALOGUE,
    ENTRY_KIND_LABELS,
    MP3_GRANULARITIES,
    MP3_GRANULARITY_LABELS,
    MP3_GRANULARITY_SENTENCE,
)
from wordflow.materials import active_clip_dir, material_folder, resegment_plan_audio, sentence_rows
from wordflow.store import Store
from wordflow.sync_audio import audio_key, sync_plan_audio
from wordflow.talk_clips import SegmentationConfig
from wordflow.ui.badges import PillBadgeDelegate
from wordflow.ui.common import card, fill_study_plan_combo, format_phonetic, page_header, section_title, status_text, tell
from wordflow.ui.dialogs import SenseConfirmDialog, WordDialog
from wordflow.ui.widgets import VERIFIED_SENSE_HELP, ActionTile, CircularProgressRing, MetricPill, PlanItemCard
from wordflow.ui.workers import CallWorker


def _ability_brief(abilities: dict) -> str:
    r = "拼✓" if abilities.get(ABILITY_READ, {}).get("verified") else "拼·"
    l_ab = abilities.get(ABILITY_LISTEN, {})
    if l_ab.get("verified"):
        src = AUDIO_SOURCE_LABELS.get(l_ab.get("last_audio_source"), "")
        l = f"听✓({src})" if src else "听✓"
    else:
        l = "听·"
    s_ab = abilities.get(ABILITY_SPEAK, {})
    if s_ab.get("verified"):
        s = f"说✓({s_ab.get('independent_count', 1)})"
    elif s_ab.get("prompted_count"):
        s = f"提({s_ab['prompted_count']})"
    else:
        s = "说·"
    return f"{r} {l} {s}"


def _is_builtin_basic850(doc: dict | None) -> bool:
    return bool(doc and (doc.get("fingerprint") == BUILTIN_BASIC850_FINGERPRINT or doc.get("kind") == "builtin_plan"))


def _plan_tag_label(doc: dict, material: dict | None) -> str:
    if _is_builtin_basic850(doc):
        return "默认850词"
    if material:
        ek = material.get("entry_kind") or ""
        if ek == "video_talk":
            return "MP4演讲"
        if ek == "audio_dialogue":
            return "MP3对话"
        if ek == "screenshot_vocab" or material.get("material_kind") == "image":
            return "截图提词"
        return "音视频"
    return "文本计划"


class PlanWordModel(QAbstractTableModel):
    HEADERS = ["单词", "音标", "释义", "词频", "状态"]

    def __init__(self):
        super().__init__()
        self.rows: list[dict] = []

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self.rows = list(rows)
        self.endResetModel()

    def rowCount(self, parent=None) -> int:
        return len(self.rows)

    def columnCount(self, parent=None) -> int:
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        row = self.rows[index.row()]
        gloss_display = row.get("senses_summary") or row.get("gloss") or "待补充"
        gloss_value = (row.get("senses_tooltip") or gloss_display) if role == Qt.ToolTipRole else gloss_display
        values = [
            row["lemma"],
            format_phonetic(row.get("phonetic")),
            gloss_value,
            str(row.get("frequency") or 0),
            status_text(row.get("status")),
        ]
        return values[index.column()]


class PlanSenseModel(QAbstractTableModel):
    """计划词本的词义级视图：展示本计划用到的词义及其引用的全局三能力进度。"""

    HEADERS = ["单词", "词性/用法", "中文辅助", "本计划频次", "全局三能力", "原句"]

    def __init__(self):
        super().__init__()
        self.rows: list[dict] = []

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self.rows = list(rows)
        self.endResetModel()

    def rowCount(self, parent=None) -> int:
        return len(self.rows)

    def columnCount(self, parent=None) -> int:
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        row = self.rows[index.row()]
        if row.get("_pending_occurrence"):
            values = [
                row["surface"],
                "待确认词义",
                row.get("match_evidence") or "缺少语境或存在多义",
                "1",
                "待确认",
                row.get("sentence") or "",
            ]
            return values[index.column()]
        pos = f"{row['pos']}. " if row.get("pos") else ""
        usage = pos + (row.get("usage_en") or row.get("gloss_zh") or "待补充")
        values = [
            row["lemma"],
            usage,
            row.get("gloss_zh") or "待补充",
            str(row.get("frequency") or 1),
            _ability_brief(row.get("abilities") or {}),
            row.get("sample_sentence") or "",
        ]
        return values[index.column()]


class PlanPicker(QComboBox):
    """选择具体的一份计划。自动填充列表时不改变用户的学习范围。"""

    def __init__(self, navigator):
        super().__init__()
        self.setAccessibleName("当前学习计划")
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)
        self.currentTextChanged.connect(self.setToolTip)
        self.activated.connect(lambda: navigator.set_active_plan(self.currentData()))

    def refresh(self, store, document_id: int | None) -> None:
        fill_study_plan_combo(self, store, document_id, all_label="暂无学习计划")
        if self.count() > 1:
            self.blockSignals(True)
            self.removeItem(0)
            self.blockSignals(False)
        self.setEnabled(self.currentData() is not None)
        self.setToolTip(self.currentText())


class PlanWordsPage(QWidget):
    """计划词典：按所选学习计划查看其中出现的全部单词及词义级三能力进度。"""

    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self._all_words: list[dict] = []
        self._ai_worker: CallWorker | None = None
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.setSpacing(8)
        self.title_label = QLabel("计划单词")
        self.title_label.setObjectName("pageTitle")
        plan_lbl = QLabel("学习计划")
        plan_lbl.setObjectName("muted")
        self.plan = PlanPicker(navigator)
        self.plan.setMinimumContentsLength(14)
        self.plan.setMinimumWidth(210)
        self.plan.setMaximumWidth(380)
        self.plan.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        plan_lbl.setBuddy(self.plan)
        self.plan.currentIndexChanged.connect(self._reload)
        self.ai_optimize_button = QPushButton("AI 一键优化")
        self.ai_optimize_button.setObjectName("secondary")
        self.ai_optimize_button.setCursor(Qt.PointingHandCursor)
        self.ai_optimize_button.clicked.connect(self._start_ai_optimize)
        self.ai_cancel_button = QPushButton("停止")
        self.ai_cancel_button.setObjectName("ghostButton")
        self.ai_cancel_button.setCursor(Qt.PointingHandCursor)
        self.ai_cancel_button.clicked.connect(self._cancel_ai_optimize)
        self.ai_cancel_button.hide()
        top.addWidget(self.title_label)
        top.addStretch(1)
        top.addWidget(plan_lbl)
        top.addWidget(self.plan, 1)
        top.addWidget(self.ai_optimize_button)
        top.addWidget(self.ai_cancel_button)
        layout.addLayout(top)

        self.ai_status = QLabel()
        self.ai_status.setObjectName("banner")
        self.ai_status.setWordWrap(True)
        self.ai_status.hide()
        layout.addWidget(self.ai_status)

        # 分段胶囊筛选条 + 搜索框
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(8)
        self.view_filter = QComboBox()
        self.view_filter.setAccessibleName("计划单词筛选")
        self._filter_specs = (
            ("all_words", "全部单词"),
            ("to_learn", "本计划待学"),
            ("verified", "本计划熟词"),
            ("needs_confirmation", "待确认词义"),
        )
        self._filter_group = QButtonGroup(self)
        self._filter_group.setExclusive(True)
        self._filter_chips: dict[str, QPushButton] = {}
        for key, label in self._filter_specs:
            self.view_filter.addItem(label, key)
            chip = QPushButton(label)
            chip.setObjectName("pillChip")
            chip.setCheckable(True)
            chip.setCursor(Qt.PointingHandCursor)
            chip.clicked.connect(lambda _c=False, mode=key: self.set_filter_mode(mode))
            self._filter_group.addButton(chip)
            self._filter_chips[key] = chip
            filter_bar.addWidget(chip)
        self._filter_chips["all_words"].setChecked(True)
        self.view_filter.currentIndexChanged.connect(self._apply_filter)
        self.view_filter.hide()
        filter_bar.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索本计划单词或释义…")
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(230)
        self.search.textChanged.connect(lambda _t: self._apply_filter())
        filter_bar.addWidget(self.search)
        self.confirm_button = QPushButton("确认选中词义")
        self.confirm_button.setObjectName("primary")
        self.confirm_button.clicked.connect(self._confirm_selected)
        self.confirm_button.hide()
        filter_bar.addWidget(self.confirm_button)
        layout.addLayout(filter_bar)

        self.sense_summary = QLabel()
        self.sense_summary.setWordWrap(True)
        self.sense_summary.setObjectName("muted")
        layout.addWidget(self.sense_summary)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setObjectName("muted")
        layout.addWidget(self.summary)

        self.model = PlanWordModel()
        self.sense_model = PlanSenseModel()
        self.view = QTableView()
        self.view.setAccessibleName("计划词表")
        self._single_pill = PillBadgeDelegate(self.view, multi_token=False)
        self._multi_pill = PillBadgeDelegate(self.view, multi_token=True)
        self.view.setModel(self.model)
        self.view.setSelectionBehavior(QTableView.SelectRows)
        self.view.setAlternatingRowColors(True)
        self.view.setShowGrid(False)
        self.view.doubleClicked.connect(self._open_row)
        self.view.verticalHeader().setVisible(False)
        self.view.verticalHeader().setDefaultSectionSize(42)
        self.view.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.view.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for column, width in ((0, 132), (1, 108), (3, 64), (4, 96)):
            self.view.setColumnWidth(column, width)
        self.view.setItemDelegateForColumn(4, self._single_pill)
        self.view.setMinimumHeight(180)
        layout.addWidget(self.view, 1)
        self._book: dict | None = None
        self._refresh_ai_button_state()

    def set_filter_mode(self, mode: str) -> None:
        idx = self.view_filter.findData(mode)
        if idx >= 0:
            self.view_filter.setCurrentIndex(idx)

    def on_show(self) -> None:
        self.select_plan(self.navigator.active_plan_id() or self.plan.currentData())

    def select_plan(self, document_id: int | None) -> None:
        self.plan.refresh(self.ctx.store, document_id)
        self._reload()

    def _reload(self) -> None:
        plan_id = self.plan.currentData()
        if plan_id and not self.ctx.store.document_segments(plan_id):
            from wordflow.importer import Importer

            Importer(self.ctx.store, self.ctx.dictionary, self.ctx.settings.extract_options()).ensure_document_occurrences(
                plan_id
            )
        rows = self.ctx.store.document_words(plan_id) if plan_id else []
        rows.sort(key=lambda row: (row["status"] == "mastered", -row["frequency"], row["lemma"]))
        self._all_words = rows
        self.model.set_rows(rows)
        self._book = self.ctx.store.plan_sense_book(plan_id) if plan_id else None
        if self._book:
            c = self._book["counts"]
            self._filter_chips["all_words"].setText(f"全部单词 ({len(rows)})")
            self._filter_chips["to_learn"].setText(f"本计划待学 ({c['to_learn_senses']})")
            self._filter_chips["verified"].setText(f"本计划熟词 ({c['verified_senses']})")
            self._filter_chips["needs_confirmation"].setText(f"待确认 ({c['needs_confirmation']})")
            self.sense_summary.setText(
                f"共享全局进度：已验证 {c['verified_senses']} 义 · 待学 {c['to_learn_senses']} 义 · "
                f"待确认 {c['needs_confirmation']} 处（共 {c['total_occurrences']} 次出现）"
            )
        else:
            self.sense_summary.clear()
        self._apply_filter()
        self._refresh_ai_button_state()

    def _refresh_ai_button_state(self) -> None:
        running = bool(self._ai_worker and self._ai_worker.isRunning())
        has_key = has_configured_api_key(self.ctx.settings)
        plan_id = self.plan.currentData()
        doc = self.ctx.store.get_document(int(plan_id)) if plan_id else None
        is_builtin = _is_builtin_basic850(doc)
        has_words = bool(plan_id and self._all_words)
        self.ai_optimize_button.setEnabled((not running) and (not is_builtin) and has_key and has_words)
        self.ai_cancel_button.setVisible(running)
        self.plan.setEnabled((not running) and (plan_id is not None))
        if running:
            self.ai_optimize_button.setText("优化中…")
            self.ai_optimize_button.setToolTip("正在调用已配置的 AI 模型优化当前计划的单词释义和音标…")
        else:
            self.ai_optimize_button.setText("AI 一键优化")
            if is_builtin:
                self.ai_optimize_button.setToolTip("「常用英语850词」为内置默认计划，不支持 AI 一键优化。")
            elif not has_key:
                self.ai_optimize_button.setToolTip("未配置 API Key：请先在「AI助教 → 模型接入」填写模型与 API Key。")
            elif not has_words:
                self.ai_optimize_button.setToolTip("当前学习计划暂无可优化的单词。")
            else:
                self.ai_optimize_button.setToolTip("使用已配置的 AI 模型补全缺失音标并补充常见多义词释义。")

    def _start_ai_optimize(self) -> None:
        if self._ai_worker and self._ai_worker.isRunning():
            return
        plan_id = self.plan.currentData()
        if not plan_id:
            tell(self, "请先选择一份学习计划。", "warn")
            return
        if _is_builtin_basic850(self.ctx.store.get_document(int(plan_id))):
            self._refresh_ai_button_state()
            tell(self, "「常用英语850词」为内置默认计划，不支持 AI 一键优化。", "warn")
            return
        if not has_configured_api_key(self.ctx.settings):
            self._refresh_ai_button_state()
            tell(self, "请先在「AI助教 → 模型接入」配置 API Key。", "warn")
            return
        try:
            configured_client(self.ctx.settings)
        except AIError as exc:
            self._refresh_ai_button_state()
            tell(self, str(exc), "warn")
            return

        self.ai_status.setText("正在连接大模型，准备优化当前计划的单词释义和音标…")
        self.ai_status.show()

        def job(worker):
            from wordflow.settings import Settings
            from wordflow.store import Store

            store = Store(Path(self.ctx.db_path))
            try:
                client = configured_client(Settings(store))
                return optimize_plan_words(
                    store,
                    int(plan_id),
                    client,
                    progress=lambda done, total, msg: worker.progress.emit(done, total, msg),
                    cancelled=worker.cancelled,
                )
            finally:
                store.close()

        self._ai_worker = CallWorker(job, self)
        self._ai_worker.progress.connect(self._on_ai_progress)
        self._ai_worker.succeeded.connect(self._on_ai_done)
        self._ai_worker.failed.connect(self._on_ai_failed)
        self._ai_worker.finished.connect(self._on_ai_finished)
        self._ai_worker.start()
        self._refresh_ai_button_state()

    def _on_ai_finished(self) -> None:
        worker = self._ai_worker
        if worker is not None and not worker.isRunning():
            self._ai_worker = None
        self._refresh_ai_button_state()

    def _cancel_ai_optimize(self) -> None:
        if self._ai_worker and self._ai_worker.isRunning():
            self._ai_worker.cancel()
            self.ai_status.setText("正在停止优化，已完成批次的词典修改会保留…")
            self.ai_status.show()

    def _on_ai_progress(self, _done: int, _total: int, message: str) -> None:
        if message:
            self.ai_status.setText(message)
            self.ai_status.show()

    def _on_ai_done(self, result: dict) -> None:
        self._reload()
        prefix = "已停止 AI 优化" if result.get("cancelled") else "AI 一键优化完成"
        summary = (
            f"{prefix}：处理 {result.get('processed_words', 0)} 个单词，"
            f"补全音标 {result.get('phonetics_added', 0)} 个，"
            f"新增/补充多义释义 {result.get('senses_added', 0)} 条。"
        )
        self.ai_status.setText(summary)
        self.ai_status.show()
        tell(self, summary)

    def _on_ai_failed(self, message: str) -> None:
        self._reload()
        text = message if AI_CONNECT_ERROR_MESSAGE in (message or "") else AI_CONNECT_ERROR_MESSAGE
        self.ai_status.setText(text)
        self.ai_status.show()
        tell(self, text, "warn")

    def shutdown(self) -> None:
        if self._ai_worker and self._ai_worker.isRunning():
            self._ai_worker.cancel()
            self._ai_worker.wait(1500)

    def _apply_filter(self) -> None:
        plan_id = self.plan.currentData()
        mode = self.view_filter.currentData() or "all_words"
        query = self.search.text().strip().lower()
        if mode in self._filter_chips:
            self._filter_chips[mode].setChecked(True)
        if mode == "all_words" or not self._book:
            rows = self._all_words
            if query:
                rows = [
                    r for r in rows
                    if query in (r.get("lemma") or "").lower()
                    or query in (r.get("gloss") or "").lower()
                    or query in (r.get("senses_summary") or "").lower()
                ]
            self.model.set_rows(rows)
            self.view.setModel(self.model)
            self.view.setItemDelegateForColumn(4, self._single_pill)
            self.view.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
            for column, width in ((0, 132), (1, 108), (3, 64), (4, 96)):
                self.view.setColumnWidth(column, width)
            self.view.setVisible(bool(rows))
            self.confirm_button.hide()
            if rows:
                self.summary.setText(f"共 {len(rows)} 个单词。未掌握排在前面，双击可查看音标、释义与例句。")
            elif plan_id and query:
                self.summary.setText(f"没有匹配「{self.search.text().strip()}」的单词。")
            elif plan_id:
                self.summary.setText("这份计划还没有收录单词。")
            else:
                self.summary.setText("还没有学习计划。可以在「学习计划」导入素材或启用默认 850 词。")
            return

        if mode == "to_learn":
            items = self._book["to_learn"]
        elif mode == "verified":
            items = self._book["verified"]
        else:
            items = [{**occ, "_pending_occurrence": True} for occ in self._book["needs_confirmation"]]
        if query:
            items = [
                it for it in items
                if query in (it.get("lemma") or it.get("surface") or "").lower()
                or query in (it.get("gloss_zh") or "").lower()
                or query in (it.get("usage_en") or "").lower()
                or query in (it.get("sample_sentence") or it.get("sentence") or "").lower()
            ]
        self.sense_model.set_rows(items)
        self.view.setModel(self.sense_model)
        self.view.setItemDelegateForColumn(4, self._multi_pill)
        self.view.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        for column, width in ((0, 108), (1, 132), (2, 126), (3, 88), (4, 212)):
            self.view.setColumnWidth(column, width)
        self.view.setVisible(bool(items))
        self.confirm_button.setVisible(mode == "needs_confirmation" and bool(items))
        if items:
            self.summary.setText(f"当前筛选共 {len(items)} 项，双击可确认或修改词义。")
        else:
            self.summary.setText("当前筛选下没有条目。")

    def _open_row(self, index) -> None:
        if not index.isValid():
            return
        if self.view.model() is self.sense_model:
            row = self.sense_model.rows[index.row()]
            if row.get("_pending_occurrence"):
                if SenseConfirmDialog(self.ctx, int(row["id"]), self).exec():
                    self._reload()
                return
            occs = row.get("occurrences") or []
            if occs and SenseConfirmDialog(self.ctx, int(occs[0]["id"]), self).exec():
                self._reload()
            return
        if WordDialog(self.ctx, self.model.rows[index.row()]["id"], self).exec():
            self._reload()

    def _confirm_selected(self) -> None:
        selected = self.view.selectionModel().selectedRows()
        if not selected or self.view.model() is not self.sense_model:
            tell(self, "请先选中一条待确认词义。", "warn")
            return
        row = self.sense_model.rows[selected[0].row()]
        occ_id = row["id"] if row.get("_pending_occurrence") else (row.get("occurrences") or [{}])[0].get("id")
        if occ_id and SenseConfirmDialog(self.ctx, int(occ_id), self).exec():
            self._reload()


class PlanPage(QWidget):
    """启动默认页：左栏可视化计划列表 + 右栏进度环、快捷行动与材料控制。"""

    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self._reseg_worker: CallWorker | None = None
        self._audio_worker: CallWorker | None = None
        self._audio_message: tuple[int, str] | None = None
        self._smart_action_kind = "placement"

        # 隐藏同步的 PlanPicker，保持与外部脚本和测试的 API 兼容
        self.plan = PlanPicker(navigator)
        self.plan.hide()
        self.plan.currentIndexChanged.connect(self._reload)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        self._split = QBoxLayout(QBoxLayout.LeftToRight)
        self._split.setSpacing(18)

        # ---- 左侧计划清单栏 ----
        self.rail = QFrame()
        self.rail.setObjectName("card")
        self.rail.setMinimumWidth(256)
        self.rail.setMaximumWidth(280)
        rail_box = QVBoxLayout(self.rail)
        rail_box.setContentsMargins(14, 14, 14, 14)
        rail_box.setSpacing(10)

        rail_head = QHBoxLayout()
        rail_head.addWidget(section_title("我的计划"), 1)
        self.import_button = QPushButton("+ 导入")
        self.import_button.setObjectName("secondary")
        self.import_button.setCursor(Qt.PointingHandCursor)
        self.import_button.clicked.connect(lambda: self.navigator.go("import"))
        rail_head.addWidget(self.import_button)
        rail_box.addLayout(rail_head)

        self._plan_list_host = QWidget()
        self._plan_list_layout = QVBoxLayout(self._plan_list_host)
        self._plan_list_layout.setContentsMargins(0, 0, 0, 0)
        self._plan_list_layout.setSpacing(8)
        self._plan_list_layout.addStretch(1)

        rail_scroll = QScrollArea()
        rail_scroll.setWidgetResizable(True)
        rail_scroll.setFrameShape(QFrame.NoFrame)
        rail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rail_scroll.setWidget(self._plan_list_host)
        rail_box.addWidget(rail_scroll, 1)

        # 条件兼容入口：仅当库中存在未入计划的旧文章/旧文档时显示
        self.unplanned_box = QFrame()
        self.unplanned_box.setObjectName("softPanel")
        up_layout = QVBoxLayout(self.unplanned_box)
        up_layout.setContentsMargins(10, 8, 10, 8)
        up_layout.setSpacing(6)
        self.unplanned_label = QLabel()
        self.unplanned_label.setObjectName("tileSubtitle")
        self.unplanned_label.setWordWrap(True)
        self.unplanned_btn = QPushButton("查看或加入计划")
        self.unplanned_btn.setObjectName("ghostButton")
        self.unplanned_btn.clicked.connect(self._manage_unplanned_docs)
        up_layout.addWidget(self.unplanned_label)
        up_layout.addWidget(self.unplanned_btn)
        self.unplanned_box.hide()
        rail_box.addWidget(self.unplanned_box)

        self._split.addWidget(self.rail, 0)

        # ---- 右侧计划详情指挥台 ----
        self.detail_host = QWidget()
        detail = QVBoxLayout(self.detail_host)
        detail.setContentsMargins(0, 0, 0, 0)
        detail.setSpacing(14)

        # 1) Hero 主视区卡片
        self.hero_card = QFrame()
        self.hero_card.setObjectName("hero")
        shadow = QGraphicsDropShadowEffect(self.hero_card)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(15, 23, 42, 16))
        self.hero_card.setGraphicsEffect(shadow)
        hero_box = QVBoxLayout(self.hero_card)
        hero_box.setContentsMargins(18, 16, 18, 16)
        hero_box.setSpacing(14)

        hero_top = QHBoxLayout()
        hero_top.setSpacing(10)
        self.hero_title = QLabel("学习计划")
        self.hero_title.setObjectName("pageTitle")
        self.hero_title.setWordWrap(True)
        self.hero_tag = QLabel()
        self.hero_tag.setObjectName("planTag")
        hero_top.addWidget(self.hero_title, 1)
        hero_top.addWidget(self.hero_tag)
        self.rename = QPushButton("重命名")
        self.rename.setObjectName("ghostButton")
        self.rename.clicked.connect(self._rename)
        self.remove = QPushButton("移出计划")
        self.remove.setObjectName("dangerGhost")
        self.remove.clicked.connect(self._remove)
        hero_top.addWidget(self.rename)
        hero_top.addWidget(self.remove)
        hero_box.addLayout(hero_top)

        self._hero_mid = QBoxLayout(QBoxLayout.LeftToRight)
        self._hero_mid.setSpacing(14)

        left_info = QVBoxLayout()
        left_info.setSpacing(12)
        self.progress_label = QLabel()
        self.progress_label.setWordWrap(True)
        self.progress_label.setObjectName("muted")
        self.sense_progress_label = QLabel()
        self.sense_progress_label.setWordWrap(True)
        self.sense_progress_label.setObjectName("muted")
        self.sense_progress_label.hide()
        left_info.addWidget(self.progress_label)

        pills = QHBoxLayout()
        pills.setSpacing(10)
        self.pill_due = MetricPill("今日待复习", "0", tone="blue")
        self.pill_verified = MetricPill(
            "全局已验证词义",
            tone="green",
            help_text="斜杠左边是本计划已验证的词义数，右边是本计划已匹配的词义总数。\n\n" + VERIFIED_SENSE_HELP,
        )
        self.pill_pending = MetricPill("待确认词义", "0", tone="violet")
        pills.addWidget(self.pill_due, 1)
        pills.addWidget(self.pill_verified, 1)
        pills.addWidget(self.pill_pending, 1)
        left_info.addLayout(pills)

        cta_row = QHBoxLayout()
        cta_row.setSpacing(10)
        self.primary_cta = QPushButton("开始学习")
        self.primary_cta.setObjectName("primary")
        self.primary_cta.setMinimumHeight(40)
        self.primary_cta.setCursor(Qt.PointingHandCursor)
        self.primary_cta.clicked.connect(self._run_smart_cta)
        self.words = QPushButton("查看计划全部单词")
        self.words.setObjectName("secondary")
        self.words.setMinimumHeight(40)
        self.words.setCursor(Qt.PointingHandCursor)
        self.words.clicked.connect(lambda: self.navigator.open_plan_words(self.plan.currentData(), filter_mode="all_words"))
        self.read = QPushButton("阅读原文")
        self.read.setMinimumHeight(40)
        self.read.setCursor(Qt.PointingHandCursor)
        self.read.clicked.connect(self._read)
        cta_row.addWidget(self.primary_cta)
        cta_row.addWidget(self.words)
        cta_row.addWidget(self.read)
        cta_row.addStretch(1)
        left_info.addLayout(cta_row)

        self.ring = CircularProgressRing(size=96)
        self.bar = QProgressBar()
        self.bar.hide()

        self._hero_mid.addLayout(left_info, 1)
        self._hero_mid.addWidget(self.ring, 0, Qt.AlignVCenter)
        hero_box.addLayout(self._hero_mid)
        detail.addWidget(self.hero_card)

        # 2) 三能力专项快捷卡片区
        self.practice_card, pbox = card()
        pbox.setSpacing(12)
        pbox.addWidget(section_title("专项验证与陪练"))
        self._tiles_box = QBoxLayout(QBoxLayout.LeftToRight)
        self._tiles_box.setSpacing(10)
        t_read = ActionTile("看拼写验证", "根据拼写核对本计划词义", icon_kind="read", accent_fg="#047857", accent_bg="#ECFDF5")
        t_read.clicked.connect(lambda: self._verify(ABILITY_READ))
        t_listen = ActionTile("盲听验证", "先听原声或朗读，不看原文", icon_kind="listen", accent_fg="#1D4ED8", accent_bg="#EFF6FF")
        t_listen.clicked.connect(lambda: self._verify(ABILITY_LISTEN))
        t_speak = ActionTile("口语陪练包", "带入目标词生成语音陪练包", icon_kind="speak", accent_fg="#6D28D9", accent_bg="#F5F3FF")
        t_speak.clicked.connect(self._coach_lesson)
        self._tiles_box.addWidget(t_read, 1)
        self._tiles_box.addWidget(t_listen, 1)
        self._tiles_box.addWidget(t_speak, 1)
        pbox.addLayout(self._tiles_box)

        # 快捷传统词头入口（轻量行）
        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        quick_lbl = QLabel("快捷练习：")
        quick_lbl.setObjectName("muted")
        quick_row.addWidget(quick_lbl)
        for label, slot in (("摸底未测词", self._place), ("学习新词", self._learn), ("复习到期词", self._review)):
            btn = QPushButton(label)
            btn.setObjectName("ghostButton")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(slot)
            quick_row.addWidget(btn)
        quick_row.addStretch(1)
        pbox.addLayout(quick_row)
        detail.addWidget(self.practice_card)

        # 3) 条件显示的材料管理卡（仅音视频/截图素材显示；850词计划零噪音！）
        self.material_card, mbox = card()
        mbox.setSpacing(10)
        mhead = QHBoxLayout()
        mhead.addWidget(section_title("原声与素材工具"), 1)
        self.repair = QPushButton("补齐素材")
        self.repair.setObjectName("secondary")
        self.repair.clicked.connect(self._resume)
        self.exports = QPushButton("文稿目录")
        self.exports.setObjectName("ghostButton")
        self.exports.clicked.connect(self._open_exports)
        mhead.addWidget(self.repair)
        mhead.addWidget(self.exports)
        mbox.addLayout(mhead)

        self.material_status = QLabel()
        self.material_status.setWordWrap(True)
        self.material_status.setObjectName("muted")
        mbox.addWidget(self.material_status)

        self.audio_sync_controls = QWidget()
        audio_layout = QVBoxLayout(self.audio_sync_controls)
        audio_layout.setContentsMargins(0, 0, 0, 0)
        audio_row = QHBoxLayout()
        self.upload_audio = QPushButton("上传逐句原声")
        self.download_audio = QPushButton("下载逐句原声")
        for button, upload in ((self.upload_audio, True), (self.download_audio, False)):
            button.setObjectName("secondary")
            button.clicked.connect(lambda _checked=False, direction=upload: self._sync_audio(direction))
            audio_row.addWidget(button)
        audio_row.addStretch(1)
        audio_layout.addLayout(audio_row)
        self.audio_sync_status = QLabel()
        self.audio_sync_status.setWordWrap(True)
        self.audio_sync_status.setObjectName("muted")
        audio_layout.addWidget(self.audio_sync_status)
        mbox.addWidget(self.audio_sync_controls)

        self.granularity_row = QFrame()
        self.granularity_row.setObjectName("softPanel")
        gran_layout = QHBoxLayout(self.granularity_row)
        gran_layout.setContentsMargins(12, 8, 12, 8)
        gran_layout.setSpacing(10)
        gran_layout.addWidget(QLabel("MP3 切句粒度"))
        self.granularity = QComboBox()
        for key in MP3_GRANULARITIES:
            self.granularity.addItem(MP3_GRANULARITY_LABELS[key], key)
        self.resegment_button = QPushButton("按新粒度重切原声")
        self.resegment_button.setObjectName("secondary")
        self.resegment_button.clicked.connect(self._resegment)
        gran_layout.addWidget(self.granularity, 1)
        gran_layout.addWidget(self.resegment_button)
        self.granularity_row.hide()
        mbox.addWidget(self.granularity_row)
        detail.addWidget(self.material_card)

        # 4) 空状态引导卡（当所有计划都被移出时）
        self.empty_card, ebox = card()
        ebox.setContentsMargins(28, 28, 28, 28)
        ebox.setSpacing(12)
        self.empty = QLabel("还没有学习计划。你可以导入 MP4 演讲、MP3 对话、截图，或启用默认「常用英语850词」。")
        self.empty.setWordWrap(True)
        ebox.addWidget(self.empty)
        erow = QHBoxLayout()
        e_imp = QPushButton("导入新素材")
        e_imp.setObjectName("primary")
        e_imp.clicked.connect(lambda: self.navigator.go("import"))
        self.restore_850_btn = QPushButton("加载「常用英语850词」默认计划")
        self.restore_850_btn.setObjectName("secondary")
        self.restore_850_btn.clicked.connect(self._restore_default_850)
        erow.addWidget(e_imp)
        erow.addWidget(self.restore_850_btn)
        erow.addStretch(1)
        ebox.addLayout(erow)
        detail.addWidget(self.empty_card)

        detail.addStretch(1)
        self._split.addWidget(self.detail_host, 1)
        root.addLayout(self._split, 1)

    def _apply_responsive(self) -> None:
        win_w = self.window().width() if self.window() else self.width()
        wide = win_w >= 1020
        self._split.setDirection(QBoxLayout.LeftToRight if wide else QBoxLayout.TopToBottom)
        self._tiles_box.setDirection(QBoxLayout.LeftToRight if win_w >= 960 else QBoxLayout.TopToBottom)
        self._hero_mid.setDirection(QBoxLayout.LeftToRight if win_w >= 900 else QBoxLayout.TopToBottom)
        self.ring.setVisible(win_w >= 900)
        if wide:
            self.rail.setMinimumWidth(256)
            self.rail.setMaximumWidth(280)
            self.rail.setMaximumHeight(16777215)
        else:
            self.rail.setMinimumWidth(0)
            self.rail.setMaximumWidth(16777215)
            self.rail.setMaximumHeight(210)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_responsive()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._apply_responsive()

    def on_show(self) -> None:
        self._apply_responsive()
        self.select_plan(self.navigator.active_plan_id() or self.plan.currentData())

    def select_plan(self, document_id: int | None) -> None:
        self.plan.refresh(self.ctx.store, document_id)
        self._rebuild_rail()
        self._reload()

    def _rebuild_rail(self) -> None:
        while self._plan_list_layout.count() > 1:
            item = self._plan_list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        plans = self.ctx.store.list_study_plans()
        selected_id = self.plan.currentData()
        group = QButtonGroup(self)
        group.setExclusive(True)
        for doc in plans:
            doc_id = int(doc["id"])
            counts = self.ctx.store.status_counts(doc_id)
            total = max(counts["total"], 1)
            mastered = counts["mastered"]
            ratio = mastered / total if counts["total"] else 0.0
            mat = self.ctx.store.get_material(doc_id)
            tag = _plan_tag_label(doc, mat)
            item_card = PlanItemCard(
                doc_id,
                doc["title"],
                tag,
                f"已掌握 {mastered} / {counts['total']} 词",
                ratio,
            )
            item_card.setChecked(doc_id == selected_id)
            item_card.clicked.connect(lambda _c=False, pid=doc_id: self._pick_plan(pid))
            group.addButton(item_card)
            self._plan_list_layout.insertWidget(self._plan_list_layout.count() - 1, item_card)

        # 检查是否存在未加入计划的旧文章/文档（按需展示，平时零干扰）
        all_docs = self.ctx.store.list_documents()
        plan_ids = {int(p["id"]) for p in plans}
        self._unplanned_docs = [
            d for d in all_docs
            if int(d["id"]) not in plan_ids and d.get("fingerprint") != BUILTIN_BASIC850_FINGERPRINT
        ]
        if self._unplanned_docs:
            self.unplanned_label.setText(f"另有 {len(self._unplanned_docs)} 份未加入计划的已有材料")
            self.unplanned_box.show()
        else:
            self.unplanned_box.hide()

    def _pick_plan(self, doc_id: int) -> None:
        self.navigator.set_active_plan(doc_id)
        idx = self.plan.findData(doc_id)
        if idx >= 0:
            self.plan.setCurrentIndex(idx)
        self._reload()

    def _manage_unplanned_docs(self) -> None:
        if not getattr(self, "_unplanned_docs", None):
            return
        labels = [f"{d['title']}（{d['unique_count']} 词）" for d in self._unplanned_docs]
        chosen, ok = QInputDialog.getItem(self, "已有未入计划材料", "选择要加入学习计划的材料：", labels, 0, False)
        if ok and chosen in labels:
            doc = self._unplanned_docs[labels.index(chosen)]
            self.ctx.store.set_study_plan(int(doc["id"]), True)
            self.navigator.set_active_plan(int(doc["id"]))
            self.select_plan(int(doc["id"]))

    def _restore_default_850(self) -> None:
        doc_id = ensure_default_basic850_plan(self.ctx.store, self.ctx.dictionary, self.ctx.settings, force=True)
        if doc_id:
            self.navigator.set_active_plan(doc_id)
            self.select_plan(doc_id)

    def _rename(self) -> None:
        plan_id = self._selected()
        if not plan_id:
            return
        document = self.ctx.store.get_document(plan_id)
        current = document["title"] if document else ""
        name, ok = QInputDialog.getText(self, "重命名学习计划", "计划名称", text=current)
        if ok:
            self.apply_name(name)

    def apply_name(self, name: str) -> bool:
        plan_id = self.plan.currentData()
        if not plan_id:
            tell(self, "请先选择一份学习计划。", "warn")
            return False
        title = name.strip()
        if not title:
            tell(self, "计划名称不能为空。", "warn")
            return False
        document = self.ctx.store.get_document(int(plan_id))
        tags = (document or {}).get("tags") or ""
        self.ctx.store.update_document_meta(int(plan_id), title, tags)
        self.select_plan(plan_id)
        return True

    def _selected(self) -> int | None:
        plan_id = self.plan.currentData()
        if not plan_id:
            tell(self, "请先选择一份学习计划。", "warn")
            return None
        return int(plan_id)

    def _reload(self) -> None:
        plan_id = self.plan.currentData()
        has_plan = bool(plan_id)
        self.empty_card.setVisible(not has_plan)
        self.hero_card.setVisible(has_plan)
        self.practice_card.setVisible(has_plan)
        self.rename.setEnabled(has_plan)
        self.remove.setVisible(has_plan)
        if not has_plan:
            self.material_card.hide()
            return

        doc = self.ctx.store.get_document(plan_id) or {}
        is_builtin = _is_builtin_basic850(doc)
        self.remove.setEnabled(not is_builtin)
        self.remove.setToolTip("「常用英语850词」为内置默认计划，不可移出。" if is_builtin else "")
        mat = self.ctx.store.get_material(plan_id)
        counts = self.ctx.store.status_counts(plan_id)
        total = counts["total"]
        mastered = counts["mastered"]
        title = doc.get("title") or self.plan.currentText()

        self.hero_title.setText(title)
        self.hero_tag.setText(_plan_tag_label(doc, mat))
        self.bar.setRange(0, max(total, 1))
        self.bar.setValue(mastered)
        self.ring.set_progress(mastered / total if total else 0.0, "已掌握")

        due_count = len(self.ctx.store.pick_word_ids(purpose="due", limit=500, document_id=plan_id))
        untested_count = counts["untested"] + counts["pending"]

        if not self.ctx.store.document_segments(plan_id):
            from wordflow.importer import Importer

            Importer(self.ctx.store, self.ctx.dictionary, self.ctx.settings.extract_options()).ensure_document_occurrences(
                plan_id
            )
        book = self.ctx.store.plan_sense_book(plan_id)["counts"]
        self.pill_due.set_value(str(due_count))
        self.pill_verified.set_value(f"{book['verified_senses']} / {book['total_senses']}")
        self.pill_pending.set_value(str(book["needs_confirmation"]))
        self.progress_label.setText(
            f"共 {total} 个词（已掌握 {mastered} · 学习中 {counts['learning'] + counts['reviewing']} · 未测 {counts['untested']}）"
        )
        self.sense_progress_label.setText(
            f"词义级进度：已验证 {book['verified_senses']} / {book['total_senses']} 义 · 待确认 {book['needs_confirmation']} 处"
        )

        # 智能主行动按钮
        if due_count > 0:
            self._smart_action_kind = "review"
            self.primary_cta.setText(f"开始今日复习 ({due_count})")
        elif untested_count > 0:
            self._smart_action_kind = "placement"
            self.primary_cta.setText(f"开始摸底测试 ({untested_count})")
        else:
            self._smart_action_kind = "learn"
            self.primary_cta.setText("继续巩固学习")

        # 仅当属于音视频/截图素材时展示材料工具卡
        self.read.setText("阅读词表原文" if doc.get("kind") == "builtin_plan" else "阅读原文")
        self.material_card.setVisible(bool(mat))
        if mat:
            self.repair.setVisible(True)
            self.exports.setVisible(mat["material_kind"] != "image")
            is_dialogue = mat.get("entry_kind") == ENTRY_AUDIO_DIALOGUE
            self.granularity_row.setVisible(is_dialogue)
            if is_dialogue:
                try:
                    seg_data = json.loads(mat.get("segmentation_json") or "{}")
                except ValueError:
                    seg_data = {}
                cur_gran = seg_data.get("granularity") or MP3_GRANULARITY_SENTENCE
                idx = self.granularity.findData(cur_gran)
                if idx >= 0:
                    self.granularity.setCurrentIndex(idx)
            folder = material_folder(self.ctx.data_dir, mat["pack_path"])
            version = mat.get("active_clip_version") or ""
            clips = sentence_rows(folder, version)
            audio_dir = active_clip_dir(folder, version)
            count = sum(
                1
                for row in clips
                if str(row.get("id", "")).isdigit() and (audio_dir / f"{row['id']}.mp3").is_file()
            )
            image = mat["material_kind"] == "image"
            entry_label = ENTRY_KIND_LABELS.get(mat.get("entry_kind") or "", "")
            self.exports.setEnabled((folder / "output").is_dir())
            if clips:
                self.read.setText("阅读例句" if image else "阅读原文")
            pending = sum(1 for row in clips if row.get("translation") in (None, "", "待补充"))
            description = "练习例句" if image else "中英对照"
            sound = "例句语音" if image else "原声"
            prefix = f"{entry_label} · " if entry_label else ""
            message = f"{prefix}{description} {len(clips)} 句 · {count} 段{sound}"
            if image:
                rows = self.ctx.store.document_words(plan_id)
                targets = {row["lemma"] for row in rows if row["status"] != "mastered"}
                targets = targets or {row["lemma"] for row in rows}
                missing = targets - {clip.get("target") for clip in clips}
                if missing:
                    message += f" · {len(missing)} 个词待生成例句"
            if pending:
                message += f" · {pending} 句待译"
            if not clips or count < len(clips):
                message += " · 可点「补齐素材」生成或找回缺项"
            self.material_status.setText(message)
            self.audio_sync_controls.setVisible(audio_key(mat) is not None)
            idle = not self.audio_sync_in_progress()
            self.upload_audio.setEnabled(idle and bool(clips) and count == len(clips))
            self.download_audio.setEnabled(idle)
            self._show_audio_status(plan_id)

    def audio_sync_in_progress(self) -> bool:
        return self._audio_worker is not None

    def _show_audio_status(self, plan_id: int) -> None:
        text = self._audio_message[1] if self._audio_message and self._audio_message[0] == plan_id else ""
        self.audio_sync_status.setText(text)
        self.audio_sync_status.setVisible(bool(text))

    def _sync_audio(self, upload: bool) -> None:
        plan_id = self._selected()
        if not plan_id:
            return
        url = self.ctx.settings.get("cloud_sync_url", "")
        token = self.ctx.settings.get("cloud_sync_token", "")
        if not url or not token:
            self._audio_message = (plan_id, "请先在「设置 → 云同步」填写地址和密钥，并同步学习进度。")
            self._show_audio_status(plan_id)
            return
        if self.audio_sync_in_progress() or any(w.isRunning() for w in self.navigator.findChildren(CallWorker)):
            self._audio_message = (plan_id, "有后台任务正在运行，请在任务结束后同步。")
            self._show_audio_status(plan_id)
            return

        db_path, data_dir = self.ctx.db_path, self.ctx.data_dir

        def job(_worker):
            with closing(Store.open_existing(db_path)) as store:
                return sync_plan_audio(store, data_dir, plan_id, url, token, upload=upload)

        self._audio_message = (plan_id, "正在上传逐句原声…" if upload else "正在下载逐句原声…")
        self._show_audio_status(plan_id)
        self.upload_audio.setEnabled(False)
        self.download_audio.setEnabled(False)
        worker = CallWorker(job, self)
        self._audio_worker = worker
        worker.succeeded.connect(self._audio_done)
        worker.failed.connect(self._audio_failed)
        worker.finished.connect(self._audio_stopped)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _audio_done(self, result: tuple[str, int]) -> None:
        action, count = result
        message = {"uploaded": f"已上传 {count} 段原声。", "downloaded": f"已下载 {count} 段原声，可以打开原文播放。",
                   "current": f"本机与云端的 {count} 段原声一致。"}[action]
        self._audio_message = (self._audio_message[0], message)

    def _audio_failed(self, message: str) -> None:
        self._audio_message = (self._audio_message[0], f"原声同步失败。{message}")

    def _audio_stopped(self) -> None:
        self._audio_worker = None
        self._reload()

    def _run_smart_cta(self) -> None:
        if self._smart_action_kind == "review":
            self._review()
        elif self._smart_action_kind == "placement":
            self._place()
        else:
            self._learn()

    def _resegment(self) -> None:
        plan_id = self._selected()
        if not plan_id or (self._reseg_worker and self._reseg_worker.isRunning()):
            return
        cfg = SegmentationConfig.preset(self.granularity.currentData())
        self.resegment_button.setEnabled(False)
        self.material_status.setText("正在按新粒度重切原声片段，原版本在完成前不受影响…")

        def job(worker):
            from wordflow.settings import Settings
            from wordflow.store import Store

            store = Store(Path(self.ctx.db_path))
            try:
                client = material_client_from_settings(Settings(store))
                return resegment_plan_audio(
                    store,
                    plan_id,
                    self.ctx.data_dir,
                    cfg,
                    client=client,
                    cancelled=worker.cancelled,
                )
            finally:
                store.close()

        self._reseg_worker = CallWorker(job, self)
        self._reseg_worker.succeeded.connect(self._reseg_done)
        self._reseg_worker.failed.connect(self._reseg_failed)
        self._reseg_worker.finished.connect(lambda: self.resegment_button.setEnabled(True))
        self._reseg_worker.start()

    def _reseg_done(self, result: dict) -> None:
        self._reload()
        tell(self, f"已切换到新切句版本，共 {result['clips']} 段原声。")

    def _reseg_failed(self, message: str) -> None:
        self._reload()
        tell(self, f"重切未完成，已保留原有可播放版本。{message}", "warn")

    def _verify(self, ability: str) -> None:
        plan_id = self._selected()
        if plan_id:
            self.navigator.open_ability_verification(ability, plan_id)

    def _coach_lesson(self) -> None:
        plan_id = self._selected()
        if plan_id:
            self.navigator.open_coach_lesson(plan_id)

    def _place(self) -> None:
        plan_id = self._selected()
        if not plan_id:
            return
        count = len(self.ctx.store.pick_word_ids(purpose="untested", limit=500, document_id=plan_id, include_pending=True))
        if not count:
            tell(self, "这份计划里没有还没摸底的单词。", "warn")
            return
        self.navigator.go("placement")
        self.navigator.pages["placement"].focus_document(plan_id, count)

    def _learn(self) -> None:
        plan_id = self._selected()
        if not plan_id:
            return
        count = len(self.ctx.store.pick_word_ids(purpose="new", limit=500, document_id=plan_id))
        if not count:
            tell(self, "这份计划里没有还没正式学过的单词。可以复习到期的词。", "warn")
            return
        self.navigator.go("learn")
        self.navigator.pages["learn"].focus_document(plan_id, count)

    def _review(self) -> None:
        plan_id = self._selected()
        if not plan_id:
            return
        count = len(self.ctx.store.pick_word_ids(purpose="due", limit=500, document_id=plan_id))
        if not count:
            tell(self, "这份计划里现在没有到期的单词。", "warn")
            return
        self.navigator.go("review")
        self.navigator.pages["review"].focus_document(plan_id, count)

    def _read(self) -> None:
        plan_id = self._selected()
        if plan_id:
            self.navigator.open_material(plan_id)

    def _resume(self) -> None:
        plan_id = self._selected()
        if plan_id:
            self.navigator.go("import")
            self.navigator.pages["import"].resume_material(plan_id)

    def _open_exports(self) -> None:
        material = self.ctx.store.get_material(self.plan.currentData())
        if material:
            output = material_folder(self.ctx.data_dir, material["pack_path"]) / "output"
            if not output.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(output))):
                tell(self, "无法打开文稿目录，请点「补齐素材」重新生成。", "warn")

    def _remove(self) -> None:
        plan_id = self._selected()
        if not plan_id:
            return
        doc = self.ctx.store.get_document(plan_id)
        if _is_builtin_basic850(doc):
            tell(self, "「常用英语850词」为内置学习计划，不允许移出。", "warn")
            return
        self.ctx.store.set_study_plan(plan_id, False)
        self.on_show()
        tell(self, "已移出学习计划。文档、词义和全局能力进度都还在。")

    def shutdown(self) -> None:
        if self._reseg_worker and self._reseg_worker.isRunning():
            self._reseg_worker.cancel()
            self._reseg_worker.wait(1500)
