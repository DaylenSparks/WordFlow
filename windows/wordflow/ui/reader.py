"""文章阅读。点击单词查看真实释义，并用浅色标出学习状态。"""

from __future__ import annotations

import html
import re
from urllib.parse import quote, unquote

from PySide6.QtCore import QPoint, QRectF, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QTextCursor
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton, QRadioButton, QTextBrowser, QTextEdit, QVBoxLayout, QWidget,
)

from wordflow.extract import _TOKEN
from wordflow.materials import active_clip_dir, material_folder, sentence_rows
from wordflow.ui.dialogs import LookupDialog
from wordflow.ui.listen import PlaybackPanel
from wordflow.ui.theme import accent_color

_COLORS = {
    "learning": "rgba(245, 158, 11, 0.22)",
    "reviewing": "rgba(59, 130, 246, 0.18)",
    "mastered": "rgba(16, 185, 129, 0.18)",
    "pending": "rgba(139, 92, 246, 0.18)",
}


class SentenceBrowser(QTextBrowser):
    """逐句卡片阅读器：在每个句子区块背后绘制独立圆角卡片框，支持点击卡片任意位置播放原声。"""

    cardClicked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._card_mode = False
        self._card_play_enabled = False
        self._playable_blocks: set[int] = set()
        self._active_block = -1
        self._hovered_block = -1
        self._dark = False
        self._press_pos: QPoint | None = None
        self._press_anchor = ""
        self.setObjectName("readerBrowser")
        self.viewport().setAutoFillBackground(False)
        self.viewport().setMouseTracking(True)

    def set_card_mode(
        self,
        enabled: bool,
        *,
        dark: bool = False,
        play_enabled: bool = False,
        playable_blocks: set[int] | None = None,
    ) -> None:
        self._card_mode = bool(enabled)
        self._dark = bool(dark)
        self._card_play_enabled = bool(enabled and play_enabled)
        self._playable_blocks = set(playable_blocks or ()) if enabled else set()
        if not self._card_mode:
            self._active_block = -1
            self._hovered_block = -1
        self.setProperty("cardMode", "true" if self._card_mode else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.viewport().update()

    def set_active_block(self, block_number: int) -> None:
        self._active_block = int(block_number)
        self.viewport().update()

    def _card_rect_for_block(self, block) -> QRectF:
        layout = self.document().documentLayout()
        dx = -self.horizontalScrollBar().value()
        dy = -self.verticalScrollBar().value()
        pad_y = 11.0
        left_edge = 1.0
        right_edge = max(left_edge + 40.0, float(self.viewport().width()) - 2.0)
        br = layout.blockBoundingRect(block).translated(dx, dy)
        return QRectF(
            left_edge,
            br.top() - pad_y,
            right_edge - left_edge,
            br.height() + pad_y * 2.0,
        )

    def _block_at(self, pos: QPoint) -> int:
        if not self._card_mode:
            return -1
        px, py = float(pos.x()), float(pos.y())
        vp_h = self.viewport().height()
        block = self.document().begin()
        while block.isValid():
            if block.text().strip():
                rect = self._card_rect_for_block(block)
                if rect.bottom() >= -20 and rect.top() <= vp_h + 20 and rect.contains(px, py):
                    return block.blockNumber()
            block = block.next()
        return -1

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._card_mode:
            pos = event.position().toPoint()
            self._press_pos = pos
            self._press_anchor = self.anchorAt(pos)
        else:
            self._press_pos = None
            self._press_anchor = ""
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        if not self._card_mode:
            return
        pos = event.position().toPoint()
        hovered = self._block_at(pos)
        if not (self._card_play_enabled and hovered in self._playable_blocks):
            hovered = -1
        if hovered != self._hovered_block:
            self._hovered_block = hovered
            self.viewport().update()
        if hovered >= 0:
            self.viewport().setCursor(Qt.PointingHandCursor)
        elif not self.anchorAt(pos):
            self.viewport().setCursor(Qt.IBeamCursor)

    def mouseReleaseEvent(self, event) -> None:
        pos = event.position().toPoint()
        press_pos = self._press_pos
        press_anchor = self._press_anchor
        self._press_pos = None
        self._press_anchor = ""
        super().mouseReleaseEvent(event)
        if (
            event.button() == Qt.LeftButton
            and self._card_mode
            and self._card_play_enabled
            and press_pos is not None
            and not press_anchor
            and not self.anchorAt(pos)
            and (pos - press_pos).manhattanLength() <= 6
            and not self.textCursor().hasSelection()
        ):
            block_num = self._block_at(pos)
            if block_num in self._playable_blocks:
                self.cardClicked.emit(block_num)

    def leaveEvent(self, event) -> None:
        if self._hovered_block != -1:
            self._hovered_block = -1
            self.viewport().update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        if self._card_mode:
            painter = QPainter(self.viewport())
            painter.setRenderHint(QPainter.Antialiasing)
            vp_rect = self.viewport().rect()
            canvas_bg = QColor("#101624" if self._dark else "#F4F6FA")
            painter.fillRect(vp_rect, canvas_bg)

            card_bg = QColor("#182133" if self._dark else "#FFFFFF")
            card_bd = QColor("#26334D" if self._dark else "#DCE4F0")
            hover_bg = QColor("#1C2840" if self._dark else "#F8FBFF")
            hover_bd = QColor("#3B82F6" if self._dark else "#93C5FD")
            active_bg = QColor("#1B2A47" if self._dark else "#F0F6FF")
            active_bd = QColor("#3B82F6" if self._dark else "#2563EB")
            accent_bar = QColor("#60A5FA" if self._dark else "#2563EB")

            block = self.document().begin()
            while block.isValid():
                if block.text().strip():
                    card_rect = self._card_rect_for_block(block)
                    if card_rect.bottom() >= -20 and card_rect.top() <= vp_rect.height() + 20:
                        bnum = block.blockNumber()
                        is_active = bnum == self._active_block
                        is_hover = (not is_active) and (bnum == self._hovered_block)
                        bg = active_bg if is_active else (hover_bg if is_hover else card_bg)
                        bd = active_bd if is_active else (hover_bd if is_hover else card_bd)
                        painter.setBrush(bg)
                        painter.setPen(QPen(bd, 1.6 if is_active else (1.2 if is_hover else 1.0)))
                        painter.drawRoundedRect(card_rect, 13.0, 13.0)
                        if is_active:
                            bar_rect = QRectF(
                                card_rect.left() + 1.0,
                                card_rect.top() + 10.0,
                                3.5,
                                max(12.0, card_rect.height() - 20.0),
                            )
                            painter.setPen(Qt.NoPen)
                            painter.setBrush(accent_bar)
                            painter.drawRoundedRect(bar_rect, 1.8, 1.8)
                block = block.next()
            painter.end()
        super().paintEvent(event)


class ReaderPage(QWidget):
    def __init__(self, ctx, navigator):
        super().__init__()
        self.ctx = ctx
        self.navigator = navigator
        self.document_id: int | None = None
        self.show_sentences = False
        self._sentences: list[dict] = []
        self._audio_by_sentence: dict[int, int] = {}
        self.playback: PlaybackPanel | None = None
        self._coach_sending = False
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.back = QPushButton("返回计划")
        self.back.setObjectName("secondary")
        self.back.setCursor(Qt.PointingHandCursor)
        self.back.clicked.connect(self._back)
        self.title = QLabel()
        self.title.setObjectName("pageTitle")
        self.title.setWordWrap(True)
        self.bilingual = QCheckBox("中英对照")
        self.bilingual.toggled.connect(self._switch_view)
        self.marks = QCheckBox("显示掌握标记")
        self.marks.toggled.connect(self._refresh_text)
        self.play_sentences = QRadioButton("点句播放")
        self.lookup_words = QRadioButton("点词查义")
        self.play_sentences.setChecked(True)
        self.play_sentences.toggled.connect(self._refresh_text)
        self.notice = QLabel()
        self.notice.setObjectName("muted")
        self.notice.setWordWrap(True)

        header_card = QFrame()
        header_card.setObjectName("card")
        header_box = QVBoxLayout(header_card)
        header_box.setContentsMargins(16, 12, 16, 12)
        header_box.setSpacing(8)
        bar = QHBoxLayout()
        bar.setSpacing(12)
        bar.addWidget(self.back)
        bar.addWidget(self.title, 1)
        header_box.addLayout(bar)
        modes = QHBoxLayout()
        modes.setSpacing(14)
        modes.addWidget(self.play_sentences)
        modes.addWidget(self.lookup_words)
        modes.addStretch(1)
        modes.addWidget(self.bilingual)
        modes.addWidget(self.marks)
        header_box.addLayout(modes)
        header_box.addWidget(self.notice)
        layout.addWidget(header_card)

        self.browser = SentenceBrowser()
        self.browser.setAccessibleName("学习材料正文")
        self.browser.setOpenLinks(False)
        self.browser.setOpenExternalLinks(False)
        self.browser.anchorClicked.connect(self._clicked)
        self.browser.cardClicked.connect(self._card_clicked)
        layout.addWidget(self.browser, 1)

        actions = QHBoxLayout()
        self.send_passage = QPushButton("把选中段落发给手机助教")
        self.send_passage.setObjectName("secondary")
        self.send_passage.setToolTip("拖选正文后，将选中的文字和文章标题发送到助教的学习记录页。")
        self.send_passage.setEnabled(False)
        self.send_passage.clicked.connect(self._send_passage)
        self.browser.selectionChanged.connect(self._update_send_button)
        legend = QLabel("琥珀色是学习中，蓝色是复习中，绿色是已掌握，紫色是待确认。标记可以关掉。")
        legend.setObjectName("muted")
        legend.setWordWrap(True)
        actions.addWidget(legend, 1)
        actions.addWidget(self.send_passage)
        layout.addLayout(actions)

    def load(self, document_id: int, *, sentences: bool = False) -> None:
        self.document_id = document_id
        self.on_leave()
        self._sentences = []
        self._audio_by_sentence.clear()
        clips = []
        material = self.ctx.store.get_material(document_id) if sentences else None
        if material:
            folder = material_folder(self.ctx.data_dir, material["pack_path"])
            version = material.get("active_clip_version") or ""
            self._sentences = sentence_rows(folder, version)
            audio_dir = active_clip_dir(folder, version)
            for i, sentence in enumerate(self._sentences):
                clip_id = str(sentence.get("id") or "")
                if clip_id.isdigit():
                    path = audio_dir / f"{clip_id}.mp3"
                    if path.is_file():
                        self._audio_by_sentence[i] = len(clips)
                        clips.append({**sentence, "path": path, "name": path.name, "sentence_index": i})
        if clips and self.playback is None:
            self.playback = PlaybackPanel(self.ctx, compact=True)
            self.playback.rowChanged.connect(self._focus_clip)
            self.layout().insertWidget(self.layout().indexOf(self.browser), self.playback)
        if self.playback is not None:
            self.playback.set_rows(clips)
            self.playback.setVisible(bool(clips))
        self.show_sentences = bool(self._sentences)
        self.bilingual.setVisible(self.show_sentences)
        self.bilingual.blockSignals(True)
        self.bilingual.setChecked(self.show_sentences)
        self.bilingual.blockSignals(False)
        self.play_sentences.blockSignals(True)
        self.play_sentences.setChecked(True)
        self.play_sentences.blockSignals(False)
        self.marks.blockSignals(True)
        self.marks.setChecked(self.ctx.settings.flag("show_reading_marks"))
        self.marks.blockSignals(False)
        self._render()
        if material and not self._sentences:
            self.notice.setText("已显示保存的原文。可在学习计划里点「补齐素材」恢复逐句内容。")

    def on_show(self) -> None:
        if self.playback and self._audio_by_sentence:
            self.playback.on_show()

    def on_leave(self) -> None:
        if self.playback is not None:
            self.playback.on_leave()

    def _switch_view(self, checked: bool) -> None:
        self.show_sentences = checked
        self._render()

    def on_theme(self) -> None:
        self._refresh_text()

    def _refresh_text(self) -> None:
        scrollbar = self.browser.verticalScrollBar()
        position = scrollbar.value()
        self._render()
        scrollbar.setValue(position)

    def _render(self) -> None:
        has_audio = self.show_sentences and bool(self._audio_by_sentence)
        self.play_sentences.setVisible(has_audio)
        self.lookup_words.setVisible(has_audio)
        if not self.document_id:
            return
        self.ctx.settings.set("show_reading_marks", "1" if self.marks.isChecked() else "0")
        document = self.ctx.store.get_document(self.document_id)
        if not document:
            self.document_id = None
            self.browser.clear()
            self.title.clear()
            self.notice.setText("找不到这篇文章。")
            return
        self.title.setText(document["title"])
        self.back.setText("返回计划" if getattr(self.navigator, "reader_parent", "articles") == "plans" else "返回文章")
        if document["status"] == "missing":
            self.notice.setText("原文件已经不在磁盘上。下面是上次导入时保存的正文。")
        elif document.get("error_message"):
            self.notice.setText(document["error_message"])
        else:
            self.notice.setText("点击单词可以查看音标、释义，并加入在学本或标为旧版熟词。")
        statuses = self.ctx.store.document_status_map(self.document_id)
        occ_by_seq: dict[int, list[dict]] = {}
        raw_occs = self.ctx.store.document_occurrences(self.document_id) if hasattr(self.ctx.store, "document_occurrences") else []
        if isinstance(raw_occs, list):
            for occ in raw_occs:
                if isinstance(occ, dict) and "segment_seq" in occ:
                    occ_by_seq.setdefault(int(occ["segment_seq"]), []).append(occ)
        dark = self.ctx.settings.get("theme") == "dark"
        foreground = "#E8EEF5" if dark else "#1E293B"
        background = "#182030" if dark else "#FFFFFF"
        accent = accent_color("dark" if dark else "light")
        muted_zh = "#94A3B8" if dark else "#64748B"
        self.browser.set_card_mode(
            self.show_sentences,
            dark=dark,
            play_enabled=has_audio and self.play_sentences.isChecked(),
            playable_blocks=set(self._audio_by_sentence.keys()),
        )
        if self.show_sentences:
            paragraphs = []
            for i, row in enumerate(self._sentences):
                translation = html.escape(str(row.get("translation") or "待补充"))
                zh_html = f'<span class="zh">{translation}</span>'
                lookup = not has_audio or self.lookup_words.isChecked()
                text = self._html_body(row["text"], statuses, lookup=lookup, occurrences=occ_by_seq.get(i))
                if i not in self._audio_by_sentence:
                    label = f'<span class="clipLabelMuted">第 {i + 1} 句 · 音频待补齐</span>'
                    paragraphs.append(f"<p>{label}<br>{text}<br>{zh_html}</p>")
                else:
                    clip = self._audio_by_sentence[i]
                    link = f'<a name="sentence-{i}" href="wordflow-audio:{clip}" title="播放第 {i + 1} 句">'
                    label = f'<span class="clipLabel">播放第 {i + 1} 句</span>'
                    if lookup:
                        paragraphs.append(f"<p>{link}{label}</a><br>{text}<br>{zh_html}</p>")
                    else:
                        paragraphs.append(f"<p>{link}{label}<br>{text}<br>{zh_html}</a></p>")
            body = "".join(paragraphs)
            if not document.get("error_message") and document["status"] != "missing":
                if has_audio and self.play_sentences.isChecked():
                    self.notice.setText("点击任意句子卡片即可播放该句，拖选文字可发给手机助教。")
                elif has_audio:
                    self.notice.setText("点击英文单词查释义，点卡片左上角播放链接听原声。")
                if len(self._sentences) > len(self._audio_by_sentence):
                    self.notice.setText(self.notice.text() + " 缺少的音频可回计划补齐。")
        else:
            body = self._html_body(document.get("content") or "", statuses)
        if self.show_sentences:
            css = [
                f"body {{ color: {foreground}; background: transparent; font-size: 16px; line-height: 1.82; margin: 0; padding: 14px 10px 18px 10px; }}",
                "p { margin: 16px 12px 30px 12px; }",
                f"a {{ color: {foreground}; text-decoration: none; }}",
                f".clipLabel {{ color: {accent}; font-size: 12.5px; font-weight: 700; }}",
                f".clipLabelMuted {{ color: {muted_zh}; font-size: 12.5px; font-weight: 600; }}",
                f".zh {{ color: {muted_zh}; font-size: 14.5px; }}",
            ]
        else:
            css = [
                f"body {{ color: {foreground}; background: {background}; font-size: 16.5px; line-height: 1.85; margin: 0; padding: 18px 24px; }}",
                "p { margin: 0 0 15px 0; }",
                f"a {{ color: {foreground}; text-decoration: none; }}",
                f".clipLabel {{ color: {accent}; font-size: 12.5px; font-weight: 700; }}",
            ]
        if self.marks.isChecked():
            for status, color in _COLORS.items():
                css.append(f".{status} {{ background: {color}; border-radius: 4px; padding: 1px 2px; }}")
        self.browser.setHtml(
            f"<html><head><style>{''.join(css)}</style></head><body>{body}</body></html>"
        )
        self.browser.document().setDocumentMargin(14 if self.show_sentences else 4)
        self.browser.setExtraSelections([])
        self.browser.set_active_block(-1)
        if self.playback and self.playback.current >= 0:
            self._focus_clip(self.playback.current)

    def _focus_clip(self, clip: int) -> None:
        if not self.show_sentences:
            return
        sentence = self.playback.model.rows[clip]["sentence_index"]
        block = self.browser.document().findBlockByNumber(sentence)
        cursor = QTextCursor(block)
        cursor.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
        selection = QTextEdit.ExtraSelection()
        selection.cursor = cursor
        color = self.browser.palette().color(QPalette.Highlight)
        color.setAlpha(0)
        selection.format.setBackground(color)
        self.browser.setExtraSelections([selection])
        self.browser.set_active_block(sentence)
        start = self.browser.cursorRect(QTextCursor(block))
        if start.top() < 0 or start.bottom() > self.browser.viewport().height():
            self.browser.scrollToAnchor(f"sentence-{sentence}")

    def _selected_passage(self) -> str:
        text = self.browser.textCursor().selection().toPlainText()
        if self.show_sentences:
            text = re.sub(r"^(?:播放第 \d+ 句|第 \d+ 句 · 音频待补齐)[ 　\n]*", "", text, flags=re.MULTILINE)
        return text.strip()

    def _update_send_button(self) -> None:
        self.send_passage.setEnabled(
            self.document_id is not None and not self._coach_sending and bool(self._selected_passage())
        )

    def set_coach_sending(self, sending: bool) -> None:
        self._coach_sending = sending
        self.send_passage.setText("正在发送…" if sending else "把选中段落发给手机助教")
        self._update_send_button()

    def _send_passage(self) -> None:
        text = self._selected_passage()
        if self.document_id is None or self._coach_sending or not text:
            return
        self.set_coach_sending(True)
        if not self.navigator.send_coach_passage(self.document_id, self.title.text(), text):
            self.set_coach_sending(False)

    def _html_body(
        self,
        text: str,
        statuses: dict[str, str],
        *,
        lookup: bool = True,
        occurrences: list[dict] | None = None,
    ) -> str:
        occ_by_span = {(int(o["char_start"]), int(o["char_end"])): o for o in (occurrences or [])}
        parts = []
        cursor = 0
        for match in _TOKEN.finditer(text):
            parts.append(html.escape(text[cursor:match.start()]).replace("\n", "<br>"))
            token = match.group(0)
            occ = occ_by_span.get((match.start(), match.end()))
            lemma = occ["lemma"] if occ else (
                self.ctx.dictionary.resolve_lemma(token) if self.ctx.dictionary.available else token.lower()
            )
            status = statuses.get(lemma, "")
            if occ and occ.get("match_status") == "needs_confirmation":
                status = "pending"
            class_name = f' class="{status}"' if status else ""
            if lookup:
                if occ:
                    href = f"wordflow-occ:{occ['id']}"
                else:
                    href = "https://wordflow.local/" + quote(lemma)
                parts.append(f'<a{class_name} href="{href}">{html.escape(token)}</a>')
            else:
                parts.append(f'<span{class_name}>{html.escape(token)}</span>')
            cursor = match.end()
        parts.append(html.escape(text[cursor:]).replace("\n", "<br>"))
        return "".join(parts)

    def _card_clicked(self, sentence_index: int) -> None:
        if self.playback and self.show_sentences and sentence_index in self._audio_by_sentence:
            self.playback.play_row(self._audio_by_sentence[sentence_index])
            self.browser.clearFocus()

    def _clicked(self, url: QUrl) -> None:
        if url.scheme() == "wordflow-audio":
            if self.playback and self.show_sentences and url.path().isdigit():
                self.playback.play_row(int(url.path()))
                self.browser.clearFocus()
            return
        if url.scheme() == "wordflow-occ" and url.path().isdigit():
            occ_id = int(url.path())
            occ = self.ctx.store.get_occurrence(occ_id)
            if occ:
                LookupDialog(self.ctx, occ["lemma"], self.document_id, self, occurrence_id=occ_id).exec()
                self._refresh_text()
            return
        lemma = unquote(url.toString().split("wordflow.local/")[-1])
        lemma = re.sub(r"[^A-Za-z'-]", "", lemma).lower()
        if not lemma:
            return
        LookupDialog(self.ctx, lemma, self.document_id, self).exec()
        self._refresh_text()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self._back()
            return
        super().keyPressEvent(event)

    def _back(self) -> None:
        self.navigator.go(getattr(self.navigator, "reader_parent", "articles"))
