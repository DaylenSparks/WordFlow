"""在线助手和素材导入共用的模型连接设置。"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from wordflow.ai import PROVIDERS, active_provider, provider_connection, save_provider_connection


class ModelConnection(QWidget):
    saved = Signal()

    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.provider = QComboBox()
        self.provider.setAccessibleName("AI 服务商")
        self.provider.setMinimumContentsLength(6)
        self.provider.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for key, preset in PROVIDERS.items():
            self.provider.addItem(preset.name, key)
        self.api_key = QLineEdit()
        self.api_key.setAccessibleName("API Key")
        self.api_key.setEchoMode(QLineEdit.Password)
        self.api_key.setPlaceholderText("API Key")
        self.test = QPushButton("测试连接")
        self.test.setToolTip("发送固定测试文字，不使用学习材料")
        self.advanced = QPushButton("模型设置")
        self.advanced.setCheckable(True)
        row = QHBoxLayout()
        provider_label = QLabel("模型服务商")
        provider_label.setBuddy(self.provider)
        row.addWidget(provider_label)
        row.addWidget(self.provider, 1)
        row.addWidget(self.advanced)
        row.addWidget(self.test)
        layout.addLayout(row)
        key_row = QHBoxLayout()
        key_label = QLabel("API Key")
        key_label.setBuddy(self.api_key)
        self.save_key = QPushButton("保存密钥")
        self.save_key.clicked.connect(self._save_key)
        key_row.addWidget(key_label)
        key_row.addWidget(self.api_key, 1)
        key_row.addWidget(self.save_key)
        layout.addLayout(key_row)
        self.key_status = QLabel()
        self.key_status.setObjectName("muted")
        self.key_status.setWordWrap(True)
        self.key_status.hide()
        self.api_key.textChanged.connect(self.key_status.hide)
        layout.addWidget(self.key_status)
        self.details = QWidget()
        options = QHBoxLayout(self.details)
        options.setContentsMargins(0, 0, 0, 0)
        self.base_url = QLineEdit()
        self.base_url.setAccessibleName("服务地址")
        self.base_url.setPlaceholderText("服务地址，例如 http://127.0.0.1:11434/v1")
        self.model = QLineEdit()
        self.model.setAccessibleName("模型名称")
        self.model.setPlaceholderText("模型名称")
        options.addWidget(self.base_url, 2)
        options.addWidget(self.model, 1)
        layout.addWidget(self.details)
        self.advanced.toggled.connect(self.details.setVisible)
        self.provider.currentIndexChanged.connect(self._change_provider)
        for box in (self.base_url, self.model, self.api_key):
            box.editingFinished.connect(self.save)
        self.reload()

    def reload(self) -> None:
        provider = active_provider(self.ctx.settings)
        self.provider.blockSignals(True)
        self.provider.setCurrentIndex(self.provider.findData(provider))
        self.provider.blockSignals(False)
        self._load_fields()

    def _load_fields(self) -> None:
        self.key_status.hide()
        provider = self.provider.currentData()
        config = provider_connection(self.ctx.settings, provider)
        self.base_url.setReadOnly(provider != "custom")
        self.base_url.setText(config.base_url)
        self.model.setText(config.model)
        self.api_key.setText(config.api_key)
        self.api_key.setPlaceholderText("API Key（本地服务可留空）" if provider == "custom" else "API Key")
        self.advanced.setChecked(provider == "custom")
        self.details.setVisible(self.advanced.isChecked())

    def _change_provider(self) -> None:
        self._load_fields()
        self.save()

    def _save_key(self) -> None:
        self.save()
        self.key_status.setText("密钥已保存到本机。" if self.api_key.text() else "当前服务商未设置密钥。")
        self.key_status.show()

    def save(self) -> None:
        config = save_provider_connection(
            self.ctx.settings, self.provider.currentData(), self.base_url.text(), self.model.text(), self.api_key.text()
        )
        self.api_key.setText(config.api_key)
        self.saved.emit()
