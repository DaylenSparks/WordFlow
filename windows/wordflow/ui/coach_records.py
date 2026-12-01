"""语音陪练桥接与手机助教课后记录页。

左侧/上方支持普通 ChatGPT 语音聊天立即可用的「生成并复制陪练包 + 粘贴解析回写」；
下方保留已有 ChatGPT Page 选段发送与日期笔记同步，作为可选传输适配器。
"""

from __future__ import annotations

from itertools import groupby
from operator import itemgetter

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from wordflow.coach_contract import (
    apply_lesson_result,
    build_lesson,
    parse_lesson_result,
    preview_lesson_result,
)
from wordflow.coach_page import parse_page_id, read_records, send_passage
from wordflow.page_transport import PageTransport
from wordflow.ui.common import card, fill_study_plan_combo, page_header, section_title, tell
from wordflow.ui.widgets import MetricPill
from wordflow.ui.workers import CallWorker


class CoachRecordsWidget(QFrame):
    passage_finished = Signal(str)

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.sync_worker = None
        self.sync_page_id = ""
        self.send_worker = None
        self._last_lesson: dict | None = None
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(
            page_header(
                "口语陪练与助教记录",
                "WordFlow 管材料、原声与长期进度，语音聊天负责陪练。普通 ChatGPT 语音聊天可复制练习包开课并粘贴回写；Page 自动读写可按需接入。",
            )
        )

        # ---- 传输无关陪练区（两步左右卡片 + 实时词池胶囊） ----
        self._steps_layout = QBoxLayout(QBoxLayout.LeftToRight)
        self._steps_layout.setSpacing(14)

        self.lesson_plan = QComboBox()
        self.lesson_plan.setAccessibleName("口语陪练计划")
        self.lesson_plan.setMinimumContentsLength(8)
        self.lesson_plan.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.build_lesson_button = QPushButton("生成并复制陪练包")
        self.build_lesson_button.setObjectName("primary")
        self.build_lesson_button.setCursor(Qt.PointingHandCursor)
        self.build_lesson_button.clicked.connect(lambda: self.generate_lesson(self.lesson_plan.currentData()))
        self.lesson_preview = QPlainTextEdit()
        self.lesson_preview.setReadOnly(True)
        self.lesson_preview.setMinimumHeight(140)
        self.lesson_preview.setPlaceholderText("点「生成并复制陪练包」后，将自动复制可直接发给 ChatGPT 语音聊天的熟词、目标词和陪练规则。")
        self.result_input = QPlainTextEdit()
        self.result_input.setMinimumHeight(140)
        self.result_input.setPlaceholderText("粘贴语音聊天课后返回的 JSON 总结，分别记录「独立说出」与「提示后说出」，重复粘贴自动去重。")
        self.preview_result_button = QPushButton("解析预览")
        self.preview_result_button.clicked.connect(self._preview_result)
        self.apply_result_button = QPushButton("确认回写进度")
        self.apply_result_button.setObjectName("secondary")
        self.apply_result_button.clicked.connect(self._apply_result)
        self.contract_status = QLabel()
        self.contract_status.setObjectName("banner")
        self.contract_status.setWordWrap(True)
        self.contract_status.hide()

        from PySide6.QtWidgets import QSizePolicy

        left_card, left_box = card()
        left_head = QHBoxLayout()
        b1 = QLabel("步骤 1")
        b1.setObjectName("stepBadge")
        b1.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        left_head.addWidget(b1)
        left_head.addWidget(section_title("课前 · 生成并复制陪练包"), 1)
        left_box.addLayout(left_head)
        lesson_bar = QHBoxLayout()
        lesson_bar.addWidget(self.lesson_plan, 1)
        lesson_bar.addWidget(self.build_lesson_button)
        left_box.addLayout(lesson_bar)
        self.pool_pills_row = QHBoxLayout()
        self.pool_pills_row.setSpacing(8)
        self.pill_targets = MetricPill("本次目标词义", "—", tone="violet")
        self.pill_listen_pool = MetricPill("听懂背景池", "—", tone="blue")
        self.pill_speak_pool = MetricPill("可说背景池", "—", tone="green")
        self.pool_pills_row.addWidget(self.pill_targets, 1)
        self.pool_pills_row.addWidget(self.pill_listen_pool, 1)
        self.pool_pills_row.addWidget(self.pill_speak_pool, 1)
        left_box.addLayout(self.pool_pills_row)
        left_box.addWidget(self.lesson_preview, 1)

        right_card, right_box = card()
        right_head = QHBoxLayout()
        b2 = QLabel("步骤 2")
        b2.setObjectName("stepBadge")
        b2.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        right_head.addWidget(b2)
        right_head.addWidget(section_title("课后 · 粘贴总结并核对回写"), 1)
        right_box.addLayout(right_head)
        right_box.addWidget(self.result_input, 1)
        write_bar = QHBoxLayout()
        write_bar.addWidget(self.preview_result_button)
        write_bar.addWidget(self.apply_result_button)
        write_bar.addStretch(1)
        right_box.addLayout(write_bar)

        self._steps_layout.addWidget(left_card, 1)
        self._steps_layout.addWidget(right_card, 1)
        layout.addLayout(self._steps_layout)
        layout.addWidget(self.contract_status)

        # ---- 可折叠的 ChatGPT Page 适配器（已连接自动展开，未用时不占视觉） ----
        page_card, page_box = card()
        header = QHBoxLayout()
        header.addWidget(section_title("ChatGPT Page 助教笔记（可选同步）"), 1)
        self.connect_button = QPushButton("连接 Page")
        self.connect_button.setObjectName("ghostButton")
        self.connect_button.clicked.connect(self.connect_page)
        header.addWidget(self.connect_button)
        self.sync_button = QPushButton("同步记录")
        self.sync_button.setObjectName("ghostButton")
        self.sync_button.clicked.connect(self.sync)
        header.addWidget(self.sync_button)
        self.toggle_page_btn = QPushButton("展开笔记")
        self.toggle_page_btn.setObjectName("ghostButton")
        self.toggle_page_btn.setCheckable(True)
        header.addWidget(self.toggle_page_btn)
        page_box.addLayout(header)

        self.records = QPlainTextEdit()
        self.records.setReadOnly(True)
        self.records.setMinimumHeight(110)
        self.records.setAccessibleName("已保存的手机助教学习记录")
        self.records.setPlaceholderText("暂无课后记录")
        self.records.hide()
        self.toggle_page_btn.toggled.connect(self._toggle_page_records)
        page_box.addWidget(self.records, 1)
        self.status = QLabel()
        self.status.setObjectName("muted")
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.hide()
        page_box.addWidget(self.status)
        layout.addWidget(page_card)
        layout.addStretch(1)
        self.on_show()

    def _toggle_page_records(self, checked: bool) -> None:
        self.records.setVisible(checked)
        self.toggle_page_btn.setText("收起笔记" if checked else "展开笔记")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._steps_layout is not None:
            direction = QBoxLayout.LeftToRight if event.size().width() >= 760 else QBoxLayout.TopToBottom
            self._steps_layout.setDirection(direction)

    def on_show(self) -> None:
        current_plan = self.lesson_plan.currentData()
        try:
            fill_study_plan_combo(self.lesson_plan, self.ctx.store, current_plan, all_label="全部已验证词与待学词")
        except Exception:
            pass
        self.refresh(self.page_id())

    def generate_lesson(self, document_id: int | None = None) -> dict:
        if document_id is not None:
            idx = self.lesson_plan.findData(document_id)
            if idx >= 0:
                self.lesson_plan.setCurrentIndex(idx)
        lesson = build_lesson(self.ctx.store, document_id)
        self._last_lesson = lesson
        self.lesson_preview.setPlainText(lesson["prompt_text"])
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(lesson["prompt_text"])
        self.pill_targets.set_value(str(len(lesson["targets"])))
        self.pill_listen_pool.set_value(str(len(lesson["known_listen_pool"])))
        self.pill_speak_pool.set_value(str(len(lesson["known_speak_pool"])))
        self.contract_status.setText(
            f"已生成并复制课次 {lesson['lesson_id']}：目标词义 {len(lesson['targets'])} 个 · "
            f"听懂背景熟词 {len(lesson['known_listen_pool'])} 个 · 可独立说出熟词 {len(lesson['known_speak_pool'])} 个。"
        )
        self.contract_status.show()
        return lesson

    def _preview_result(self) -> None:
        parsed = parse_lesson_result(self.result_input.toPlainText())
        preview = preview_lesson_result(self.ctx.store, parsed)
        parts = [
            f"待入账 {len(preview['ready'])} 条",
            f"重复已跳过 {len(preview['duplicates'])} 条",
            f"冲突待核对 {len(preview['conflicts'])} 条",
            f"信息不足待核对 {len(preview['needs_review'])} 条",
        ]
        if preview["warnings"]:
            parts.append("；".join(preview["warnings"]))
        self.contract_status.setText("解析预览：" + " · ".join(parts))
        self.contract_status.show()

    def _apply_result(self) -> None:
        parsed = parse_lesson_result(self.result_input.toPlainText())
        receipt = apply_lesson_result(self.ctx.store, parsed, source="coach_paste")
        indep = sum(1 for r in receipt["applied"] if r["outcome"] == "pass")
        prompted = sum(1 for r in receipt["applied"] if r["assist_type"] == "prompted")
        parts = [
            f"已入账 {len(receipt['applied'])} 条（独立说出 {indep} · 提示后说出 {prompted}）",
            f"重复幂等跳过 {len(receipt['duplicates'])} 条",
        ]
        if receipt["conflicts"]:
            parts.append(f"同键冲突 {len(receipt['conflicts'])} 条未覆盖")
        if receipt["needs_review"]:
            parts.append(f"待核对 {len(receipt['needs_review'])} 条")
        if receipt["warnings"]:
            parts.append("；".join(receipt["warnings"]))
        self.contract_status.setText("回写完成：" + " · ".join(parts))
        self.contract_status.show()

    def page_id(self) -> str:
        return self.ctx.settings.get("coach_page_id")

    def ask_page_id(self) -> str:
        page_id = self.page_id()
        url, ok = QInputDialog.getText(
            self, "连接手机助教", "粘贴手机助教使用的 ChatGPT Page 链接",
            text=f"https://chatgpt.com/space/{page_id}" if page_id else "",
        )
        if not ok:
            return ""
        try:
            return parse_page_id(url)
        except ValueError as exc:
            tell(self, str(exc), "warn")
            return ""

    def connect_page(self) -> None:
        page_id = self.ask_page_id()
        if page_id:
            self.start_sync(page_id)

    def sync(self) -> None:
        if self.page_id():
            self.start_sync(self.page_id())

    def start_sync(self, page_id: str) -> None:
        if self.sync_worker:
            return

        def fetch(worker):
            with PageTransport(cancelled=worker.cancelled) as transport:
                return page_id, read_records(transport, page_id)

        self.set_status("正在读取手机助教的 Page…", busy=True)
        worker = CallWorker(fetch, self)
        self.sync_worker = worker
        self.sync_page_id = page_id
        worker.succeeded.connect(self._received)
        worker.failed.connect(self._sync_error)
        worker.finished.connect(self._sync_finished)
        worker.start()

    def _received(self, result) -> None:
        page_id, records = result
        try:
            self.ctx.store.save_coach_records(page_id, records)
            if page_id != self.page_id():
                self.ctx.settings.set("coach_page_id", page_id)
            self.refresh(page_id)
        except Exception as exc:
            self.set_status(f"无法保存到本机：{exc}")
            return
        self.set_status(f"已同步 {len(records)} 条课后记录。")

    def _sync_error(self, error: str) -> None:
        self.set_status(f"同步失败：{error}")

    def _sync_finished(self) -> None:
        self.sync_worker.deleteLater()
        self.sync_worker = None
        self.sync_page_id = ""
        self._update_buttons()

    def send(self, document_id: int, title: str, text: str) -> bool:
        if self.send_worker or (self.sync_worker and self.sync_page_id != self.page_id()):
            tell(self, "请等当前连接完成后再发送。")
            return False
        page_id = self.page_id()
        if not page_id:
            tell(self, "请先在「口语陪练与助教记录」中连接 Page，然后发送所选段落。")
            return False

        def publish(worker):
            with PageTransport(cancelled=worker.cancelled) as transport:
                send_passage(transport, page_id, document_id, title, text)

        worker = CallWorker(publish, self)
        self.send_worker = worker
        worker.succeeded.connect(self._sent)
        worker.failed.connect(self._send_error)
        worker.finished.connect(self._send_finished)
        self._update_buttons()
        worker.start()
        return True

    def _sent(self, _result) -> None:
        self.passage_finished.emit("段落已保存到 Page。打开手机助教，请它读这张 Page 的最新待练材料。")

    def _send_error(self, error: str) -> None:
        self.passage_finished.emit(f"发送未确认：{error}")

    def _send_finished(self) -> None:
        self.send_worker.deleteLater()
        self.send_worker = None
        self._update_buttons()

    def _update_buttons(self) -> None:
        self.connect_button.setText("更换 Page" if self.page_id() else "连接 Page")
        self.connect_button.setEnabled(not self.send_worker and not self.sync_worker)
        self.sync_button.setEnabled(bool(self.page_id()) and not self.sync_worker)

    def shutdown(self) -> None:
        for worker in (self.sync_worker, self.send_worker):
            if worker:
                worker.cancel()
                worker.wait()

    def refresh(self, page_id: str) -> None:
        self._update_buttons()
        records = self.ctx.store.list_coach_records(page_id)
        days = []
        for day, entries in groupby(records, key=itemgetter("day")):
            paragraphs = "\n".join(entry["content"] for entry in entries)
            days.append(f"{day}\n{paragraphs}")
        text = "\n\n".join(days)
        if text != self.records.toPlainText():
            self.records.setPlainText(text)

    def set_status(self, text: str, *, busy: bool = False) -> None:
        self.status.setText(text)
        self.status.setVisible(bool(text))
        if busy:
            self.sync_button.setEnabled(False)
            self.connect_button.setEnabled(False)
