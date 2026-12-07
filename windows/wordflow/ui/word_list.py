"""生词本、熟词本和错题本。"""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QTabWidget,
)

from wordflow.constants import (
    ABILITY_LISTEN,
    ABILITY_READ,
    ABILITY_SPEAK,
    AUDIO_SOURCE_LABELS,
    NEW_WORD_STATUSES,
    STATUS_MASTERED,
)
from wordflow.paths import confusion_path
from wordflow.ui.badges import PillBadgeDelegate
from wordflow.ui.common import confirm, fill_study_plan_combo, format_phonetic, page_header, status_text, tell
from wordflow.ui.dialogs import BatchDialog, WordDialog
from wordflow.ui.widgets import VERIFIED_SENSE_HELP, MetricPill
from wordflow.vocab import export_csv, move_words

_PAGE_SIZE = 100


class VerifiedSenseModel(QAbstractTableModel):
    """总熟词本，展示全局熟词义和按词头标记的熟词。"""

    HEADERS = ["单词", "词性/用法", "中文辅助", "看拼写", "听声音", "聊天说出", "计划数", "下次复查"]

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
        if not row["sense_id"]:
            due = (row.get("next_due") or "")[:16].replace("T", " ")
            values = [row["lemma"], "按词头标记", row.get("gloss_zh") or "待补充",
                      "—", "—", "—", str(row["plan_count"]), due]
            return values[index.column()]
        ab = row.get("abilities") or {}
        r_ab = ab.get(ABILITY_READ, {})
        l_ab = ab.get(ABILITY_LISTEN, {})
        s_ab = ab.get(ABILITY_SPEAK, {})
        read_text = "已验证" + (" (需复习)" if r_ab.get("needs_review") else "") if r_ab.get("verified") else "待验证"
        if l_ab.get("verified"):
            src = AUDIO_SOURCE_LABELS.get(l_ab.get("last_audio_source"), "")
            listen_text = f"已验证({src})" if src else "已验证"
            if l_ab.get("needs_review"):
                listen_text += " 需复习"
        else:
            listen_text = "待验证"
        if s_ab.get("verified"):
            speak_text = f"独立×{s_ab.get('independent_count', 1)}"
            if s_ab.get("prompted_count"):
                speak_text += f" / 提×{s_ab['prompted_count']}"
        elif s_ab.get("prompted_count"):
            speak_text = f"仅提示×{s_ab['prompted_count']}"
        else:
            speak_text = "待验证"
        pos = f"{row['pos']}. " if row.get("pos") else ""
        usage = pos + (row.get("usage_en") or row.get("gloss_zh") or "待补充")
        due = (row.get("next_due") or "")[:16].replace("T", " ")
        values = [
            row["lemma"] + ("（自认）" if row.get("manual_added_at") else ""),
            usage,
            row.get("gloss_zh") or "待补充",
            read_text,
            listen_text,
            speak_text,
            str(row.get("plan_count") or 0),
            due,
        ]
        return values[index.column()]


class WordModel(QAbstractTableModel):
    HEADERS = ["单词", "音标", "释义", "状态", "掌握", "词频", "错误", "下次复习"]

    def __init__(self):
        super().__init__()
        self.rows: list[dict] = []

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self.rows = rows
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
        if not index.isValid() or role != Qt.DisplayRole:
            return None
        row = self.rows[index.row()]
        gloss = row.get("gloss") or "待补充"
        due = (row.get("next_review_at") or "")[:16].replace("T", " ")
        values = [
            row["lemma"],
            format_phonetic(row.get("phonetic")) if row.get("phonetic") else "暂无音标",
            gloss,
            row.get("book_badge") or status_text(row["status"]),
            str(row["mastery"]),
            str(row["freq"]),
            str(row["wrong_count"]),
            due,
        ]
        return values[index.column()]


