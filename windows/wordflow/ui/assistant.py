"""模型接入与在线授权设置（归属 AI助教 -> 模型接入）。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from wordflow.ai import AIError, configured_client
from wordflow.ui.common import card, page_header, section_title
from wordflow.ui.model_connection import ModelConnection
from wordflow.ui.workers import CallWorker


class AssistantPage(QWidget):
    """聚焦模型服务商接入、密钥保存、连通性测试与显式在线授权。"""

    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self.worker: CallWorker | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)

        host = QWidget()
        host.setMaximumWidth(820)
        layout = QVBoxLayout(host)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        layout.addWidget(
            page_header(
                "模型接入",
                "配置外部模型服务商与 API Key，用于导入音视频/截图时可选生成中文译文与例句。基础背词完全离线可用。",
            )
        )

        # 1) 模型连接卡片
        conn_card, conn_box = card()
        conn_box.setContentsMargins(14, 14, 14, 14)
        conn_box.setSpacing(10)
        conn_box.addWidget(section_title("服务商与 API Key"))
        self.connection = ModelConnection(self.ctx)
        self.provider = self.connection.provider
        self.base_url = self.connection.base_url
        self.api_key = self.connection.api_key
        self.model = self.connection.model
        self.connection.test.clicked.connect(self._ping)
        self.connection.saved.connect(self._sync_material_consent)
        conn_box.addWidget(self.connection)

        self.test_status = QLabel()
        self.test_status.setObjectName("banner")
        self.test_status.setWordWrap(True)
        self.test_status.hide()
        conn_box.addWidget(self.test_status)
        layout.addWidget(conn_card)

        # 2) 隐私与在线授权卡片
        consent_card, consent_box = card()
        consent_box.setContentsMargins(20, 16, 20, 16)
        consent_box.setSpacing(10)
        consent_box.addWidget(section_title("在线授权与隐私边界"))

        self.enabled = QCheckBox("启用在线模型服务")
        self.consent = QCheckBox("允许将所选英文内容发送给当前配置的模型服务")
        self.material_consent = QCheckBox("导入素材时自动生成中文参考译文与例句")
        self.enabled.toggled.connect(self._save_flags)
        self.consent.toggled.connect(self._save_flags)
        self.material_consent.toggled.connect(self._save_flags)

        consent_box.addWidget(self.enabled)
        consent_box.addWidget(self.consent)
        consent_box.addWidget(self.material_consent)

        material_note = QLabel(
            "安全说明：原始音视频、截图与学习数据库始终留在本机，仅发送转写英文或目标词；"
            "在线词义消歧默认关闭，不会未经确认覆盖你的词义进度。"
        )
        material_note.setWordWrap(True)
        material_note.setObjectName("muted")
        consent_box.addWidget(material_note)
        layout.addWidget(consent_card)

        layout.addStretch(1)
        outer.addWidget(host)
        outer.addStretch(1)

    def on_show(self) -> None:
        self.connection.reload()
        for box, key in (
            (self.enabled, "ai_enabled"),
            (self.consent, "ai_consent"),
            (self.material_consent, "ai_material_consent"),
        ):
            box.blockSignals(True)
            box.setChecked(self.ctx.settings.flag(key))
            box.blockSignals(False)

    def _save_flags(self) -> None:
        self.ctx.settings.set("ai_enabled", int(self.enabled.isChecked()))
        self.ctx.settings.set("ai_consent", int(self.consent.isChecked()))
        self.ctx.settings.set("ai_material_consent", int(self.material_consent.isChecked()))

    def _sync_material_consent(self) -> None:
        self.material_consent.blockSignals(True)
        self.material_consent.setChecked(self.ctx.settings.flag("ai_material_consent"))
        self.material_consent.blockSignals(False)

    def _ping(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        self.connection.save()
        try:
            client = configured_client(self.ctx.settings)
        except AIError as exc:
            self.test_status.setText(str(exc))
            self.test_status.show()
            return
        self.test_status.setText("正在测试连接…")
        self.test_status.show()
        self.connection.test.setEnabled(False)

        def job(_worker):
            return client.complete("你是连接测试。", "只回复 OK。", timeout=12)

        self.worker = CallWorker(job, self)
        self.worker.succeeded.connect(self._ping_ok)
        self.worker.failed.connect(self._ping_fail)
        self.worker.finished.connect(lambda: self.connection.test.setEnabled(True))
        self.worker.start()

    def _ping_ok(self, reply: str) -> None:
        self.test_status.setText(f"连接成功（模型返回：{reply.strip()[:40]}）。")
        self.test_status.show()

    def _ping_fail(self, message: str) -> None:
        self.test_status.setText(f"连接失败：{message}")
        self.test_status.show()

    def cancel_talk_on_close(self) -> bool:
        return False

    def shutdown(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1500)
