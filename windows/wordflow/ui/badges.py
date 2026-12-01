"""表格中的语义彩色胶囊徽章（用于三能力进度与掌握状态）。"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem


def _pill_colors(token: str, dark: bool) -> tuple[QColor, QColor, QColor]:
    """返回 (背景色, 文字色, 边框色)。"""
    text = token.strip()
    if "原声" in text or text in {"复习中"}:
        if dark:
            return QColor("#172554"), QColor("#93C5FD"), QColor("#1E3A8A")
        return QColor("#EFF6FF"), QColor("#1D4ED8"), QColor("#BFDBFE")
    if any(k in text for k in ("需复习", "仅提示", "提(", "学习中", "在学", "巩固中")):
        if dark:
            return QColor("#451A03"), QColor("#FCD34D"), QColor("#78350F")
        return QColor("#FFFBEB"), QColor("#B45309"), QColor("#FDE68A")
    if "待确认" in text:
        if dark:
            return QColor("#2E1065"), QColor("#C4B5FD"), QColor("#4C1D95")
        return QColor("#F5F3FF"), QColor("#6D28D9"), QColor("#DDD6FE")
    if any(k in text for k in ("✓", "已验证", "独立", "已掌握", "熟词")):
        if dark:
            return QColor("#064E3B"), QColor("#6EE7B7"), QColor("#065F46")
        return QColor("#ECFDF5"), QColor("#047857"), QColor("#A7F3D0")
    if dark:
        return QColor("#1E293B"), QColor("#94A3B8"), QColor("#334155")
    return QColor("#F1F5F9"), QColor("#64748B"), QColor("#E2E8F0")


class PillBadgeDelegate(QStyledItemDelegate):
    """将纯文本状态或空格分隔的三能力简写渲染为柔和的圆角胶囊徽章。"""

    def __init__(self, parent=None, *, multi_token: bool = False):
        super().__init__(parent)
        self.multi_token = multi_token

    def _tokens(self, text: str) -> list[str]:
        raw = (text or "").strip()
        if not raw:
            return []
        if self.multi_token:
            return [part for part in raw.split() if part]
        return [raw]

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text = opt.text or ""
        tokens = self._tokens(text)
        opt.text = ""
        style = opt.widget.style() if opt.widget else None
        if style is not None:
            style.drawControl(QStyle.CE_ItemViewItem, opt, painter, opt.widget)
        if not tokens:
            return

        dark = opt.palette.window().color().lightness() < 140
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        font = QFont(opt.font)
        font.setPixelSize(max(11, font.pixelSize() - 2 if font.pixelSize() > 0 else 12))
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        metrics = QFontMetrics(font)

        rect = opt.rect.adjusted(6, 0, -6, 0)
        pill_h = min(23, max(18, rect.height() - 10))
        y = rect.top() + (rect.height() - pill_h) / 2.0
        x = float(rect.left())
        gap = 5.0

        for idx, token in enumerate(tokens):
            avail = rect.right() - x
            if avail < 26:
                break
            pad_x = 8.0
            label = token
            text_w = metrics.horizontalAdvance(label)
            pill_w = text_w + pad_x * 2
            if pill_w > avail:
                label = metrics.elidedText(label, Qt.ElideRight, max(12, int(avail - pad_x * 2)))
                pill_w = min(avail, metrics.horizontalAdvance(label) + pad_x * 2)
            bg, fg, bd = _pill_colors(token, dark)
            pill = QRectF(x, y, pill_w, pill_h)
            painter.setBrush(bg)
            painter.setPen(bd)
            painter.drawRoundedRect(pill, pill_h / 2.0, pill_h / 2.0)
            painter.setPen(fg)
            painter.drawText(pill, Qt.AlignCenter, label)
            x += pill_w + gap
        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        base = super().sizeHint(option, index)
        text = str(index.data(Qt.DisplayRole) or "")
        tokens = self._tokens(text)
        if not tokens:
            return QSize(base.width(), max(38, base.height()))
        font = QFont(option.font)
        font.setPixelSize(12)
        font.setWeight(QFont.DemiBold)
        metrics = QFontMetrics(font)
        width = 14 + sum(metrics.horizontalAdvance(t) + 18 for t in tokens) + 5 * max(0, len(tokens) - 1)
        return QSize(max(base.width(), width), max(38, base.height()))
