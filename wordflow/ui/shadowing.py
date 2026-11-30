"""跟读训练专页：统一承接学习计划原声逐句跟读与本地音频文件夹跟读。"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from wordflow.materials import active_clip_dir, material_folder, sentence_rows
from wordflow.ui.common import card, page_header
from wordflow.ui.listen import ListenPage
from wordflow.ui.reader import ReaderPage


class _CompactStack(QStackedWidget):
    def minimumSizeHint(self) -> QSize:
        return QSize(360, 240)


class ShadowingPage(QWidget):
    """练习与复习 -> 跟读训练：复用原声阅读器与本地音频播放器，绝不自动伪造盲听/口语通过。"""

    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self._playable_ids: list[int] = []

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        layout.addWidget(page_header("跟读训练", "逐句原声播放、单句循环与倍速跟读。跟读不计入盲听或独立说出验证。"))
        top = QHBoxLayout()
        top.setSpacing(10)
        self.plan_combo = QComboBox()
        self.plan_combo.setAccessibleName("选择跟读材料")
        self.plan_combo.setMinimumContentsLength(8)
        self.plan_combo.setMaximumWidth(280)
        self.plan_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.plan_combo.activated.connect(self._plan_picked)
        self.folder_btn = QPushButton("打开本地音频文件夹")
        self.folder_btn.setObjectName("secondary")
        self.folder_btn.setCheckable(True)
        self.folder_btn.clicked.connect(self._toggle_folder_mode)
        top.addWidget(self.plan_combo, 1)
        top.addWidget(self.folder_btn)
        top.addStretch(1)
        layout.addLayout(top)

        self.stack = _CompactStack()
        self.reader = ReaderPage(ctx, navigator)
        self.reader.back.hide()
        self.folder_player = ListenPage(ctx, navigator)
        self.empty_host = QWidget()
        self._build_empty()
        self.stack.addWidget(self.reader)
        self.stack.addWidget(self.folder_player)
        self.stack.addWidget(self.empty_host)
        layout.addWidget(self.stack, 1)

    def _build_empty(self) -> None:
        outer = QVBoxLayout(self.empty_host)
        outer.setContentsMargins(0, 12, 0, 0)
        panel, box = card()
        box.setContentsMargins(18, 20, 18, 20)
        box.setSpacing(12)
        title = QLabel("当前还没有可跟读的原声材料")
        title.setObjectName("sectionTitle")
        desc = QLabel(
            "导入 MP4 演讲或 MP3 对话后，这里会自动加载逐句原声与中英对照文本；"
            "你也可以直接打开本地已有的 MP3 音频文件夹开始跟读。"
        )
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        row = QHBoxLayout()
        row.setSpacing(10)
        import_btn = QPushButton("导入 MP4 / MP3")
        import_btn.setObjectName("primary")
        import_btn.clicked.connect(lambda: self.navigator.go("import"))
        open_folder = QPushButton("打开本地 MP3 文件夹")
        open_folder.setObjectName("secondary")
        open_folder.clicked.connect(self._open_folder_direct)
        row.addWidget(import_btn)
        row.addWidget(open_folder)
        row.addStretch(1)
        box.addWidget(title)
        box.addWidget(desc)
        box.addLayout(row)
        outer.addWidget(panel)
        outer.addStretch(1)

    def _has_playable_audio(self, document_id: int) -> bool:
        material = self.ctx.store.get_material(document_id)
        if not material:
            return False
        folder = material_folder(self.ctx.data_dir, material["pack_path"])
        version = material.get("active_clip_version") or ""
        rows = sentence_rows(folder, version)
        if not rows:
            return False
        audio_dir = active_clip_dir(folder, version)
        return any(
            str(r.get("id") or "").isdigit() and (audio_dir / f"{r['id']}.mp3").is_file()
            for r in rows
        )

    def on_show(self) -> None:
        self._playable_ids = []
        self.plan_combo.blockSignals(True)
        self.plan_combo.clear()
        for plan in self.ctx.store.list_study_plans():
            if self._has_playable_audio(int(plan["id"])):
                self._playable_ids.append(int(plan["id"]))
                self.plan_combo.addItem(plan["title"], int(plan["id"]))
        self.plan_combo.setVisible(bool(self._playable_ids))
        self.plan_combo.blockSignals(False)

        if self.folder_btn.isChecked():
            self.stack.setCurrentWidget(self.folder_player)
            self.folder_player.on_show()
            return

        if not self._playable_ids:
            self.stack.setCurrentWidget(self.empty_host)
            return

        active_id = self.navigator.active_plan_id()
        target_id = active_id if active_id in self._playable_ids else self._playable_ids[0]
        idx = self.plan_combo.findData(target_id)
        if idx >= 0:
            self.plan_combo.setCurrentIndex(idx)
        self._load_plan(target_id)

    def _load_plan(self, document_id: int) -> None:
        self.folder_btn.setChecked(False)
        self.reader.load(document_id, sentences=True)
        self.reader.back.hide()
        self.stack.setCurrentWidget(self.reader)
        self.reader.on_show()

    def _plan_picked(self) -> None:
        doc_id = self.plan_combo.currentData()
        if doc_id is not None:
            self._load_plan(int(doc_id))

    def _toggle_folder_mode(self, checked: bool) -> None:
        if checked:
            self.reader.on_leave()
            self.stack.setCurrentWidget(self.folder_player)
            self.folder_player.on_show()
        else:
            self.folder_player.on_leave()
            self.on_show()

    def _open_folder_direct(self) -> None:
        self.folder_btn.setChecked(True)
        self._toggle_folder_mode(True)

    def open_folder(self, folder) -> None:
        self.folder_btn.setChecked(True)
        self.folder_player.open_folder(folder)
        self.stack.setCurrentWidget(self.folder_player)

    def on_leave(self) -> None:
        self.reader.on_leave()
        self.folder_player.on_leave()

    def on_theme(self) -> None:
        self.reader.on_theme()
