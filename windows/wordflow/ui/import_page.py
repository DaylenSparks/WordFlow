"""直接选择文档并导入。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QObject, QSaveFile, QThreadPool, QTimer, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from wordflow.ai import AIError, configured_client, material_client_from_settings
from wordflow.constants import (
    ENTRY_AUDIO_DIALOGUE,
    ENTRY_SCREENSHOT_VOCAB,
    ENTRY_VIDEO_TALK,
    MP3_GRANULARITIES,
    MP3_GRANULARITY_LABELS,
    MP3_GRANULARITY_SENTENCE,
)
from wordflow.jobs import import_files
from wordflow.materials import IMAGE_EXTENSIONS, MEDIA_EXTENSIONS, has_media_source_cache, material_folder
from wordflow.talk_clips import AUDIO_EXTENSIONS, SegmentationConfig
from wordflow.ui.common import page_header, tell
from wordflow.ui.dialogs import WordDialog
from wordflow.ui.model_connection import ModelConnection
from wordflow.ui.plans import PlanWordModel
from wordflow.ui.widgets import ActionTile
from wordflow.ui.workers import CallWorker


class ConnectionCheck(QObject):
    finished = Signal(str)

    def __init__(self, client):
        super().__init__()
        self.client = client

    def run(self) -> None:
        try:
            self.client.complete("你是连接测试。", "只回复 OK。", timeout=10)
        except AIError as exc:
            self.finished.emit(str(exc))
        else:
            self.finished.emit("连接成功。")


class ImportPage(QWidget):
    import_started = Signal()
    import_result = Signal(object)

    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self.worker: CallWorker | None = None
        self.connection_check: ConnectionCheck | None = None
        self.files: list[Path] = []
        self.retry_document_id = None
        self.close_after_import = False
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.addWidget(
            page_header(
                "导入新计划",
                "选择素材类型：支持 MP4 演讲、MP3 对话（可调切句粒度）、截图提词或直接粘贴英文文章。",
            )
        )

        # 隐藏同步的 entry_kind combo，兼容所有已有调用
        self.entry_kind = QComboBox()
        self.entry_kind.setAccessibleName("学习计划入口类型")
        self.entry_kind.addItem("自动按文件识别", "")
        self.entry_kind.addItem("MP4 演讲（全文 + 原声跟读）", ENTRY_VIDEO_TALK)
        self.entry_kind.addItem("MP3 对话（可控制切句粒度）", ENTRY_AUDIO_DIALOGUE)
        self.entry_kind.addItem("截图提取词汇（无语境标待确认）", ENTRY_SCREENSHOT_VOCAB)
        self.entry_kind.addItem("粘贴英文文本", "paste_text")
        self.entry_kind.currentIndexChanged.connect(self._update_entry_controls)
        self.entry_kind.hide()

        # 4 张可视化入口卡片（2x2 网格，宽窄屏均清晰舒展）
        cards_host = QWidget()
        cards_host.setMaximumWidth(860)
        cards_grid = QGridLayout(cards_host)
        cards_grid.setContentsMargins(0, 0, 0, 0)
        cards_grid.setSpacing(10)
        card_group = QButtonGroup(self)
        card_group.setExclusive(False)
        self._entry_cards: dict[str, ActionTile] = {}
        for idx, (kind_val, title_line, desc_line, icon_k, fg, bg) in enumerate(
            (
                (ENTRY_VIDEO_TALK, "MP4 演讲", "全文转写 + 完整句原声跟读", "video", "#2563EB", "#EFF6FF"),
                (ENTRY_AUDIO_DIALOGUE, "MP3 对话", "按短句 / 完整句 / 句组可控切分", "audio", "#059669", "#ECFDF5"),
                (ENTRY_SCREENSHOT_VOCAB, "截图提词", "多张截图合并导入，无语境标待确认", "image", "#7C3AED", "#F5F3FF"),
                ("paste_text", "粘贴英文文本", "直接粘贴英文段落或文章生成计划", "text", "#D97706", "#FFFBEB"),
            )
        ):
            tile = ActionTile(title_line, desc_line, icon_kind=icon_k, accent_fg=fg, accent_bg=bg, checkable=True)
            tile.clicked.connect(lambda checked, val=kind_val: self._pick_entry_card(val if checked else ""))
            card_group.addButton(tile)
            self._entry_cards[kind_val] = tile
            cards_grid.addWidget(tile, idx // 2, idx % 2)
        layout.addWidget(cards_host)

        # MP3 切句粒度条（按需显示）
        self.granularity_host = QFrame()
        self.granularity_host.setObjectName("softPanel")
        self.granularity_host.setMaximumWidth(860)
        g_row = QHBoxLayout(self.granularity_host)
        g_row.setContentsMargins(14, 10, 14, 10)
        g_row.setSpacing(10)
        self.granularity_label = QLabel("MP3 切句粒度")
        self.mp3_granularity = QComboBox()
        self.mp3_granularity.setAccessibleName("MP3 切句粒度")
        for key in MP3_GRANULARITIES:
            self.mp3_granularity.addItem(MP3_GRANULARITY_LABELS[key], key)
        self.mp3_granularity.currentIndexChanged.connect(
            lambda: self.ctx.settings.set("mp3_granularity", self.mp3_granularity.currentData())
        )
        g_row.addWidget(self.granularity_label)
        g_row.addWidget(self.mp3_granularity, 1)
        self.granularity_host.hide()
        layout.addWidget(self.granularity_host)

        # 拖拽文件 / 粘贴截图虚线区
        self.drop_zone = QFrame()
        self.drop_zone.setObjectName("dropZone")
        self.drop_zone.setMaximumWidth(860)
        dz = QVBoxLayout(self.drop_zone)
        dz.setContentsMargins(22, 20, 22, 20)
        dz.setSpacing(12)
        dz_hint = QLabel("拖拽音视频、图片或英文文档到这里，或点击按钮选择 / 按 Ctrl+V 直接粘贴截图")
        dz_hint.setObjectName("muted")
        dz_hint.setWordWrap(True)
        dz.addWidget(dz_hint)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.path_label = QLabel("还没有选择文件")
        self.path_label.setWordWrap(True)
        self.browse = QPushButton("选择文件")
        self.browse.setObjectName("secondary")
        self.browse.clicked.connect(self._browse)
        self.paste = QPushButton("粘贴截图")
        self.paste.clicked.connect(self._paste)
        self.paste_key = QShortcut(QKeySequence.Paste, self)
        self.paste_key.setContext(Qt.WidgetWithChildrenShortcut)
        self.paste_key.activated.connect(self._paste)
        row.addWidget(self.browse)
        row.addWidget(self.paste)
        row.addWidget(self.path_label, 1)
        dz.addLayout(row)
        layout.addWidget(self.drop_zone)

        # 粘贴英文文本区（选“粘贴英文文本”卡片时显示，替代旧英文文章页）
        self.paste_text_card = QFrame()
        self.paste_text_card.setObjectName("card")
        self.paste_text_card.setMaximumWidth(860)
        pt_box = QVBoxLayout(self.paste_text_card)
        pt_box.setContentsMargins(18, 16, 18, 16)
        pt_box.setSpacing(10)
        self.text_title = QLineEdit()
        self.text_title.setPlaceholderText("计划标题（可留空，将自动取首句）")
        self.text_body = QPlainTextEdit()
        self.text_body.setMinimumHeight(130)
        self.text_body.setPlaceholderText("在这里粘贴英文文章或对话段落，导入后自动生成学习计划与词表…")
        pt_box.addWidget(self.text_title)
        pt_box.addWidget(self.text_body)
        self.paste_text_card.hide()
        layout.addWidget(self.paste_text_card)
        self.scan_options = QWidget()
        mode_row = QHBoxLayout(self.scan_options)
        mode_row.setContentsMargins(0, 0, 0, 0)
        mode_row.addWidget(QLabel("扫描版最多识别"))
        self.ocr_pages = QSpinBox()
        self.ocr_pages.setRange(1, 200)
        self.ocr_pages.setSuffix(" 页")
        self.ocr_pages.valueChanged.connect(lambda value: self.ctx.settings.set("ocr_max_pages", value))
        mode_row.addWidget(self.ocr_pages)
        mode_row.addStretch()
        self.scan_options.hide()
        layout.addWidget(self.scan_options)
        self.setup = self._online_setup()
        self.setup.setMaximumWidth(860)
        layout.addWidget(self.setup)
        actions = QHBoxLayout()
        self.start_button = QPushButton("开始导入")
        self.start_button.setObjectName("primary")
        self.cancel_button = QPushButton("取消")
        self.cancel_button.setEnabled(False)
        self.start_button.clicked.connect(self._start)
        self.cancel_button.clicked.connect(self._cancel)
        actions.addWidget(self.start_button)
        actions.addWidget(self.cancel_button)
        actions.addStretch(1)
        layout.addLayout(actions)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        self.status = QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(72)
        layout.addWidget(self.log, 1)
        self.progress.hide()
        self.log.hide()
        self.results = QFrame()
        self.results.setObjectName("card")
        word_layout = QVBoxLayout(self.results)
        head = QHBoxLayout()
        title = QLabel("导入结果")
        self.doc_picker = QComboBox()
        self.doc_picker.setAccessibleName("已导入的材料")
        self.doc_picker.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.doc_picker.setMinimumContentsLength(8)
        self.doc_picker.currentIndexChanged.connect(self._show_document_words)
        self.word_count = QLabel()
        self.word_count.setObjectName("muted")
        self.word_count.setWordWrap(True)
        self.plan_button = QPushButton("导入学习计划")
        self.plan_button.clicked.connect(self._import_plan)
        head.addWidget(title)
        head.addWidget(self.doc_picker, 1)
        head.addWidget(self.plan_button)
        word_layout.addLayout(head)
        summary = QHBoxLayout()
        summary.addWidget(self.word_count, 1)
        self.plan_words = QPushButton("查看计划词表")
        self.plan_words.clicked.connect(lambda: self.navigator.open_plan_words(self.doc_picker.currentData()))
        self.preview = QPushButton("预览检出的词")
        self.preview.setCheckable(True)
        self.preview.toggled.connect(self._preview_words)
        summary.addWidget(self.plan_words)
        summary.addWidget(self.preview)
        word_layout.addLayout(summary)
        self.word_model = PlanWordModel()
        self.word_view = QTableView()
        self.word_view.setModel(self.word_model)
        self.word_view.setSelectionBehavior(QTableView.SelectRows)
        self.word_view.setSelectionMode(QTableView.SingleSelection)
        self.word_view.verticalHeader().setVisible(False)
        self.word_view.horizontalHeader().setStretchLastSection(True)
        self.word_view.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.word_view.doubleClicked.connect(self._open_word)
        self.word_view.setMinimumHeight(160)
        word_layout.addWidget(self.word_view, 1)
        self.word_view.hide()
        layout.addWidget(self.results)
        self.results.hide()
        layout.setAlignment(Qt.AlignTop)

    def _online_setup(self) -> QWidget:
        section = QFrame()
        section.setObjectName("card")
        body = QVBoxLayout(section)
        row = QHBoxLayout()
        self.mode_status = QLabel()
        self.mode_status.setWordWrap(True)
        self.edit_mode = QPushButton("模型与 API Key")
        self.edit_mode.setCheckable(True)
        row.addWidget(self.mode_status, 1)
        row.addWidget(self.edit_mode)
        body.addLayout(row)
        self.mode_options = QWidget()
        options = QVBoxLayout(self.mode_options)
        options.setContentsMargins(0, 0, 0, 0)
        self.connection = ModelConnection(self.ctx)
        self.connection.saved.connect(self._refresh_mode)
        self.connection.test.clicked.connect(self._test_connection)
        options.addWidget(self.connection)
        self.consent_note = QLabel()
        self.consent_note.setTextFormat(Qt.PlainText)
        self.consent_note.setWordWrap(True)
        options.addWidget(self.consent_note)
        buttons = QHBoxLayout()
        self.allow_online = QPushButton("允许并启用在线翻译和造句")
        self.allow_online.clicked.connect(self._allow_online)
        self.local_only = QPushButton("关闭素材在线处理")
        self.local_only.clicked.connect(self._disable_online)
        buttons.addWidget(self.allow_online)
        buttons.addWidget(self.local_only)
        buttons.addStretch()
        options.addLayout(buttons)
        self.connection_feedback = QLabel()
        self.connection_feedback.setTextFormat(Qt.PlainText)
        self.connection_feedback.setWordWrap(True)
        self.connection_feedback.hide()
        options.addWidget(self.connection_feedback)
        body.addWidget(self.mode_options)
        self.mode_options.hide()
        self.edit_mode.toggled.connect(self.mode_options.setVisible)
        self.edit_mode.toggled.connect(self._refresh_mode)
        self._refresh_mode()
        return section

    def _refresh_mode(self) -> None:
        provider = self.connection.provider.currentText()
        try:
            enabled = material_client_from_settings(self.ctx.settings) is not None
            status = f"{provider} · 自动翻译和造句" if enabled else "本机处理 · 在线翻译和造句已关闭"
        except AIError as exc:
            enabled = False
            status = f"在线翻译设置待补齐 · {exc}"
        self.mode_status.setText(status)
        self.edit_mode.setText("收起模型设置" if self.edit_mode.isChecked() else "模型与 API Key")
        destination = self.connection.base_url.text() if self.connection.provider.currentData() == "custom" else provider
        self.consent_note.setText(
            f"启用后，词流会将所选学习内容发给 {destination or provider}。导入时会自动发送英文转写、目标词和少量熟词，"
            "原始音视频和图片留在本机。"
        )
        self.allow_online.setVisible(not enabled)
        self.local_only.setVisible(self.ctx.settings.flag("ai_material_consent"))
        if self.connection_check:
            self.connection_feedback.setText("正在测试连接…")
        self.connection_feedback.setVisible(self.connection_check is not None)

    def _allow_online(self) -> None:
        self.connection.save()
        try:
            configured_client(self.ctx.settings)
        except AIError as exc:
            self.connection_feedback.setText(str(exc))
            self.connection_feedback.show()
            return
        for flag in ("ai_enabled", "ai_consent", "ai_material_consent"):
            self.ctx.settings.set(flag, 1)
        self.edit_mode.setChecked(False)
        self._refresh_mode()

    def _disable_online(self) -> None:
        self.ctx.settings.set("ai_material_consent", 0)
        self.edit_mode.setChecked(False)
        self._refresh_mode()

    def _test_connection(self) -> None:
        if self.connection_check:
            return
        self.connection.save()
        try:
            client = configured_client(self.ctx.settings)
        except AIError as exc:
            self.connection_feedback.setText(str(exc))
            self.connection_feedback.show()
            return
        self.connection_feedback.setText("正在测试连接…")
        self.connection_feedback.show()
        self.connection.setEnabled(False)
        self.connection_check = ConnectionCheck(client)
        self.connection_check.finished.connect(self._test_finished)
        QThreadPool.globalInstance().start(self.connection_check.run)

    def _test_finished(self, message: str) -> None:
        if not self.connection_check:
            return
        checked_client = self.connection_check.client
        self.connection_check = None
        self.connection.setEnabled(True)
        try:
            matches = checked_client == configured_client(self.ctx.settings)
        except AIError:
            matches = False
        self.connection_feedback.setText(message)
        self.connection_feedback.setVisible(matches)

    def on_show(self) -> None:
        self.connection.reload()
        self._refresh_mode()
        if self.doc_picker.currentData():
            self._show_document_words()
        self.ocr_pages.blockSignals(True)
        self.ocr_pages.setValue(self.ctx.settings.integer("ocr_max_pages", 40))
        self.ocr_pages.blockSignals(False)
        saved_granularity = self.ctx.settings.get("mp3_granularity", MP3_GRANULARITY_SENTENCE)
        g_idx = self.mp3_granularity.findData(saved_granularity)
        if g_idx >= 0:
            self.mp3_granularity.blockSignals(True)
            self.mp3_granularity.setCurrentIndex(g_idx)
            self.mp3_granularity.blockSignals(False)
        self._update_entry_controls()
        if not self.files:
            try:
                paths = json.loads(self.ctx.settings.get("unfinished_material_import", "[]"))
                if isinstance(paths, list):
                    saved = [Path(raw) for raw in paths if isinstance(raw, str) and raw]
                    if len(saved) > 1 and all(path.suffix.lower() in IMAGE_EXTENSIONS for path in saved):
                        self.files = saved
                    else:
                        self.files = [path for path in saved if path.is_file()]
            except (ValueError, OSError):
                self.files = []
            if self.files:
                self._show_files()
                self.status.setText("上次导入尚未完成，点「开始导入」继续。")

    def _browse(self) -> None:
        screenshot = self.entry_kind.currentData() == ENTRY_SCREENSHOT_VOCAB
        formats = IMAGE_EXTENSIONS if screenshot else IMAGE_EXTENSIONS | MEDIA_EXTENSIONS | {
            ".txt", ".md", ".markdown", ".docx", ".pdf",
        }
        filters = " ".join("*" + ext for ext in sorted(formats))
        paths, _filter = QFileDialog.getOpenFileNames(
            self,
            "选择截图（可多选）" if screenshot else "选择要导入的素材",
            "",
            f"{'图片' if screenshot else '学习素材'} ({filters})",
        )
        if not paths:
            return
        self.files = [Path(path) for path in paths]
        self.retry_document_id = None
        self._show_files()

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event) -> None:
        if self.worker and self.worker.isRunning():
            event.ignore()
            return
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]
        paths = [p for p in paths if p.is_file()]
        if paths:
            self.files = paths
            self.retry_document_id = None
            if self.entry_kind.currentData() == "paste_text":
                self._pick_entry_card("")
            self._show_files()
            event.acceptProposedAction()

    def _pick_entry_card(self, value: str) -> None:
        index = self.entry_kind.findData(value)
        if index >= 0:
            self.entry_kind.setCurrentIndex(index)
        self._update_entry_controls()

    def _update_entry_controls(self) -> None:
        selected = self.entry_kind.currentData()
        for kind_val, btn in self._entry_cards.items():
            btn.blockSignals(True)
            btn.setChecked(kind_val == selected)
            btn.blockSignals(False)
        is_paste_text = selected == "paste_text"
        self.drop_zone.setVisible(not is_paste_text)
        self.paste_text_card.setVisible(is_paste_text)
        self.browse.setText("选择图片（可多选）" if selected == ENTRY_SCREENSHOT_VOCAB else "选择文件")
        has_audio = any(path.suffix.lower() in AUDIO_EXTENSIONS for path in self.files)
        show_granularity = (not is_paste_text) and (selected == ENTRY_AUDIO_DIALOGUE or (not selected and has_audio))
        self.granularity_host.setVisible(show_granularity)
        self.granularity_label.setVisible(show_granularity)
        self.mp3_granularity.setVisible(show_granularity)

    def _show_files(self) -> None:
        self.scan_options.setVisible(any(path.suffix.lower() == ".pdf" for path in self.files))
        self._update_entry_controls()
        if not self.files:
            shown = "还没有选择文件"
        elif len(self.files) == 1:
            shown = str(self.files[0])
        else:
            names = [path.name for path in self.files]
            label = "张截图，将合并为一个计划" if all(path.suffix.lower() in IMAGE_EXTENSIONS for path in self.files) else "个文件"
            shown = f"{len(names)} {label}：" + "、".join(names[:8])
            if len(names) > 8:
                shown += "…"
        self.path_label.setText(shown)

    def _import_pasted_text(self) -> None:
        body = self.text_body.toPlainText().strip()
        if not body:
            tell(self, "请先粘贴英文文本内容。", "warn")
            return
        from wordflow.importer import Importer

        importer = Importer(self.ctx.store, self.ctx.dictionary, self.ctx.settings.extract_options())
        result = importer.import_article(self.text_title.text().strip(), body)
        if not result.document_id:
            tell(self, result.message or "未能从文本中提取到适合学习的英文词汇。", "warn")
            return
        self.ctx.store.set_study_plan(result.document_id, True)
        self.text_title.clear()
        self.text_body.clear()
        self.status.setText(f"已导入文本学习计划，共提取 {result.unique_words} 个不重复词。")
        self.import_result.emit(result.document_id)
        if self.navigator is not None:
            self.navigator.set_active_plan(result.document_id)
            self.navigator.go("plans")

    def _paste(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        image = QApplication.clipboard().image()
        if image.isNull():
            tell(self, "剪贴板里没有图片。请先复制一张截图。", "warn")
            return
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        if not image.save(buffer, "PNG"):
            tell(self, "截图无法转换为 PNG 图片。", "warn")
            return
        raw = bytes(buffer.data())
        name = hashlib.sha256(raw).hexdigest()
        path = self.ctx.data_dir / "screenshots" / f"截图-{name}.png"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                output = QSaveFile(str(path))
                if not output.open(QIODevice.WriteOnly) or output.write(raw) != len(raw) or not output.commit():
                    raise OSError(output.errorString())
        except OSError as exc:
            tell(self, f"无法保存剪贴板截图。{exc}", "warn")
            return
        self.retry_document_id = None
        self.files = [path]
        self._show_files()
        self._start()

    def resume_material(self, document_id: int) -> None:
        if self.worker and self.worker.isRunning():
            tell(self, "素材导入仍在进行，请等待当前任务完成。", "warn")
            return
        material = self.ctx.store.get_material(document_id)
        if not material:
            return
        source = Path(material["source_path"] or "")
        folder = material_folder(self.ctx.data_dir, material["pack_path"])
        cached = material["material_kind"] == "image" or has_media_source_cache(folder)
        if not source.is_file() and not cached:
            raw, _ = QFileDialog.getOpenFileName(self, "重新关联这份计划的原文件")
            if not raw:
                return
            source = Path(raw)
        self.retry_document_id = document_id
        self.files = [source]
        self._show_files()
        self._start()

    def _start(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        if self.entry_kind.currentData() == "paste_text":
            self._import_pasted_text()
            return
        if not self.files:
            tell(self, "请先选择素材或粘贴截图。", "warn")
            return
        chosen_entry = self.entry_kind.currentData() or None
        if self.retry_document_id is None and chosen_entry == ENTRY_SCREENSHOT_VOCAB and any(
            path.suffix.lower() not in IMAGE_EXTENSIONS for path in self.files
        ):
            tell(self, "请选择要合并的图片文件。", "warn")
            return
        self.log.clear()
        self._clear_words()
        self.progress.setValue(0)
        self.progress.show()
        self.log.hide()
        self.results.hide()
        self.start_button.setEnabled(False)
        self.browse.setEnabled(False)
        self.paste.setEnabled(False)
        self.connection.test.setEnabled(False)
        self.cancel_button.setEnabled(True)
        options = self.ctx.settings.extract_options()
        pages = self.ctx.settings.integer("ocr_max_pages", 40)
        paths = tuple(self.files)
        retry = self.retry_document_id
        seg_cfg = (
            SegmentationConfig.preset(self.mp3_granularity.currentData())
            if self.mp3_granularity.isVisible()
            else None
        )
        self.import_started.emit()
        if retry is None:
            self.ctx.settings.set("unfinished_material_import", json.dumps([str(p) for p in paths]))

        def job(worker):
            return import_files(
                self.ctx.db_path,
                self.ctx.dict_path,
                paths,
                options,
                worker,
                ocr_max_pages=pages,
                data_dir=self.ctx.data_dir,
                retry_document_id=retry,
                entry_kind=chosen_entry,
                segmentation=seg_cfg,
            )

        self.worker = CallWorker(job, self)
        self.worker.progress.connect(self._progress)
        self.worker.succeeded.connect(self._done)
        self.worker.failed.connect(self._failed)
        self.worker.finished.connect(self._finished)
        self.worker.start()

    def _progress(self, current: int, total: int, label: str) -> None:
        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(min(current, total) if total else 0)
        self.status.setText(label)

    def _done(self, report) -> None:
        self.start_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        names = {"imported": "导入", "updated": "更新", "skipped": "跳过", "failed": "失败"}
        lines = []
        for item in report.files:
            prefix = names.get(item.status, item.status)
            extra = f"，词条 {item.unique_words}" if item.unique_words else ""
            lines.append(f"[{prefix}] {item.path or item.message} {item.message}{extra}")
        if not report.files:
            lines.append("没有已完成的素材。")
        if report.cancelled:
            lines.append("已取消。已完成的内容已经保存。")
        self.log.setPlainText("\n".join(lines))
        self.log.show()
        self.status.setText(
            f"导入 {report.count('imported')}，更新 {report.count('updated')}，"
            f"跳过 {report.count('skipped')}，失败 {report.count('failed')}。"
        )
        self._fill_documents(report)
        if self.retry_document_id is None:
            if report.grouped_paths:
                complete = any(item.document_id and item.status != "failed" for item in report.files)
                unfinished = [] if complete else list(report.grouped_paths)
            else:
                complete = {item.path for item in report.files if item.status != "failed"}
                unfinished = [str(path) for path in self.files if str(path) not in complete and path.is_file()]
            self.ctx.settings.set("unfinished_material_import", json.dumps(unfinished))
        cancelled = report.cancelled or self.close_after_import or (self.worker and self.worker.cancelled())
        material_id = None
        if not cancelled:
            self.progress.setValue(self.progress.maximum())
            if (len(self.files) == 1 or report.grouped_paths) and len(report.files) == 1 and report.files[0].status != "failed":
                document_id = report.files[0].document_id
                if document_id and self.ctx.store.get_material(document_id):
                    material_id = document_id
        self.import_result.emit(material_id)
        if material_id and self.navigator and self.navigator.is_current("import"):
            self.navigator.open_material(material_id)

    def _clear_words(self) -> None:
        self.doc_picker.blockSignals(True)
        self.doc_picker.clear()
        self.doc_picker.blockSignals(False)
        self.preview.setChecked(False)
        self.word_count.clear()

    def _fill_documents(self, report) -> None:
        order = {"imported": 0, "updated": 1, "skipped": 2, "failed": 3}
        seen: set[int] = set()
        items = []
        for item in report.files:
            if not item.document_id or item.document_id in seen:
                continue
            seen.add(item.document_id)
            items.append(item)
        items.sort(key=lambda item: (order.get(item.status, 9), item.path or ""))
        self.doc_picker.blockSignals(True)
        self.doc_picker.clear()
        for item in items:
            document = self.ctx.store.get_document(item.document_id)
            title = document["title"] if document else (item.path or "未命名文档")
            self.doc_picker.addItem(title, item.document_id)
        self.doc_picker.blockSignals(False)
        self.results.setVisible(bool(items))
        if items:
            self.doc_picker.setCurrentIndex(0)
            self._show_document_words()
        else:
            self.word_model.set_rows([])
            self.word_count.setText("这次没有导入可列出单词的文档。")

    def _show_document_words(self) -> None:
        document_id = self.doc_picker.currentData()
        self.preview.setChecked(False)
        if not document_id:
            return
        self.doc_picker.setToolTip(self.doc_picker.currentText())
        planned = self.ctx.store.is_study_plan(document_id)
        count = self.ctx.store.status_counts(document_id)["total"]
        self.plan_words.setVisible(planned)
        self.preview.setVisible(not planned and count > 0)
        if planned and self.ctx.store.get_material(document_id):
            self.plan_button.setText("打开学习材料")
        else:
            self.plan_button.setText("打开学习计划" if planned else "导入学习计划")
        self.word_count.setText(f"检出 {count} 个单词")

    def _preview_words(self, checked: bool) -> None:
        document_id = self.doc_picker.currentData()
        self.word_model.set_rows(self.ctx.store.document_words(document_id) if checked and document_id else [])
        self.word_view.setVisible(checked)
        self.preview.setText("收起词表预览" if checked else "预览检出的词")

    def _import_plan(self) -> None:
        document_id = self.doc_picker.currentData()
        if not document_id:
            tell(self, "请先导入文档，并在下方选中它。", "warn")
            return
        document = self.ctx.store.get_document(int(document_id))
        if document and document.get("study_plan"):
            if self.ctx.store.get_material(document_id):
                self.navigator.open_material(document_id)
            else:
                self.navigator.go("plans")
                self.navigator.pages["plans"].select_plan(int(document_id))
            return
        count = self.ctx.store.status_counts(document_id)["total"]
        if not count:
            tell(self, "这份文档没有检出可学习的英文单词。", "warn")
            return
        self.ctx.store.set_study_plan(int(document_id), True)
        self._show_document_words()
        document = self.ctx.store.get_document(int(document_id))
        title = document["title"] if document else "这份文档"
        tell(self, f"已把「{title}」加入学习计划，共 {count} 个单词。")

    def _open_word(self, index) -> None:
        if not index.isValid():
            return
        row = self.word_model.rows[index.row()]
        if WordDialog(self.ctx, row["id"], self).exec():
            self._preview_words(True)

    def _failed(self, message: str) -> None:
        self.start_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.status.setText(f"导入失败。{message}")
        self.import_result.emit(None)

    def _cancel(self) -> None:
        if self.worker:
            self.worker.cancel()
            self.status.setText("正在取消，当前文件处理完后停止。")

    def cancel_on_close(self) -> bool:
        if self.worker and self.worker.isRunning():
            self.close_after_import = True
            self._cancel()
            return True
        return False

    def _finished(self) -> None:
        self.connection.test.setEnabled(True)
        self.start_button.setEnabled(True)
        self.browse.setEnabled(True)
        self.paste.setEnabled(True)
        if self.close_after_import:
            self.close_after_import = False
            QTimer.singleShot(0, self.navigator.close)

    def shutdown(self) -> None:
        if self.connection_check:
            self.connection_check.finished.disconnect(self._test_finished)
            self.connection_check = None
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(2000)
