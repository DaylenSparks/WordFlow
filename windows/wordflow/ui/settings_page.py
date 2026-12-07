"""设置、词库、备份和快捷键说明。"""

from __future__ import annotations

import os
from contextlib import closing
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressDialog,
    QPushButton,
    QDoubleSpinBox,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wordflow.backup import BackupError, backup_database, maybe_auto_backup, restore_database
from wordflow.store import Store
from wordflow.sync import (
    EMPTY_REVISION, MAX_SNAPSHOT, PendingDownload, SyncError, SyncResult, accept_snapshot, capture_snapshot,
    normalize_endpoint, sync_progress, write_snapshot,
)
from wordflow.timeutil import now_local
from wordflow.ui.common import card, confirm, page_header, section_title, tell
from wordflow.ui.workers import CallWorker
from wordflow.vocab import export_csv, export_json, import_table


class SettingsPage(QWidget):
    sync_stopped = Signal()

    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self._sync_worker: CallWorker | None = None
        self._sync_conflict: SyncResult | None = None
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.addWidget(page_header("设置", "基础学习不需要登录，也不需要联网。"))
        self.theme = QComboBox()
        self.theme.addItem("浅色", "light")
        self.theme.addItem("深色", "dark")
        self.theme.currentIndexChanged.connect(self._theme)
        self.goal = QSpinBox()
        self.goal.setRange(1, 200)
        self.goal.valueChanged.connect(lambda value: self.ctx.settings.set("daily_new_limit", value))
        self.retention = QDoubleSpinBox()
        self.retention.setRange(0.80, 0.95)
        self.retention.setSingleStep(0.01)
        self.retention.setDecimals(2)
        self.retention.valueChanged.connect(lambda value: self.ctx.settings.set("desired_retention", f"{value:.2f}"))
        self.leech = QSpinBox()
        self.leech.setRange(4, 20)
        self.leech.valueChanged.connect(lambda value: self.ctx.settings.set("leech_threshold", value))
        self.auto_speak = QCheckBox("打开题目时自动朗读")
        self.auto_speak.toggled.connect(lambda checked: self.ctx.settings.set("auto_speak", int(checked)))
        self.voice = QComboBox()
        self.voice.currentIndexChanged.connect(self._voice)
        self.rate = QSlider()
        self.rate.setOrientation(Qt.Horizontal)
        self.rate.setRange(-5, 5)
        self.rate.valueChanged.connect(self._speech)
        self.volume = QSlider()
        self.volume.setOrientation(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.valueChanged.connect(self._speech)
        speak = QPushButton("试听 apple")
        speak.clicked.connect(self._speak)
        self.speech_label = QLabel()
        self.speech_label.setWordWrap(True)
        self.stopwords = QCheckBox("过滤常见功能词（a、the、of 等）")
        self.proper = QCheckBox("过滤专有名词")
        self.acronyms = QCheckBox("过滤全大写缩写")
        self.stopwords.toggled.connect(lambda checked: self.ctx.settings.set("filter_stopwords", int(checked)))
        self.proper.toggled.connect(lambda checked: self.ctx.settings.set("filter_proper", int(checked)))
        self.acronyms.toggled.connect(lambda checked: self.ctx.settings.set("filter_acronyms", int(checked)))
        self.reminder = QCheckBox("启动时如果有到期单词，显示提醒")
        self.reminder.toggled.connect(lambda checked: self.ctx.settings.set("reminder", int(checked)))
        preference, preference_layout = card()
        preference_layout.addWidget(section_title("学习偏好"))
        preferences = QFormLayout()
        preferences.setRowWrapPolicy(QFormLayout.WrapLongRows)
        for caption, field in (
            ("外观", self.theme),
            ("每天计划学习的新词数量", self.goal),
            ("希望记住的比例，只影响之后的复习", self.retention),
            ("遗忘达到几次后标记为多次遗忘", self.leech),
        ):
            field.setMaximumWidth(220)
            preferences.addRow(caption, field)
        preference_layout.addLayout(preferences)
        preference_layout.addWidget(self.reminder)
        preference_layout.addWidget(self.stopwords)
        preference_layout.addWidget(self.proper)
        preference_layout.addWidget(self.acronyms)
        layout.addWidget(preference)

        speech, speech_layout = card()
        speech_layout.addWidget(section_title("语音"))
        self.voice.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.voice.setMinimumContentsLength(8)
        voice_label = QLabel("英语语音")
        voice_label.setBuddy(self.voice)
        voice_row = QHBoxLayout()
        voice_row.addWidget(voice_label)
        voice_row.addWidget(self.voice, 1)
        voice_row.addWidget(speak)
        speech_layout.addLayout(voice_row)
        playback = QFormLayout()
        playback.addRow("语速", self.rate)
        playback.addRow("音量", self.volume)
        speech_layout.addLayout(playback)
        speech_layout.addWidget(self.auto_speak)
        speech_layout.addWidget(self.speech_label)
        layout.addWidget(speech)

        shortcuts = QLabel(
            "1/2/3/4 选择或评分，Space 朗读单词，Enter 确认或下一题，S 不认识，F 加入熟词本，Esc 退出当前练习。"
            "拼写输入框里按 Space 会输入空格，请用朗读按钮。"
        )
        shortcuts.setWordWrap(True)
        shortcuts_card, shortcuts_layout = card()
        shortcuts_layout.addWidget(section_title("快捷键"))
        shortcuts_layout.addWidget(shortcuts)
        data_card, data_layout = card()
        data_layout.addWidget(section_title("词库与数据"))
        self.dict_label = QLabel()
        self.dict_label.setWordWrap(True)
        data_layout.addWidget(self.dict_label)
        self.data_path = QLineEdit()
        self.data_path.setReadOnly(True)
        path_label = QLabel("学习数据库路径")
        path_label.setBuddy(self.data_path)
        data_layout.addWidget(path_label)
        data_layout.addWidget(self.data_path)
        open_dir = QPushButton("打开数据文件夹")
        open_dir.clicked.connect(lambda: os.startfile(self.ctx.data_dir))
        open_row = QHBoxLayout()
        open_row.addWidget(open_dir)
        open_row.addStretch(1)
        data_layout.addLayout(open_row)
        self.decks = QListWidget()
        self.decks.setMinimumHeight(80)
        self.decks.setMaximumHeight(120)
        self._decks_panel = QWidget()
        dp_layout = QVBoxLayout(self._decks_panel)
        dp_layout.setContentsMargins(0, 6, 0, 0)
        dp_layout.setSpacing(6)
        dp_layout.addWidget(QLabel("自定义词库"))
        dp_layout.addWidget(self.decks)
        deck_row = QHBoxLayout()
        for label, slot in (("新建词库", self._add_deck), ("删除所选词库", self._delete_deck)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            deck_row.addWidget(button)
        deck_row.addStretch(1)
        dp_layout.addLayout(deck_row)
        data_layout.addWidget(self._decks_panel)
        data_actions = QGridLayout()
        for index, (label, slot) in enumerate((
            ("导出 CSV", self._export_csv),
            ("导出 JSON", self._export_json),
            ("导入词表", self._import_table),
            ("立即备份", self._backup),
            ("恢复备份", self._restore),
        )):
            button = QPushButton(label)
            button.clicked.connect(slot)
            data_actions.addWidget(button, index // 3, index % 3)
        data_layout.addLayout(data_actions)
        note = QLabel("恢复前会先另存当前数据库。自动备份每天保留一份，最多 10 份。"
                      "备份仅含学习数据库；换电脑时也请复制数据目录下的 materials 和 screenshots 文件夹。")
        note.setWordWrap(True)
        note.setObjectName("muted")
        data_layout.addWidget(note)
        layout.addWidget(data_card)
        self._build_cloud_sync(layout)
        layout.addWidget(shortcuts_card)
        layout.addStretch(1)
        self.auto_sync_timer = QTimer(self)
        self.auto_sync_timer.timeout.connect(self.try_auto_sync)
        self.auto_sync_timer.start(60_000)
        QTimer.singleShot(0, self, self.try_auto_sync)

    def _build_cloud_sync(self, layout) -> None:
        frame, inner = card()
        inner.addWidget(section_title("云同步"))
        note = QLabel("同步三个词本、计划文字、作答记录和复习进度。原始音视频、截图、API 密钥和本机设置保存在当前设备。")
        note.setObjectName("muted")
        note.setWordWrap(True)
        inner.addWidget(note)
        fields = QFormLayout()
        self.sync_url = QLineEdit()
        self.sync_url.setPlaceholderText("https://你的服务器/sync")
        self.sync_token = QLineEdit()
        self.sync_token.setEchoMode(QLineEdit.Password)
        fields.addRow("服务器同步地址", self.sync_url)
        fields.addRow("同步密钥", self.sync_token)
        inner.addLayout(fields)
        self.auto_sync = QCheckBox("自动同步学习进度（启动、每分钟和退出时）")
        self.auto_sync.setChecked(self.ctx.settings.get("cloud_auto_sync", "1") == "1")
        self.auto_sync.toggled.connect(lambda enabled: self.ctx.settings.set("cloud_auto_sync", int(enabled)))
        inner.addWidget(self.auto_sync)
        buttons = QHBoxLayout()
        sync = QPushButton("同步学习进度")
        sync.setObjectName("primary")
        sync.clicked.connect(lambda: self._start_sync())
        export = QPushButton("导出数据文件")
        export.clicked.connect(self._export_sync_snapshot)
        restore = QPushButton("从文件恢复")
        restore.clicked.connect(self._restore_sync_snapshot)
        buttons.addWidget(sync)
        buttons.addWidget(export)
        buttons.addWidget(restore)
        buttons.addStretch(1)
        inner.addLayout(buttons)
        self.sync_status = QLabel()
        self.sync_status.setWordWrap(True)
        self.sync_status.setObjectName("muted")
        inner.addWidget(self.sync_status)
        self.sync_choices = QWidget()
        row = QHBoxLayout(self.sync_choices)
        row.setContentsMargins(0, 0, 0, 0)
        self.sync_use_local = QPushButton("采用本机进度")
        self.sync_use_remote = QPushButton("采用云端进度")
        self.sync_use_local.clicked.connect(lambda: self._resolve_sync("local"))
        self.sync_use_remote.clicked.connect(lambda: self._resolve_sync("remote"))
        row.addWidget(self.sync_use_local)
        row.addWidget(self.sync_use_remote)
        row.addStretch(1)
        inner.addWidget(self.sync_choices)
        self.sync_choices.hide()
        layout.addWidget(frame)

    def on_show(self) -> None:
        self.sync_url.setText(self.ctx.settings.get("cloud_sync_url", ""))
        self.sync_token.setText(self.ctx.settings.get("cloud_sync_token", ""))
        self._set_combo(self.theme, self.ctx.settings.get("theme", "light"))
        self.goal.blockSignals(True)
        self.goal.setValue(self.ctx.settings.integer("daily_new_limit", 20))
        self.goal.blockSignals(False)
        self.retention.blockSignals(True)
        self.retention.setValue(self.ctx.settings.real("desired_retention", 0.9))
        self.retention.blockSignals(False)
        self.leech.blockSignals(True)
        self.leech.setValue(self.ctx.settings.integer("leech_threshold", 8))
        self.leech.blockSignals(False)
        self.auto_speak.setChecked(self.ctx.settings.flag("auto_speak"))
        self.stopwords.setChecked(self.ctx.settings.flag("filter_stopwords"))
        self.proper.setChecked(self.ctx.settings.flag("filter_proper"))
        self.acronyms.setChecked(self.ctx.settings.flag("filter_acronyms"))
        self.reminder.setChecked(self.ctx.settings.flag("reminder"))
        self.rate.blockSignals(True)
        self.volume.blockSignals(True)
        self.rate.setValue(self.ctx.settings.integer("speech_rate", 0))
        self.volume.setValue(self.ctx.settings.integer("speech_volume", 80))
        self.rate.blockSignals(False)
        self.volume.blockSignals(False)
        self.voice.blockSignals(True)
        self.voice.clear()
        for item in self.ctx.speech.english_voices():
            self.voice.addItem(f"{item['name']} ({item['language']})", item["language"])
        if self.voice.count() == 0:
            self.voice.addItem("没有英语语音", "")
        self._set_combo(self.voice, self.ctx.settings.get("voice_pref", "en-US"))
        self.voice.blockSignals(False)
        self.speech_label.setText(self.ctx.speech.error or f"可用英语语音 {self.ctx.speech.english_voices().__len__()} 个。")
        if self.ctx.dictionary.available:
            self.dict_label.setText(f"本地词典已加载 {self.ctx.dictionary.entry_count} 个词条")
            self.dict_label.setToolTip(str(self.ctx.dictionary.path))
        else:
            self.dict_label.setText(f"本地词典未加载。{self.ctx.dictionary.error}")
            self.dict_label.setToolTip("")
        self.data_path.setText(str(self.ctx.db_path))
        self.data_path.setCursorPosition(0)
        self.data_path.setToolTip(str(self.ctx.db_path))
        self.decks.clear()
        decks = self.ctx.store.list_decks()
        custom_decks = [d for d in decks if not d.get("is_default")]
        for deck in decks:
            suffix = "（默认）" if deck["is_default"] else ""
            self.decks.addItem(f"{deck['id']}|{deck['name']}{suffix}")
        self._decks_panel.setVisible(bool(custom_decks))

    def _set_combo(self, combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index < 0:
            index = 0
        combo.setCurrentIndex(index)

    def _theme(self) -> None:
        self.navigator.apply_theme(self.theme.currentData())

    def _voice(self) -> None:
        value = self.voice.currentData()
        if value:
            self.ctx.settings.set("voice_pref", value)
            self.ctx.apply_speech()

    def _speech(self) -> None:
        self.ctx.settings.set("speech_rate", self.rate.value())
        self.ctx.settings.set("speech_volume", self.volume.value())
        self.ctx.apply_speech()

    def _speak(self) -> None:
        self.ctx.apply_speech()
        ok, message = self.ctx.speech.speak("apple")
        if not ok:
            tell(self, message, "warn")

    def _add_deck(self) -> None:
        name, ok = QInputDialog.getText(self, "新建词库", "词库名称")
        if not ok or not name.strip():
            return
        try:
            self.ctx.store.create_deck(name.strip())
        except Exception as exc:
            tell(self, f"没有建成：{exc}", "warn")
            return
        self.on_show()

    def _delete_deck(self) -> None:
        current = self.decks.currentItem()
        if current is None:
            return
        deck_id = int(current.text().split("|", 1)[0])
        if confirm(self, "删除这个词库？单词本身和学习记录都会保留。"):
            self.ctx.store.delete_deck(deck_id)
            self.on_show()

    def _export_csv(self) -> None:
        path, _filter = QFileDialog.getSaveFileName(self, "导出 CSV", "wordflow.csv", "CSV (*.csv)")
        if path:
            rows = self.ctx.store.export_rows()
            export_csv(path, rows)
            tell(self, f"已导出 {len(rows)} 行。")

    def _export_json(self) -> None:
        path, _filter = QFileDialog.getSaveFileName(self, "导出 JSON", "wordflow.json", "JSON (*.json)")
        if path:
            rows = self.ctx.store.export_rows()
            export_json(path, rows)
            tell(self, f"已导出 {len(rows)} 行。")

    def _import_table(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(self, "导入词表", "", "词表 (*.csv *.json)")
        if not path:
            return
        try:
            result = import_table(self.ctx.store, self.ctx.dictionary, path)
        except Exception as exc:
            tell(self, f"导入失败：{exc}", "error")
            return
        tell(self, f"新增 {result['added']}，更新 {result['updated']}，无法识别 {result['invalid']}。")

    def _backup(self) -> None:
        default = str(self.ctx.backup_path / f"wordflow-{now_local().strftime('%Y%m%d-%H%M%S')}.db")
        path, _filter = QFileDialog.getSaveFileName(self, "备份数据库", default, "数据库 (*.db)")
        if not path:
            return
        try:
            backup_database(self.ctx.store, path)
        except BackupError as exc:
            tell(self, str(exc), "error")
            return
        tell(self, f"备份已保存到：\n{path}")

    def _export_sync_snapshot(self) -> None:
        path, _filter = QFileDialog.getSaveFileName(
            self, "导出学习数据文件", str(self.ctx.backup_path / "wordflow-study.json"), "学习数据 (*.json)"
        )
        if path:
            try:
                destination = Path(path)
                if destination.suffix.lower() != ".json" or destination.resolve() == self.ctx.db_path.resolve():
                    raise SyncError("请选择以 .json 结尾的独立文件。")
                write_snapshot(destination, capture_snapshot(self.ctx.store))
            except (OSError, SyncError) as exc:
                self.sync_status.setText(f"导出失败。{exc}")
            else:
                self.sync_status.setText(f"已导出学习数据到 {destination}。")

    def _restore_sync_snapshot(self) -> None:
        if any(worker.isRunning() for worker in self.navigator.findChildren(CallWorker)):
            self.sync_status.setText("后台任务仍在运行，请在结束后恢复。")
            return
        path, _filter = QFileDialog.getOpenFileName(
            self, "选择学习数据文件", str(self.ctx.backup_path), "学习数据 (*.json)"
        )
        if not path or not confirm(self, "学习数据文件会替换本机的词本和进度。当前进度会先留档。确定恢复吗？"):
            return
        store = self.ctx.store
        try:
            with Path(path).open("rb") as handle:
                data = handle.read(MAX_SNAPSHOT + 1)
            with store.tx():
                accept_snapshot(store, data, capture_snapshot(store).revision, self.ctx.backup_path)
                self.ctx.settings.set("cloud_sync_revision", "")
        except (OSError, SyncError) as exc:
            self.sync_status.setText(f"恢复失败。{exc}")
            return
        self._sync_conflict = None
        self.sync_choices.hide()
        self._reload_after_sync()
        self.sync_status.setText("已从学习数据文件恢复进度。")

    def _resolve_sync(self, choice: str) -> None:
        conflict = self._sync_conflict
        if not conflict:
            return
        label = "本机进度替换云端进度" if choice == "local" else "云端进度替换本机进度"
        if confirm(self, f"确定{label}吗？被替换的版本会保留一份学习数据文件。"):
            self._start_sync(choice, conflict)

    def _start_sync(self, choice: str = "", conflict: SyncResult | None = None) -> None:
        if self.sync_in_progress() or any(worker.isRunning() for worker in self.navigator.findChildren(CallWorker)):
            self.sync_status.setText("后台任务仍在运行，请在结束后同步。")
            return
        try:
            url = normalize_endpoint(self.sync_url.text())
        except SyncError as exc:
            self.sync_status.setText(str(exc))
            return
        token = self.sync_token.text().strip()
        settings = self.ctx.settings
        previous_url = settings.get("cloud_sync_url", "")
        if previous_url and url != previous_url and token == settings.get("cloud_sync_token", ""):
            self.sync_token.clear()
            self.sync_status.setText("服务器地址已更改，请输入该服务器的同步密钥。")
            return
        if not token:
            self.sync_status.setText("请输入同步密钥。")
            return
        if choice and url != previous_url:
            self.sync_choices.hide()
            self.sync_status.setText("服务器地址已更改，请重新同步。")
            return
        with self.ctx.store.tx():
            if url != previous_url:
                settings.set("cloud_sync_revision", "")
            settings.set("cloud_sync_url", url)
            settings.set("cloud_sync_token", token)
        self.sync_url.setText(url)
        self.sync_token.setModified(False)
        self.sync_choices.hide()
        self._run_sync(url, token, choice=choice, conflict=conflict)

    def try_auto_sync(self) -> bool:
        if (not self.auto_sync.isChecked() or self.sync_in_progress() or self._sync_conflict
                or any(worker.isRunning() for worker in self.navigator.findChildren(CallWorker))):
            return False
        url = self.ctx.settings.get("cloud_sync_url")
        token = self.ctx.settings.get("cloud_sync_token")
        if not url or not token:
            return False
        self._run_sync(url, token, automatic=True)
        return True

    def _run_sync(self, url: str, token: str, *, choice: str = "", conflict: SyncResult | None = None,
                  automatic: bool = False) -> None:
        self.sync_status.setText("正在同步学习进度…")
        db_path, backup_path = self.ctx.db_path, self.ctx.backup_path

        def run(_worker):
            with closing(Store.open_existing(db_path)) as store:
                return sync_progress(store, url, token, backup_path, choice=choice, conflict=conflict,
                                     defer_download=automatic)

        worker = CallWorker(run, self)
        self._sync_worker = worker
        worker.succeeded.connect(self._sync_finished)
        worker.failed.connect(self._sync_failed)
        worker.finished.connect(self._sync_stopped)
        if not automatic:
            progress = QProgressDialog("正在同步学习进度…", "", 0, 0, self)
            progress.setCancelButton(None)
            progress.setWindowModality(Qt.ApplicationModal)
            progress.setWindowFlags(Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
            progress.setWindowTitle("云同步")
            progress.setMinimumDuration(0)
            worker.finished.connect(progress.close)
            worker.finished.connect(progress.deleteLater)
            progress.show()
            progress.setValue(0)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def sync_in_progress(self) -> bool:
        return self._sync_worker is not None

    def _sync_stopped(self) -> None:
        self._sync_worker = None
        self.sync_stopped.emit()

    def _sync_failed(self, message: str) -> None:
        self._sync_conflict = None
        self.sync_status.setText(f"同步失败。{message}")
        self.navigator.settings_button.setText("设置 · 同步失败")

    def _reload_after_sync(self) -> None:
        for key in ("placement", "learn", "review"):
            self.navigator.pages[key].reset_after_restore()
        self.on_show()

    def _sync_finished(self, result: SyncResult | PendingDownload) -> None:
        refresh_route = None
        if isinstance(result, PendingDownload):
            route = self.navigator.current_route
            pages = self.navigator.pages
            if (QApplication.activeModalWidget() or route in {"reader", "shadowing", "import", "assistant", "coach"}
                    or any(pages[key].study_widget for key in ("placement", "learn", "review"))
                    or any(w != self._sync_worker and w.isRunning() for w in self.navigator.findChildren(CallWorker))
                    or (route == "settings" and (self.sync_url.isModified() or self.sync_token.isModified()))):
                self.sync_status.setText("云端有新进度，结束当前操作后会自动重试。")
                return
            try:
                revision = accept_snapshot(self.ctx.store, result.snapshot.data, result.expected_local,
                                           self.ctx.backup_path, remember=True)
            except (OSError, SyncError) as exc:
                self._sync_failed(str(exc))
                return
            result = SyncResult("downloaded", revision, revision)
            if route and route != "settings":
                refresh_route = route
        self._sync_conflict = result if result.action == "conflict" else None
        if result.action == "downloaded":
            self._reload_after_sync()
            if refresh_route:
                self.navigator.go(refresh_route)
        if result.action == "conflict":
            self.sync_use_local.setVisible(result.local != EMPTY_REVISION)
            self.sync_use_remote.setVisible(result.remote != EMPTY_REVISION)
            self.sync_choices.show()
            message = "本机和云端的数据版本不一致。请选择要采用的进度，另一份会保留为备份。"
            self.navigator.settings_button.setText("设置 · 同步冲突")
        else:
            self.navigator.settings_button.setText("设置")
            message = {"downloaded": "已从云端同步学习进度。", "uploaded": "已把学习进度上传到云端。",
                       "current": "本机和云端的学习进度一致。"}[result.action]
        self.sync_status.setText(message)

    def _restore(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(self, "选择备份", str(self.ctx.backup_path), "数据库 (*.db)")
        if not path:
            return
        if not confirm(self, "恢复会替换当前学习数据。开始前会先自动保留一份当前数据。确定继续？"):
            return
        if any(worker.isRunning() for worker in self.navigator.findChildren(CallWorker)):
            tell(self, "后台任务正在运行。请在任务结束后恢复备份。", "warn")
            return
        try:
            safety = restore_database(self.ctx.store, path, self.ctx.db_path, self.ctx.backup_path)
        except Exception as exc:
            tell(self, f"恢复失败。\n{exc}", "error")
            return
        self.ctx.reopen_store()
        self.ctx.apply_speech()
        self.navigator.apply_theme(self.ctx.settings.get("theme", "light"))
        for key in ("placement", "learn", "review"):
            self.navigator.pages[key].reset_after_restore()
        self.on_show()
        tell(self, f"已经恢复。恢复前的数据在：\n{safety}")

    def maybe_backup(self) -> None:
        try:
            maybe_auto_backup(self.ctx.store, self.ctx.backup_path)
        except Exception:
            pass