class WordListPage(QWidget):
    def __init__(self, ctx, navigator, kind: str):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self.kind = kind
        self.page = 0
        self.total = 0
        titles = {
            "learning": ("生词本", "导入学习计划时自动写入计划内全部单词，并扣除总熟词本与在学本中已有的词。"),
            "studying": ("在学本", "已通过 AI 对话或练习接触过、正在多次场景巩固中的词；熟练后再移入熟词本。"),
            "mastered": ("总熟词本", "汇总全局已验证词义和自行标记的熟词，分别显示看拼写、听声音和聊天说出的验证状态。"),
            "mistakes": ("错题本", "记录答错次数。可以只复习这些词。"),
        }
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(page_header(*titles[kind]))

        # 总熟词本顶部 4 枚能力概览胶囊
        self.mastered_pills_host = QWidget()
        mp_row = QHBoxLayout(self.mastered_pills_host)
        mp_row.setContentsMargins(0, 0, 0, 0)
        mp_row.setSpacing(10)
        self.mp_total = MetricPill(
            "全局已验证词义",
            help_text="这里显示整个词库中已验证的词义总数，每个词义只计一次。\n\n" + VERIFIED_SENSE_HELP,
        )
        self.mp_read = MetricPill("看拼写已过", "0", tone="green")
        self.mp_listen = MetricPill("原声听懂", "0", tone="blue")
        self.mp_speak = MetricPill("可独立说出", "0", tone="violet")
        for pill in (self.mp_total, self.mp_read, self.mp_listen, self.mp_speak):
            mp_row.addWidget(pill, 1)
        self.mastered_pills_host.setVisible(kind == "mastered")
        layout.addWidget(self.mastered_pills_host)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索单词、用法或中文释义")
        self.sort = QComboBox()
        for key, label in (
            ("alpha", "按字母"),
            ("freq", "按词频"),
            ("wrong", "按错误次数"),
            ("mastery", "按掌握程度"),
            ("time", "按更新时间"),
            ("due", "按复习时间"),
        ):
            self.sort.addItem(label, key)
        self.document = QComboBox()
        self.document.setMinimumContentsLength(10)
        self.document.setMinimumWidth(160)
        self.document.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.deck = QComboBox()
        self.ability_filter = QComboBox()
        self.ability_filter.setAccessibleName("能力筛选")
        for key, label in (
            ("all", "全部熟词"),
            (ABILITY_READ, "看拼写已验证"),
            (ABILITY_LISTEN, "听声音已验证"),
            ("listen_original", "原声听懂"),
            ("listen_tts", "合成音听懂"),
            (ABILITY_SPEAK, "可独立说出"),
            ("needs_review", "需复习"),
        ):
            self.ability_filter.addItem(label, key)
        self.ability_filter.currentIndexChanged.connect(lambda _index: self.reload())
        self.legacy_mode = QCheckBox("查看旧版按词头记录")
        self.legacy_mode.toggled.connect(lambda _checked: self.reload())
        filters.addWidget(self.search, 2)
        filters.addWidget(self.sort)
        self.plan_label = QLabel("学习计划")
        filters.addWidget(self.plan_label)
        filters.addWidget(self.document)
        filters.addWidget(self.deck)
        if kind == "mastered":
            self.plan_label.hide()
            self.document.hide()
            self.deck.hide()
            filters.addWidget(self.ability_filter)
            filters.addWidget(self.legacy_mode)
        else:
            self.ability_filter.hide()
            self.legacy_mode.hide()
        self.leeches = QCheckBox("只看多次遗忘")
        self.leeches.toggled.connect(lambda _checked: self.reload())
        if kind == "mistakes":
            filters.addWidget(self.leeches)
        layout.addLayout(filters)
        self.view = QTableView()
        self.model = WordModel()
        self.sense_model = VerifiedSenseModel()
        self._pill_delegate = PillBadgeDelegate(self.view, multi_token=False)
        self.view.setModel(self.sense_model if kind == "mastered" else self.model)
        self.view.setSelectionBehavior(QTableView.SelectRows)
        self.view.setSelectionMode(QTableView.ExtendedSelection)
        self.view.setAlternatingRowColors(True)
        self.view.setShowGrid(False)
        self.view.doubleClicked.connect(lambda _index: self._edit())
        self.view.horizontalHeader().setStretchLastSection(True)
        self.view.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.view.verticalHeader().setVisible(False)
        self.view.verticalHeader().setDefaultSectionSize(40)
        layout.addWidget(self.view, 1)
        actions = QHBoxLayout()
        add = QPushButton("添加")
        add.setObjectName("secondary")
        batch = QPushButton("批量添加")
        edit = QPushButton("编辑")
        self.to_learn_btn = QPushButton("移回生词本")
        self.to_studying_btn = QPushButton("加入在学本")
        self.to_known_btn = QPushButton("移入熟词本")
        delete = QPushButton("删除")
        delete.setObjectName("dangerGhost")
        export = QPushButton("导出 CSV")
        review = QPushButton("复习这些错题")
        review.setObjectName("primary")
        add.clicked.connect(self._add)
        batch.clicked.connect(self._batch)
        edit.clicked.connect(self._edit)
        self.to_learn_btn.clicked.connect(lambda: self._move("learning"))
        self.to_studying_btn.clicked.connect(lambda: self._move("studying"))
        self.to_known_btn.clicked.connect(lambda: self._move("mastered"))
        delete.clicked.connect(self._delete)
        export.clicked.connect(self._export)
        review.clicked.connect(self._review)
        for button in (add, batch, edit, self.to_learn_btn, self.to_studying_btn, self.to_known_btn, delete, export):
            actions.addWidget(button)
        if kind == "mistakes":
            actions.addWidget(review)
        actions.addStretch(1)
        self.prev = QPushButton("上一页")
        self.next = QPushButton("下一页")
        self.page_label = QLabel()
        self.page_label.setObjectName("muted")
        self.prev.clicked.connect(self._prev)
        self.next.clicked.connect(self._next)
        actions.addWidget(self.prev)
        actions.addWidget(self.page_label)
        actions.addWidget(self.next)
        layout.addLayout(actions)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.reload)
        self.search.textChanged.connect(lambda _text: self.timer.start(250))
        self.sort.currentIndexChanged.connect(lambda _index: self.reload())
        self.document.currentIndexChanged.connect(lambda _index: self.reload())
        self.deck.currentIndexChanged.connect(lambda _index: self.reload())

    def on_show(self) -> None:
        self._fill_filters()
        self.reload()

    def _fill_filters(self) -> None:
        doc = self.document.currentData()
        deck = self.deck.currentData()
        fill_study_plan_combo(self.document, self.ctx.store, doc, all_label="全部")
        self.deck.blockSignals(True)
        self.deck.clear()
        self.deck.addItem("全部词库", None)
        decks = self.ctx.store.list_decks()
        custom_decks = [d for d in decks if not d.get("is_default")]
        for item in decks:
            self.deck.addItem(item["name"], item["id"])
        index = self.deck.findData(deck)
        if index >= 0:
            self.deck.setCurrentIndex(index)
        self.deck.blockSignals(False)
        if self.kind != "mastered":
            self.deck.setVisible(bool(custom_decks))

    def reload(self) -> None:
        if self.kind == "mastered" and not self.legacy_mode.isChecked():
            self.to_learn_btn.hide()
            self.to_studying_btn.hide()
            self.to_known_btn.hide()
            self.view.setModel(self.sense_model)
            for col in (3, 4, 5):
                self.view.setItemDelegateForColumn(col, self._pill_delegate)
            for col, width in ((0, 114), (1, 146), (2, 144), (3, 108), (4, 128), (5, 124), (6, 72)):
                self.view.setColumnWidth(col, width)
            sort_key = {"alpha": "alpha", "due": "due"}.get(self.sort.currentData(), "updated")
            rows, total = self.ctx.store.list_verified_senses(
                query=self.search.text(),
                ability_filter=self.ability_filter.currentData() or "all",
                sort=sort_key,
                limit=_PAGE_SIZE,
                offset=self.page * _PAGE_SIZE,
                include_manual=True,
                include_headwords=True,
            )
            self.total = total
            if self.page and self.page * _PAGE_SIZE >= total:
                self.page = 0
                return self.reload()
            self.sense_model.set_rows(rows)
            self.mastered_pills_host.show()
            all_total = self.ctx.store.verified_sense_count()
            r_total = self.ctx.store.list_verified_senses(ability_filter=ABILITY_READ, limit=1, offset=0)[1]
            lo_total = self.ctx.store.list_verified_senses(ability_filter="listen_original", limit=1, offset=0)[1]
            s_total = self.ctx.store.list_verified_senses(ability_filter=ABILITY_SPEAK, limit=1, offset=0)[1]
            self.mp_total.set_value(str(all_total))
            self.mp_read.set_value(str(r_total))
            self.mp_listen.set_value(str(lo_total))
            self.mp_speak.set_value(str(s_total))
            pages = max(1, (total + _PAGE_SIZE - 1) // _PAGE_SIZE)
            self.page_label.setText(f"第 {self.page + 1} / {pages} 页，共 {total} 条熟词记录")
            self.prev.setEnabled(self.page > 0)
            self.next.setEnabled((self.page + 1) * _PAGE_SIZE < total)
            return

        self.to_learn_btn.setVisible(self.kind == "studying")
        self.to_studying_btn.setVisible(self.kind != "studying")
        self.to_known_btn.setVisible(self.kind != "mastered")
        self.view.setModel(self.model)
        self.view.setItemDelegateForColumn(3, self._pill_delegate)
        for col in (4, 5):
            self.view.setItemDelegateForColumn(col, None)
        for col, width in ((0, 124), (1, 110), (2, 190), (3, 96), (4, 66), (5, 64), (6, 64)):
            self.view.setColumnWidth(col, width)
        if self.kind == "learning":
            if not self.ctx.store._has_new_word_book():
                self.ctx.store.sync_all_study_plans_to_new_words()
            rows, total = self.ctx.store.list_new_words(
                query=self.search.text(),
                document_id=self.document.currentData(),
                deck_id=self.deck.currentData(),
                sort=self.sort.currentData(),
                limit=_PAGE_SIZE,
                offset=self.page * _PAGE_SIZE,
            )
        elif self.kind == "studying":
            rows, total = self.ctx.store.list_studying_words(
                query=self.search.text(),
                document_id=self.document.currentData(),
                deck_id=self.deck.currentData(),
                sort=self.sort.currentData(),
                limit=_PAGE_SIZE,
                offset=self.page * _PAGE_SIZE,
            )
        else:
            statuses = (STATUS_MASTERED,) if self.kind == "mastered" else None
            mistakes = self.kind == "mistakes"
            rows, total = self.ctx.store.list_words(
                statuses=statuses,
                query=self.search.text(),
                document_id=None if self.kind == "mastered" else self.document.currentData(),
                deck_id=None if self.kind == "mastered" else self.deck.currentData(),
                mistakes_only=mistakes,
                leeches_only=self.kind == "mistakes" and self.leeches.isChecked(),
                sort=self.sort.currentData(),
                limit=_PAGE_SIZE,
                offset=self.page * _PAGE_SIZE,
            )
        self.total = total
        if self.page and self.page * _PAGE_SIZE >= total:
            self.page = 0
            return self.reload()
        self.model.set_rows(rows)
        pages = max(1, (total + _PAGE_SIZE - 1) // _PAGE_SIZE)
        self.page_label.setText(f"第 {self.page + 1} / {pages} 页，共 {total} 个")
        self.prev.setEnabled(self.page > 0)
        self.next.setEnabled((self.page + 1) * _PAGE_SIZE < total)

    def _ids(self) -> list[int]:
        if self.view.model() is self.sense_model:
            return [int(self.sense_model.rows[index.row()]["word_id"]) for index in self.view.selectionModel().selectedRows()]
        return [self.model.rows[index.row()]["id"] for index in self.view.selectionModel().selectedRows()]

    def _prev(self) -> None:
        if self.page:
            self.page -= 1
            self.reload()

    def _next(self) -> None:
        self.page += 1
        self.reload()

    def _add(self) -> None:
        if WordDialog(self.ctx, parent=self).exec():
            self.reload()

    def _batch(self) -> None:
        if BatchDialog(self.ctx, self).exec():
            self.reload()

    def _edit(self) -> None:
        ids = self._ids()
        if len(ids) != 1:
            tell(self, "请选择一个单词再编辑。", "warn")
            return
        if WordDialog(self.ctx, ids[0], self).exec():
            self.reload()

    def _move(self, status: str) -> None:
        ids = self._ids()
        if not ids:
            tell(self, "请先选择单词。", "warn")
            return
        if status == "learning":
            self.ctx.store.move_words_to_new_book(ids)
        elif status == "studying":
            self.ctx.store.move_words_to_studying(ids)
        elif status == "mastered":
            self.ctx.store.move_words_to_mastered(ids)
        else:
            move_words(self.ctx.store, ids, status)
        self.reload()

    def _selected_sense_ids(self) -> list[str]:
        if self.view.model() is not self.sense_model:
            return []
        return [self.sense_model.rows[index.row()]["sense_id"] for index in self.view.selectionModel().selectedRows()
                if self.sense_model.rows[index.row()]["sense_id"]]

    def _delete(self) -> None:
        if self.view.model() is self.sense_model:
            sense_ids = self._selected_sense_ids()
            if len(sense_ids) < len(self.view.selectionModel().selectedRows()):
                tell(self, "请在「查看旧版按词头记录」中管理按词头标记的熟词。", "warn")
                return
            if not sense_ids:
                tell(self, "请先选择要归档的词义。", "warn")
                return
            if confirm(self, f"确定归档选中的 {len(sense_ids)} 个词义吗？同拼写的其他义项不会受影响。"):
                for sid in sense_ids:
                    self.ctx.store.update_learning_sense(sid, archived=True)
                self.reload()
            return
        ids = self._ids()
        if not ids:
            tell(self, "请先选择单词。", "warn")
            return
        if confirm(self, f"确定删除选中的 {len(ids)} 个单词吗？学习记录会一起删除。"):
            self.ctx.store.delete_words(ids)
            self.reload()

    def _export(self) -> None:
        path, _filter = QFileDialog.getSaveFileName(self, "导出 CSV", "wordflow.csv", "CSV (*.csv)")
        if not path:
            return
        if self.kind == "mastered" and not self.legacy_mode.isChecked():
            import csv
            from pathlib import Path

            rows, _total = self.ctx.store.list_verified_senses(
                query=self.search.text(),
                ability_filter=self.ability_filter.currentData() or "all",
                limit=100000,
                offset=0,
                include_manual=True,
                include_headwords=True,
            )
            dest = Path(path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            fields = [
                "sense_id", "lemma", "pos", "usage_en", "gloss_zh",
                "read_verified", "listen_verified", "listen_audio_source",
                "speak_verified", "speak_independent_count", "speak_prompted_count", "plan_count", "manual_added",
                "record_type",
            ]
            with dest.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                for row in rows:
                    ab = row.get("abilities") or {}
                    writer.writerow(
                        {
                            "sense_id": row["sense_id"],
                            "lemma": row["lemma"],
                            "pos": row.get("pos") or "",
                            "usage_en": row.get("usage_en") or "",
                            "gloss_zh": row.get("gloss_zh") or "",
                            "read_verified": int(bool(ab.get(ABILITY_READ, {}).get("verified"))),
                            "listen_verified": int(bool(ab.get(ABILITY_LISTEN, {}).get("verified"))),
                            "listen_audio_source": ab.get(ABILITY_LISTEN, {}).get("last_audio_source") or "none",
                            "speak_verified": int(bool(ab.get(ABILITY_SPEAK, {}).get("verified"))),
                            "speak_independent_count": ab.get(ABILITY_SPEAK, {}).get("independent_count", 0),
                            "speak_prompted_count": ab.get(ABILITY_SPEAK, {}).get("prompted_count", 0),
                            "plan_count": row.get("plan_count") or 0,
                            "manual_added": int(bool(row.get("manual_added_at"))),
                            "record_type": "sense" if row["sense_id"] else "headword",
                        }
                    )
            tell(self, f"已导出 {len(rows)} 条熟词记录。")
            return
        if self.kind == "learning":
            rows, _total = self.ctx.store.list_new_words(
                query=self.search.text(),
                document_id=self.document.currentData(),
                deck_id=self.deck.currentData(),
                sort=self.sort.currentData(),
                limit=100000,
                offset=0,
            )
            export_rows = [
                {
                    "lemma": r["lemma"],
                    "display": r["display"],
                    "phonetic": r.get("phonetic") or "",
                    "gloss_zh": r.get("gloss") or "",
                    "status": "new",
                    "mastery": r.get("mastery") or 0,
                    "frequency": r.get("freq") or 0,
                    "wrong_count": r.get("wrong_count") or 0,
                    "next_review_at": r.get("next_review_at") or "",
                }
                for r in rows
            ]
            export_csv(path, export_rows)
            tell(self, f"已导出 {len(export_rows)} 行。")
            return
        if self.kind == "studying":
            rows, _total = self.ctx.store.list_studying_words(
                query=self.search.text(),
                document_id=self.document.currentData(),
                deck_id=self.deck.currentData(),
                sort=self.sort.currentData(),
                limit=100000,
                offset=0,
            )
            export_rows = [
                {
                    "lemma": r["lemma"],
                    "display": r["display"],
                    "phonetic": r.get("phonetic") or "",
                    "gloss_zh": r.get("gloss") or "",
                    "status": r.get("book_badge") or r.get("status") or "studying",
                    "mastery": r.get("mastery") or 0,
                    "frequency": r.get("freq") or 0,
                    "wrong_count": r.get("wrong_count") or 0,
                    "next_review_at": r.get("next_review_at") or "",
                }
                for r in rows
            ]
            export_csv(path, export_rows)
            tell(self, f"已导出 {len(export_rows)} 行。")
            return
        statuses = (STATUS_MASTERED,) if self.kind == "mastered" else None
        rows = self.ctx.store.export_rows(deck_id=self.deck.currentData(), statuses=statuses)
        export_csv(path, rows)
        tell(self, f"已导出 {len(rows)} 行。")

    def _review(self) -> None:
        ids = self._ids() or [row["id"] for row in self.model.rows]
        if not ids:
            tell(self, "当前没有可复习的错题。", "warn")
            return
        self.navigator.open_review_words(ids)


class ConfusionPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        layout = QVBoxLayout(self)
        note = QLabel("下面只对照本地词典里的真实释义和音标。词典没有的词会显示待补充，不会写一套看起来像词典的解释。")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.body)
        layout.addStretch(1)

    def on_show(self) -> None:
        path = confusion_path()
        if path is None:
            self.body.setText("没有找到易混淆词表。")
            return
        if not self.ctx.dictionary.available:
            self.body.setText("本地词典未加载，无法显示可靠释义。")
            return
        blocks = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "|" not in line:
                continue
            left, right = [part.strip() for part in line.split("|", 1)]
            blocks.append(self._pair(left) + "\n" + self._pair(right))
        self.body.setText("\n\n".join(blocks))

    def _pair(self, word: str) -> str:
        entry = self.ctx.dictionary.lookup(word)
        if entry is None:
            return f"{word}：待补充"
        phonetic = format_phonetic(entry.phonetic)
        senses = "；".join(
            f"{sense.pos + '. ' if sense.pos else ''}{sense.gloss_zh}" for sense in entry.senses
        ) or "待补充"
        return f"{word}  {phonetic}\n{senses}"


class MistakePage(QWidget):
    def __init__(self, ctx, navigator):
        super().__init__()
        self.words = WordListPage(ctx, navigator, "mistakes")
        self.confusion = ConfusionPage(ctx)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        tabs = QTabWidget()
        tabs.addTab(self.words, "错题")
        tabs.addTab(self.confusion, "易混淆词")
        tabs.currentChanged.connect(self._changed)
        layout.addWidget(tabs)

    def on_show(self) -> None:
        self.words.on_show()
        self.confusion.on_show()

    def _changed(self, index: int) -> None:
        if index == 1:
            self.confusion.on_show()
