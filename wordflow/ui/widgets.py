"""现代学习工作台复用视觉组件：进度环、可视化动作卡片、计划列表卡与指标胶囊。"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from wordflow.ui.theme import accent_color


def badge_icon(kind: str, fg_hex: str, bg_hex: str, size: int = 36) -> QIcon:
    """绘制带柔和底色的圆角矢量小图标，用于可视化入口卡片。"""
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(bg_hex))
    painter.drawRoundedRect(QRectF(0, 0, size, size), 10, 10)

    pen = QPen(QColor(fg_hex))
    pen.setWidthF(1.9)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    s = size / 24.0
    if kind == "video":
        painter.drawRoundedRect(QRectF(4.5 * s, 6.5 * s, 11 * s, 11 * s), 2.2 * s, 2.2 * s)
        painter.drawPolygon([QPointF(15.5 * s, 10 * s), QPointF(20 * s, 7.5 * s), QPointF(20 * s, 16.5 * s), QPointF(15.5 * s, 14 * s)])
    elif kind == "audio":
        painter.drawLine(QPointF(6 * s, 10 * s), QPointF(6 * s, 14 * s))
        painter.drawLine(QPointF(10 * s, 6.5 * s), QPointF(10 * s, 17.5 * s))
        painter.drawLine(QPointF(14 * s, 8.5 * s), QPointF(14 * s, 15.5 * s))
        painter.drawLine(QPointF(18 * s, 10.5 * s), QPointF(18 * s, 13.5 * s))
    elif kind == "image":
        painter.drawRoundedRect(QRectF(4.5 * s, 5.5 * s, 15 * s, 13 * s), 2.5 * s, 2.5 * s)
        painter.drawEllipse(QPointF(9 * s, 9.5 * s), 1.4 * s, 1.4 * s)
        painter.drawPolyline([QPointF(5.5 * s, 16.5 * s), QPointF(10.5 * s, 12.2 * s), QPointF(13.5 * s, 14.8 * s), QPointF(16 * s, 12.5 * s), QPointF(18.8 * s, 16.5 * s)])
    elif kind == "text":
        painter.drawRoundedRect(QRectF(5.5 * s, 4 * s, 13 * s, 16 * s), 2.2 * s, 2.2 * s)
        painter.drawLine(QPointF(8.5 * s, 9 * s), QPointF(15.5 * s, 9 * s))
        painter.drawLine(QPointF(8.5 * s, 12.5 * s), QPointF(15.5 * s, 12.5 * s))
        painter.drawLine(QPointF(8.5 * s, 16 * s), QPointF(12.5 * s, 16 * s))
    elif kind == "read":
        painter.drawRoundedRect(QRectF(5 * s, 5 * s, 14 * s, 14 * s), 3 * s, 3 * s)
        painter.drawPolyline([QPointF(8.5 * s, 12.2 * s), QPointF(11 * s, 14.8 * s), QPointF(16 * s, 9.2 * s)])
    elif kind == "listen":
        painter.drawPolygon([QPointF(5 * s, 9.5 * s), QPointF(9 * s, 9.5 * s), QPointF(13.5 * s, 6 * s), QPointF(13.5 * s, 18 * s), QPointF(9 * s, 14.5 * s), QPointF(5 * s, 14.5 * s)])
        painter.drawArc(QRectF(12.5 * s, 8 * s, 6.5 * s, 8 * s), -50 * 16, 100 * 16)
    elif kind == "speak":
        painter.drawRoundedRect(QRectF(4.5 * s, 5 * s, 15 * s, 10.5 * s), 3 * s, 3 * s)
        painter.drawPolyline([QPointF(9 * s, 15.5 * s), QPointF(8 * s, 19 * s), QPointF(13 * s, 15.5 * s)])
    else:
        painter.drawEllipse(QRectF(5.5 * s, 5.5 * s, 13 * s, 13 * s))
    painter.end()
    return QIcon(pix)


class CircularProgressRing(QWidget):
    """抗锯齿环形进度指示器，用于学习计划工作台主视区。"""

    def __init__(self, parent=None, *, size: int = 96):
        super().__init__(parent)
        self._ratio = 0.0
        self._caption = "掌握进度"
        self.setFixedSize(size, size)

    def set_progress(self, ratio: float, caption: str = "掌握进度") -> None:
        self._ratio = max(0.0, min(1.0, float(ratio)))
        self._caption = caption
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        dark = self.palette().window().color().lightness() < 140
        track = QColor("#26334D" if dark else "#E5ECF6")
        accent = QColor(accent_color("dark" if dark else "light"))
        ink = QColor("#EDF2FA" if dark else "#0F172A")
        muted = QColor("#94A3B8" if dark else "#64748B")

        margin = 8.0
        rect = QRectF(margin, margin, self.width() - margin * 2, self.height() - margin * 2)

        pen_track = QPen(track, 7.5)
        pen_track.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_track)
        painter.drawArc(rect, 0, 360 * 16)

        if self._ratio > 0:
            pen_arc = QPen(accent, 7.5)
            pen_arc.setCapStyle(Qt.RoundCap)
            painter.setPen(pen_arc)
            span = -int(round(self._ratio * 360 * 16))
            painter.drawArc(rect, 90 * 16, span)

        pct = f"{int(round(self._ratio * 100))}%"
        font_val = QFont(self.font())
        font_val.setPixelSize(20)
        font_val.setWeight(QFont.Bold)
        painter.setFont(font_val)
        painter.setPen(ink)
        painter.drawText(QRectF(0, self.height() * 0.24, self.width(), 28), Qt.AlignCenter, pct)

        font_cap = QFont(self.font())
        font_cap.setPixelSize(11)
        painter.setFont(font_cap)
        painter.setPen(muted)
        painter.drawText(QRectF(0, self.height() * 0.57, self.width(), 18), Qt.AlignCenter, self._caption)


class ActionTile(QPushButton):
    """带图标、标题与副标题的可点击卡片按钮（支持单选选中态）。"""

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        *,
        icon_kind: str = "",
        accent_fg: str = "#2563EB",
        accent_bg: str = "#EFF6FF",
        checkable: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("actionTile")
        self.setCheckable(checkable)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumHeight(68 if subtitle else 52)
        self._title_text = title
        self._subtitle_text = subtitle

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 11, 14, 11)
        row.setSpacing(12)
        if icon_kind:
            icon_lbl = QLabel()
            icon_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
            icon_lbl.setPixmap(badge_icon(icon_kind, accent_fg, accent_bg, 34).pixmap(34, 34))
            icon_lbl.setFixedSize(34, 34)
            row.addWidget(icon_lbl)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("tileTitle")
        self.title_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        col.addWidget(self.title_label)
        if subtitle:
            self.subtitle_label = QLabel(subtitle)
            self.subtitle_label.setObjectName("tileSubtitle")
            self.subtitle_label.setWordWrap(True)
            self.subtitle_label.setAttribute(Qt.WA_TransparentForMouseEvents)
            col.addWidget(self.subtitle_label)
        else:
            self.subtitle_label = None
        row.addLayout(col, 1)

    def minimumSizeHint(self) -> QSize:
        return QSize(108, 62 if self._subtitle_text else 48)

    def sizeHint(self) -> QSize:
        return QSize(164, 70 if self._subtitle_text else 52)


class PlanItemCard(QPushButton):
    """左侧计划清单中的可视化卡片项。"""

    def __init__(self, plan_id: int, title: str, tag: str, progress_text: str, ratio: float, parent=None):
        super().__init__(parent)
        self.plan_id = plan_id
        self.setObjectName("planItem")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(86)
        self.setToolTip(title)

        box = QVBoxLayout(self)
        box.setContentsMargins(13, 10, 13, 10)
        box.setSpacing(6)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(6)
        title_lbl = QLabel(title)
        title_lbl.setObjectName("planItemTitle")
        title_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        title_lbl.setMinimumWidth(0)
        title_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        tag_lbl = QLabel(tag)
        tag_lbl.setObjectName("planTag")
        tag_lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        tag_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        top.addWidget(title_lbl, 1)
        top.addWidget(tag_lbl)
        box.addLayout(top)

        bar = QProgressBar()
        bar.setObjectName("miniProgress")
        bar.setRange(0, 100)
        bar.setValue(int(round(max(0.0, min(1.0, ratio)) * 100)))
        bar.setTextVisible(False)
        bar.setFixedHeight(5)
        bar.setAttribute(Qt.WA_TransparentForMouseEvents)
        box.addWidget(bar)

        meta = QLabel(progress_text)
        meta.setObjectName("tileSubtitle")
        meta.setAttribute(Qt.WA_TransparentForMouseEvents)
        box.addWidget(meta)

    def sizeHint(self) -> QSize:
        return QSize(180, 86)


class MetricPill(QFrame):
    """紧凑指标胶囊卡，用于顶部快速概览。"""

    def __init__(self, label: str, value: str = "0", *, tone: str = "default", parent=None):
        super().__init__(parent)
        self.setObjectName("metricPill")
        self.setProperty("tone", tone)
        box = QVBoxLayout(self)
        box.setContentsMargins(11, 8, 11, 8)
        box.setSpacing(2)
        self.caption_label = QLabel(label)
        self.caption_label.setObjectName("muted")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("metricPillValue")
        box.addWidget(self.caption_label)
        box.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)
