"""添加、编辑和点词卡片。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from wordflow.ai import AIError, client_from_settings, explain_prompt
from wordflow.collocation import phrases_in_sentences
from wordflow.constants import ABILITY_LISTEN, ABILITY_READ, ABILITY_SPEAK, AUDIO_SOURCE_LABELS, STATUS_LABELS
from wordflow.sense_matcher import candidate_senses_for_occurrence
from wordflow.ui.common import card, format_phonetic, section_title, tell
from wordflow.ui.workers import CallWorker
from wordflow.vocab import add_manual_word, batch_add, save_word_edit

_STATUSES = [
    ("learning", "学习中（在学本）"),
    ("reviewing", "复习中（在学本）"),
    ("mastered", "已掌握（熟词本）"),
    ("pending", "待确认"),
    ("untested", "未测试"),
]


class WordDialog(QDialog):
    def __init__(self, ctx, word_id: int | None = None, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.word_id = word_id
        self.detail = ctx.store.word_detail(word_id) if word_id else None
        self.setWindowTitle("编辑单词" if word_id else "添加单词")
        self.setMinimumSize(680, 560)
        self.resize(840, 680)
        self.lemma = QLineEdit()
        self.lookup_button = QPushButton("从词典补齐")
        self.lookup_button.setObjectName("secondary")
        self.lookup_button.clicked.connect(self._lookup)
        self.phonetic = QLineEdit()
        self.phonetic.setPlaceholderText("IPA 音标，例如 əˈkaʊnt")
        self.notes = QTextEdit()
        self.notes.setPlaceholderText("可选，记录记忆线索、易混词或搭配笔记…")
        self.notes.setFixedHeight(72)
        self.example = QLineEdit()
        self.example.setPlaceholderText("可选，补充一条自己的英文例句")
        self.status = QComboBox()
        for key, label in _STATUSES:
            self.status.addItem(label, key)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["主", "词性", "中文释义", "英文释义"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(True)
        self.table.setTextElideMode(Qt.ElideNone)
        self.table.setMinimumHeight(220)
        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 46)
        self.table.setColumnWidth(1, 64)
        self.table.itemChanged.connect(lambda _item: self._fit_table_rows())

        self.deck_box = QHBoxLayout()
        self.deck_box.setContentsMargins(0, 0, 0, 0)
        self.deck_box.setSpacing(14)
        self.deck_checks: list[tuple[int, QCheckBox]] = []
        self._build()
        if self.detail:
            self._fill()
        else:
            self._add_sense_row(True, "", "", "")
            self._check_default_decks()
        self._fit_table_rows()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        # 1) 顶部词头、音标与状态紧凑卡
        meta_card, meta_box = card()
        meta_box.setContentsMargins(16, 12, 16, 12)
        meta_box.setSpacing(10)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        lemma_row = QHBoxLayout()
        lemma_row.setContentsMargins(0, 0, 0, 0)
        lemma_row.setSpacing(8)
        lemma_row.addWidget(self.lemma, 1)
        lemma_row.addWidget(self.lookup_button)
        grid.addWidget(QLabel("单词"), 0, 0)
        grid.addLayout(lemma_row, 0, 1, 1, 3)
        grid.addWidget(QLabel("音标"), 1, 0)
        grid.addWidget(self.phonetic, 1, 1)
        grid.addWidget(QLabel("状态"), 1, 2)
        grid.addWidget(self.status, 1, 3)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        meta_box.addLayout(grid)
        layout.addWidget(meta_card)

        # 2) 主体：宽敞的义项编辑卡（占据主要垂直空间）
        senses_card, senses_box = card()
        senses_box.setContentsMargins(16, 14, 16, 14)
        senses_box.setSpacing(10)
        s_head = QHBoxLayout()
        s_head.setSpacing(8)
        s_head.addWidget(section_title("义项（双击单元格可直接编辑）"), 1)
        add_row = QPushButton("+ 添加义项")
        add_row.setObjectName("secondary")
        remove_row = QPushButton("删除选中")
        remove_row.setObjectName("dangerGhost")
        restore = QPushButton("恢复词典释义")
        restore.setObjectName("ghostButton")
        add_row.clicked.connect(lambda: self._add_sense_row(False, "", "", ""))
        remove_row.clicked.connect(self._remove_row)
        restore.clicked.connect(self._restore)
        s_head.addWidget(add_row)
        s_head.addWidget(remove_row)
        s_head.addWidget(restore)
        senses_box.addLayout(s_head)
        senses_box.addWidget(self.table, 1)
        layout.addWidget(senses_card, 1)

        # 3) 底部辅助信息卡（例句与个人笔记并排，不挤压义项表）
        extra_card, extra_box = card()
        extra_box.setContentsMargins(16, 12, 16, 12)
        extra_box.setSpacing(10)

        ex_row = QHBoxLayout()
        ex_row.setSpacing(8)
        ex_lbl = QLabel("例句")
        ex_lbl.setObjectName("sectionTitle")
        explain = QPushButton("在线解释例句")
        explain.setObjectName("ghostButton")
        explain.clicked.connect(self._explain)
        ex_row.addWidget(ex_lbl)
        ex_row.addWidget(self.example, 1)
        ex_row.addWidget(explain)
        extra_box.addLayout(ex_row)

        self.examples_preview = QLabel()
        self.examples_preview.setWordWrap(True)
        self.examples_preview.setObjectName("muted")
        self.examples_preview.hide()
        extra_box.addWidget(self.examples_preview)

        self.phrases = QLabel()
        self.phrases.setWordWrap(True)
        self.phrases.setObjectName("muted")
        self.phrases.hide()
        extra_box.addWidget(self.phrases)

        self.ai_note = QLabel()
        self.ai_note.setWordWrap(True)
        self.ai_note.setObjectName("banner")
        self.ai_note.hide()
        extra_box.addWidget(self.ai_note)

        note_lbl = QLabel("个人笔记")
        note_lbl.setObjectName("sectionTitle")
        extra_box.addWidget(note_lbl)
        extra_box.addWidget(self.notes)

        decks = self.ctx.store.list_decks()
        custom_decks = [d for d in decks if not d.get("is_default")]
        self.deck_host = QWidget()
        deck_wrap = QHBoxLayout(self.deck_host)
        deck_wrap.setContentsMargins(0, 0, 0, 0)
        deck_wrap.setSpacing(10)
        deck_wrap.addWidget(QLabel("所属词库"))
        for deck in decks:
            box = QCheckBox(deck["name"])
            self.deck_box.addWidget(box)
            self.deck_checks.append((deck["id"], box))
        self.deck_box.addStretch(1)
        deck_wrap.addLayout(self.deck_box, 1)
        self.deck_host.setVisible(bool(custom_decks))
        extra_box.addWidget(self.deck_host)
        layout.addWidget(extra_card)

        # 4) 底栏：来源与中文化保存/取消按钮
        footer = QHBoxLayout()
        footer.setSpacing(10)
        meta_parts: list[str] = []
        if self.detail:
            source = "；".join(f"{item['title']} ×{item['frequency']}" for item in self.detail["sources"]) or "手动添加"
            meta_parts.append("来源：" + source)
            if self.detail["errors"]:
                latest = self.detail["errors"][0]
                meta_parts.append(f"最近答错：{latest['chosen_gloss'] or '未作答'}")
        else:
            meta_parts.append("留空的释义会标记为待补充，不会自动编造。")
        source_label = QLabel("  ·  ".join(meta_parts))
        source_label.setObjectName("muted")
        source_label.setWordWrap(True)
        footer.addWidget(source_label, 1)

        if self.word_id is not None:
            for label, book in (("加入在学本", "studying"), ("加入熟词本", "mastered")):
                button = QPushButton(label)
                button.setObjectName("secondary")
                button.setToolTip(f"保存当前修改并{label}")
                button.clicked.connect(lambda _checked=False, target=book: self._save(book=target))
                footer.addWidget(button)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("保存")
        save_btn.setObjectName("primary")
        save_btn.setMinimumWidth(96)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._save)
        footer.addWidget(cancel_btn)
        footer.addWidget(save_btn)
        layout.addLayout(footer)

    def _fit_table_rows(self) -> None:
        self.table.resizeRowsToContents()
        for row in range(self.table.rowCount()):
            if self.table.rowHeight(row) < 46:
                self.table.setRowHeight(row, 46)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_table_rows()

    def _fill(self) -> None:
        word = self.detail["word"]
        state = self.detail["state"]
        self.lemma.setText(word["display"] or word["lemma"])
        self.lemma.setReadOnly(True)
        self.lookup_button.setEnabled(False)
        self.phonetic.setText(word["phonetic"] or "")
        self.notes.setPlainText(state["notes"] or "")
        sentences = [row["sentence"] for row in self.detail["examples"] if (row.get("sentence") or "").strip()]
        if sentences:
            shown = "  |  ".join(sentences[:2])
            self.examples_preview.setText("已有例句：" + shown)
            self.examples_preview.show()
        found = phrases_in_sentences(word["lemma"], sentences)
        if found:
            self.phrases.setText("常见搭配：" + "；".join(found))
            self.phrases.show()
        index = self.status.findData(state["status"])
        if index >= 0:
            self.status.setCurrentIndex(index)
        senses = self.detail["senses"]
        if not senses:
            self._add_sense_row(True, "", "", "")
        for sense in senses:
            self._add_sense_row(bool(sense["is_primary"]), sense["pos"] or "", sense["gloss_zh"], sense["gloss_en"] or "")
        selected = set(self.detail["decks"])
        for deck_id, box in self.deck_checks:
            box.setChecked(deck_id in selected)
        self._fit_table_rows()

    def _check_default_decks(self) -> None:
        for deck in self.ctx.store.list_decks():
            if deck["is_default"]:
                for deck_id, box in self.deck_checks:
                    if deck_id == deck["id"]:
                        box.setChecked(True)

    def _add_sense_row(self, primary: bool, pos: str, gloss: str, gloss_en: str) -> None:
        self.table.blockSignals(True)
        row = self.table.rowCount()
        self.table.insertRow(row)
        flag = QTableWidgetItem()
        flag.setFlags(flag.flags() | Qt.ItemIsUserCheckable)
        flag.setCheckState(Qt.Checked if primary else Qt.Unchecked)
        self.table.setItem(row, 0, flag)
        self.table.setItem(row, 1, QTableWidgetItem(pos))
        self.table.setItem(row, 2, QTableWidgetItem(gloss))
        self.table.setItem(row, 3, QTableWidgetItem(gloss_en))
        self.table.blockSignals(False)
        self._fit_table_rows()

    def _remove_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)

    def _explain(self) -> None:
        if getattr(self, "_ai_worker", None) and self._ai_worker.isRunning():
            return
        lemma = self.lemma.text().strip()
        sentence = self.example.text().strip()
        if not sentence and self.detail and self.detail["examples"]:
            sentence = self.detail["examples"][0]["sentence"]
        gloss = ""
        if self.table.rowCount() and self.table.item(0, 2):
            gloss = self.table.item(0, 2).text().strip()
        try:
            client = client_from_settings(self.ctx.settings)
            system, user = explain_prompt(lemma, sentence, gloss)
        except AIError as exc:
            tell(self, str(exc), "warn")
            return
        self.ai_note.setText("正在请求模型…")
        self.ai_note.show()

        def job(_worker):
            return client.complete(system, user)

        self._ai_worker = CallWorker(job, self)
        self._ai_worker.succeeded.connect(lambda text: self._explain_done(lemma, sentence, text, client.model))
        self._ai_worker.failed.connect(lambda message: tell(self, message, "error"))
        self._ai_worker.start()

    def _explain_done(self, lemma: str, sentence: str, text: str, model: str) -> None:
        self.ai_note.setText("在线参考（不写入释义）：" + text)
        self.ai_note.show()
        word_id = self.detail["word"]["id"] if self.detail else None
        self.ctx.store.add_ai_record(
            kind="explain",
            title=lemma,
            preview=sentence,
            content=text,
            model=model,
            word_id=word_id,
        )

    def _lookup(self) -> None:
        token = self.lemma.text().strip()
        if not token:
            tell(self, "请先输入英文单词。", "warn")
            return
        if not self.ctx.dictionary.available:
            tell(self, "本地词典还没有就绪，可以手动填写，或稍后运行词典下载脚本。", "warn")
            return
        lemma = self.ctx.dictionary.resolve_lemma(token)
        entry = self.ctx.dictionary.lookup(lemma) or self.ctx.dictionary.lookup(token)
        if entry is None or not entry.senses:
            tell(self, "词典里没有这个单词的可靠释义。可以留空保存为待补充，也可以自己填写。")
            if entry and entry.phonetic and not self.phonetic.text().strip():
                self.phonetic.setText(entry.phonetic)
            return
        if entry.phonetic and not self.phonetic.text().strip():
            self.phonetic.setText(entry.phonetic)
        if self.table.rowCount() == 1 and not self.table.item(0, 2).text().strip():
            self.table.removeRow(0)
        if self.table.rowCount() == 0:
            for index, sense in enumerate(entry.senses):
                self._add_sense_row(index == 0, sense.pos, sense.gloss_zh, sense.gloss_en)

    def _restore(self) -> None:
        token = self.lemma.text().strip()
        lemma = (token if self.detail is None else self.detail["word"]["lemma"]).strip().lower()
        from wordflow.basic850_lexicon import BASIC850_LEXICON

        if lemma in BASIC850_LEXICON:
            item = BASIC850_LEXICON[lemma]
            self.table.setRowCount(0)
            for index, (pos, zh, en) in enumerate(item["senses"]):
                self._add_sense_row(index == 0, pos, zh, en)
            if item.get("phonetic"):
                self.phonetic.setText(item["phonetic"])
            return
        entry = None
        if self.ctx.dictionary.available and token:
            entry = self.ctx.dictionary.lookup(lemma)
        if entry is None or not entry.senses:
            tell(self, "词典里没有可恢复的释义。", "warn")
            return
        self.table.setRowCount(0)
        for index, sense in enumerate(entry.senses):
            self._add_sense_row(index == 0, sense.pos, sense.gloss_zh, sense.gloss_en)
        if entry.phonetic:
            self.phonetic.setText(entry.phonetic)

    def _collect_senses(self) -> list[dict]:
        senses = []
        primary_seen = False
        for row in range(self.table.rowCount()):
            gloss = self.table.item(row, 2).text().strip() if self.table.item(row, 2) else ""
            if not gloss:
                continue
            primary = self.table.item(row, 0).checkState() == Qt.Checked
            if primary and primary_seen:
                primary = False
            primary_seen = primary_seen or primary
            senses.append(
                {
                    "pos": self.table.item(row, 1).text().strip() if self.table.item(row, 1) else "",
                    "gloss_zh": gloss,
                    "gloss_en": self.table.item(row, 3).text().strip() if self.table.item(row, 3) else "",
                    "is_primary": primary,
                }
            )
        if senses and not any(item["is_primary"] for item in senses):
            senses[0]["is_primary"] = True
        return senses

    def _selected_decks(self) -> list[int]:
        return [deck_id for deck_id, box in self.deck_checks if box.isChecked()]

    def _save(self, *, book: str | None = None) -> None:
        try:
            senses = self._collect_senses()
            store = self.ctx.store
            decks = self._selected_decks() or [store.get_default_deck_id()]
            if self.word_id:
                with store.tx():
                    save_word_edit(
                        store,
                        self.word_id,
                        display=self.lemma.text(),
                        phonetic=self.phonetic.text(),
                        senses=senses,
                        notes=self.notes.toPlainText(),
                        status="" if book else self.status.currentData(),
                        deck_ids=decks,
                        example=self.example.text(),
                    )
                    if book == "studying":
                        store.move_words_to_studying([self.word_id])
                    elif book == "mastered":
                        store.move_words_to_mastered([self.word_id])
            else:
                gloss = senses[0] if senses else {"pos": "", "gloss_zh": "", "gloss_en": ""}
                word_id, _created = add_manual_word(
                    self.ctx.store,
                    self.ctx.dictionary,
                    text=self.lemma.text(),
                    phonetic=self.phonetic.text(),
                    pos=gloss.get("pos", ""),
                    gloss_zh=gloss.get("gloss_zh", ""),
                    gloss_en=gloss.get("gloss_en", ""),
                    notes=self.notes.toPlainText(),
                    status=self.status.currentData(),
                )
                if len(senses) > 1:
                    save_word_edit(
                        self.ctx.store,
                        word_id,
                        display=self.lemma.text(),
                        phonetic=self.phonetic.text(),
                        senses=senses,
                        notes=self.notes.toPlainText(),
                        status=self.status.currentData(),
                        deck_ids=decks,
                        example=self.example.text(),
                    )
                else:
                    self.ctx.store.set_word_decks(word_id, decks)
                    if self.example.text().strip():
                        self.ctx.store.add_example(word_id, None, self.example.text().strip(), source="user")
        except Exception as exc:
            tell(self, str(exc), "warn")
            return
        self.accept()


class BatchDialog(QDialog):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("批量添加单词")
        self.resize(480, 360)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("每行一个英文单词，也可以用逗号或空格分隔。能在词典里找到的会自动补齐。"))
        self.text = QTextEdit()
        layout.addWidget(self.text)
        self.status = QComboBox()
        self.status.addItem("加入在学本", "learning")
        self.status.addItem("标记为未测试", "untested")
        layout.addWidget(self.status)
        actions = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        actions.accepted.connect(self._save)
        actions.rejected.connect(self.reject)
        layout.addWidget(actions)

    def _save(self) -> None:
        result = batch_add(self.ctx.store, self.ctx.dictionary, self.text.toPlainText(), self.status.currentData())
        tell(
            self,
            f"新加入 {result['added']} 个，已存在 {result['existed']} 个，"
            f"待补充释义 {result['pending']} 个，无法识别 {result['invalid']} 个。",
        )
        self.accept()


class SenseConfirmDialog(QDialog):
    """为某次原句/截图出现确认或新建学习词义，避免不同词义错误共享进度。"""

    def __init__(self, ctx, occurrence_id: int, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.occurrence_id = int(occurrence_id)
        self.occurrence = ctx.store.get_occurrence(self.occurrence_id)
        if not self.occurrence:
            raise ValueError("找不到该出现位置。")
        self.setWindowTitle(f"确认词义 · {self.occurrence['lemma']}")
        self.resize(560, 460)
        layout = QVBoxLayout(self)

        title = QLabel(f"{self.occurrence['surface']}（原形：{self.occurrence['lemma']}）")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        sentence = QLabel(f"原句：{self.occurrence['sentence']}")
        sentence.setWordWrap(True)
        layout.addWidget(sentence)

        if self.occurrence.get("match_evidence"):
            ev = QLabel(f"判定说明：{self.occurrence['match_evidence']}")
            ev.setObjectName("muted")
            ev.setWordWrap(True)
            layout.addWidget(ev)

        self.candidates_combo = QComboBox()
        self.candidates = candidate_senses_for_occurrence(
            ctx.store, ctx.dictionary, int(self.occurrence["word_id"]), self.occurrence["lemma"]
        )
        for sense in self.candidates["existing_senses"]:
            ab = sense.get("abilities") or {}
            badges = []
            if ab.get(ABILITY_READ, {}).get("verified"):
                badges.append("拼✓")
            if ab.get(ABILITY_LISTEN, {}).get("verified"):
                src = AUDIO_SOURCE_LABELS.get(ab[ABILITY_LISTEN].get("last_audio_source"), "")
                badges.append(f"听✓({src})" if src else "听✓")
            if ab.get(ABILITY_SPEAK, {}).get("verified"):
                badges.append("说✓")
            tag = " ".join(badges) if badges else "待验证"
            pos = f"{sense['pos']}. " if sense.get("pos") else ""
            label = f"[沿用已有 · {tag}] {pos}{sense['usage_en'] or sense['gloss_zh']}（{sense['gloss_zh'] or '待补充'}）"
            self.candidates_combo.addItem(label, ("existing", sense["id"]))
        for item in self.candidates["dictionary_candidates"]:
            pos = f"{item['pos']}. " if item.get("pos") else ""
            label = f"[词典新建义项] {pos}{item['gloss_zh']}"
            self.candidates_combo.addItem(label, ("dict", item))
        self.candidates_combo.addItem("[手动新建独立义项]", ("new", None))
        layout.addWidget(QLabel("选择匹配词义（中文辅助理解，以实际用法为准）："))
        layout.addWidget(self.candidates_combo)

        form = QFormLayout()
        self.new_pos = QLineEdit()
        self.new_pos.setPlaceholderText("如 n / v / adj")
        self.new_usage = QLineEdit()
        self.new_usage.setPlaceholderText("简短英文用法说明，例如 river edge / financial institution")
        self.new_gloss = QLineEdit()
        self.new_gloss.setPlaceholderText("中文辅助释义")
        form.addRow("词性", self.new_pos)
        form.addRow("用法说明", self.new_usage)
        form.addRow("中文释义", self.new_gloss)
        layout.addLayout(form)

        actions = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        actions.accepted.connect(self._save)
        actions.rejected.connect(self.reject)
        layout.addWidget(actions)

    def _save(self) -> None:
        kind, payload = self.candidates_combo.currentData()
        word_id = int(self.occurrence["word_id"])
        try:
            if kind == "existing":
                sense_id = str(payload)
            elif kind == "dict":
                created = self.ctx.store.create_learning_sense(
                    word_id,
                    pos=payload.get("pos", ""),
                    usage_en=payload.get("usage_en", ""),
                    gloss_zh=payload.get("gloss_zh", ""),
                    representative_example=self.occurrence["sentence"]
                    if self.occurrence.get("segment_kind") == "sentence"
                    else "",
                    source="dictionary",
                )
                sense_id = created["id"]
            else:
                usage = self.new_usage.text().strip()
                gloss = self.new_gloss.text().strip()
                if not usage and not gloss:
                    tell(self, "新建义项时请至少填写英文用法说明或中文释义。", "warn")
                    return
                created = self.ctx.store.create_learning_sense(
                    word_id,
                    pos=self.new_pos.text().strip(),
                    usage_en=usage,
                    gloss_zh=gloss,
                    representative_example=self.occurrence["sentence"]
                    if self.occurrence.get("segment_kind") == "sentence"
                    else "",
                    source="manual",
                )
                sense_id = created["id"]
            if self.occurrence.get("sense_id") and self.occurrence["sense_id"] != sense_id:
                self.ctx.store.reassign_occurrence_sense(self.occurrence_id, sense_id)
            else:
                self.ctx.store.confirm_occurrence_sense(self.occurrence_id, sense_id)
        except Exception as exc:
            tell(self, str(exc), "warn")
            return
        self.accept()


class LookupDialog(QDialog):
    def __init__(self, ctx, lemma: str, document_id: int | None, parent=None, *, occurrence_id: int | None = None):
        super().__init__(parent)
        self.ctx = ctx
        self.lemma = lemma.lower()
        self.document_id = document_id
        self.occurrence_id = occurrence_id
        self.setWindowTitle(self.lemma)
        self.resize(440, 360)
        occ = ctx.store.get_occurrence(occurrence_id) if occurrence_id else None
        word = ctx.store.get_word_by_lemma(self.lemma)
        entry = ctx.dictionary.lookup(self.lemma) if ctx.dictionary.available else None
        layout = QVBoxLayout(self)
        title = QLabel(word["display"] if word else self.lemma)
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        phonetic = word["phonetic"] if word and word["phonetic"] else (entry.phonetic if entry else None)
        phonetic_row = QHBoxLayout()
        phonetic_row.addWidget(QLabel(format_phonetic(phonetic)))
        speak = QPushButton("朗读")
        speak.clicked.connect(lambda: self._speak(word["display"] if word else self.lemma))
        phonetic_row.addWidget(speak)
        phonetic_row.addStretch(1)
        layout.addLayout(phonetic_row)
        if occ:
            bound_sense = ctx.store.get_learning_sense(occ["sense_id"]) if occ.get("sense_id") else None
            if bound_sense:
                ab = ctx.store.sense_ability_map(bound_sense["id"])
                r_mark = "已验证" if ab[ABILITY_READ]["verified"] else "待验证"
                l_src = AUDIO_SOURCE_LABELS.get(ab[ABILITY_LISTEN]["last_audio_source"], "")
                l_mark = f"已验证({l_src})" if ab[ABILITY_LISTEN]["verified"] else "待验证"
                s_mark = (
                    f"独立说出 {ab[ABILITY_SPEAK]['independent_count']} 次"
                    if ab[ABILITY_SPEAK]["verified"]
                    else f"提示后说出 {ab[ABILITY_SPEAK]['prompted_count']} 次"
                    if ab[ABILITY_SPEAK]["prompted_count"]
                    else "待验证"
                )
                sense_info = QLabel(
                    f"本句绑定词义：{bound_sense['pos'] + '. ' if bound_sense['pos'] else ''}"
                    f"{bound_sense['usage_en'] or bound_sense['gloss_zh']}（{bound_sense['gloss_zh'] or '待补充'}）\n"
                    f"三项能力：看拼写 {r_mark} · 听声音 {l_mark} · 聊天说出 {s_mark}"
                )
            else:
                sense_info = QLabel("本句词义状态：待确认（尚未绑定全局词义，不会误并进度）")
            sense_info.setWordWrap(True)
            layout.addWidget(sense_info)
            sample = QLabel(f"原句：{occ['sentence']}")
            sample.setWordWrap(True)
            layout.addWidget(sample)
        elif word:
            senses = ctx.store.senses_of(word["id"])
            state = ctx.store.load_state(word["id"])
            layout.addWidget(QLabel(f"旧版按词头记录：{STATUS_LABELS.get(state.status, state.status)}"))
            for sense in senses:
                pos = f"{sense['pos']}. " if sense["pos"] else ""
                layout.addWidget(QLabel(pos + sense["gloss_zh"]))
            examples = ctx.store.examples_of(word["id"], document_id)
            if examples:
                sample = QLabel(examples[0]["sentence"])
                sample.setWordWrap(True)
                layout.addWidget(sample)
        else:
            layout.addWidget(QLabel("这个词还没有收入词库。"))
            if entry and entry.senses:
                for sense in entry.senses:
                    pos = f"{sense.pos}. " if sense.pos else ""
                    layout.addWidget(QLabel("词典：" + pos + sense.gloss_zh))
            else:
                layout.addWidget(QLabel("待补充：没有可靠释义。"))
        buttons = QHBoxLayout()
        if occ:
            confirm_btn = QPushButton("确认或更换本句词义")
            confirm_btn.clicked.connect(self._confirm_sense)
            buttons.addWidget(confirm_btn)
        learn = QPushButton("加入在学本")
        known = QPushButton("旧版标熟")
        learn.clicked.connect(lambda: self._move("learning"))
        known.clicked.connect(lambda: self._move("mastered"))
        buttons.addWidget(learn)
        buttons.addWidget(known)
        close = QPushButton("关闭")
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _confirm_sense(self) -> None:
        if self.occurrence_id and SenseConfirmDialog(self.ctx, self.occurrence_id, self).exec():
            self.accept()

    def _speak(self, text: str) -> None:
        ok, message = self.ctx.speech.speak(text)
        if not ok:
            tell(self, message, "warn")

    def _move(self, status: str) -> None:
        from wordflow.vocab import move_words

        word = self.ctx.store.get_word_by_lemma(self.lemma)
        if word is None:
            try:
                add_manual_word(
                    self.ctx.store,
                    self.ctx.dictionary,
                    text=self.lemma,
                    status=status,
                    keep_dictionary_senses=True,
                )
            except ValueError as exc:
                tell(self, str(exc), "warn")
                return
        else:
            move_words(self.ctx.store, [word["id"]], status)
        self.accept()
