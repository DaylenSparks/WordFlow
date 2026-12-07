"""现代学习工作台复用视觉组件：进度环、可视化动作卡片、计划列表卡与指标胶囊。"""

from __future__ import annotations

import html

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QDialog,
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


VERIFIED_SENSE_HELP = (
    "对一个词义，在无提示下通过看拼写、盲听或聊天独立说出中的任意一项，就计为已验证。"
    "同一词义在不同计划里共享进度。例如，bank 的“银行”和“河岸”分别统计。\n\n"
    "手动加入熟词本会记录单词的掌握状态。词义验证由上述能力练习记录。"
)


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


class MetricHelpButton(QPushButton):
    """自绘圆形帮助按钮，焦点时绘制高对比圆形边线。"""

    def __init__(self, label: str, *, tone: str = "default", parent=None):
        super().__init__("?", parent)
        self._tone = tone
        self._hovered = False
        self.setObjectName("metricHelp")
        self.setFixedSize(20, 20)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setFlat(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(f"{label}说明")
        self.setToolTip(f"查看{label}说明")

    def sizeHint(self) -> QSize:
        return QSize(20, 20)

    def minimumSizeHint(self) -> QSize:
        return QSize(20, 20)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        dark = self.palette().window().color().lightness() < 140
        pressed = self.isDown()
        active = self._hovered or pressed

        if self._tone == "green":
            if dark:
                bg = QColor(52, 211, 153, 56 if active else 28)
                bd = QColor(52, 211, 153, 155 if active else 86)
                fg = QColor("#A7F3D0" if active else "#6EE7B7")
            else:
                bg = QColor(5, 150, 105, 36 if active else 18)
                bd = QColor(5, 150, 105, 135 if active else 68)
                fg = QColor("#065F46" if active else "#047857")
        elif self._tone == "violet":
            if dark:
                bg = QColor(167, 139, 250, 56 if active else 28)
                bd = QColor(167, 139, 250, 155 if active else 86)
                fg = QColor("#DDD6FE" if active else "#C4B5FD")
            else:
                bg = QColor(109, 40, 217, 34 if active else 16)
                bd = QColor(109, 40, 217, 125 if active else 64)
                fg = QColor("#5B21B6" if active else "#6D28D9")
        elif self._tone == "blue":
            if dark:
                bg = QColor(96, 165, 250, 56 if active else 28)
                bd = QColor(96, 165, 250, 155 if active else 86)
                fg = QColor("#BFDBFE" if active else "#93C5FD")
            else:
                bg = QColor(37, 99, 235, 34 if active else 16)
                bd = QColor(37, 99, 235, 125 if active else 64)
                fg = QColor("#1E40AF" if active else "#2563EB")
        else:
            if dark:
                bg = QColor(148, 163, 184, 52 if active else 24)
                bd = QColor(148, 163, 184, 145 if active else 76)
                fg = QColor("#E2E8F0" if active else "#94A3B8")
            else:
                bg = QColor(100, 116, 139, 32 if active else 15)
                bd = QColor(100, 116, 139, 115 if active else 60)
                fg = QColor("#1E293B" if active else "#64748B")

        side = min(self.width(), self.height()) - 2.0
        ox = (self.width() - side) / 2.0
        oy = (self.height() - side) / 2.0
        rect = QRectF(ox, oy, side, side)
        painter.setBrush(bg)
        painter.setPen(QPen(fg, 1.85) if self.hasFocus() else QPen(bd, 1.15))
        painter.drawEllipse(rect)

        # 绘制矢量居中问号（不依赖系统字体度量，任何 DPI 下都清晰居中）
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pen = QPen(fg, 1.55, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        path = QPainterPath()
        path.moveTo(cx - 2.3, cy - 2.2)
        path.cubicTo(cx - 2.3, cy - 4.7, cx + 2.4, cy - 4.7, cx + 2.4, cy - 2.1)
        path.cubicTo(cx + 2.4, cy - 0.5, cx + 0.1, cy - 0.4, cx, cy + 1.1)
        painter.drawPath(path)

        painter.setPen(Qt.NoPen)
        painter.setBrush(fg)
        painter.drawEllipse(QPointF(cx, cy + 3.8), 1.0, 1.0)
        painter.end()


class _HelpBadge(QWidget):
    """说明弹窗左上角精致矢量圆角徽标。"""

    def __init__(self, tone: str = "green", parent=None):
        super().__init__(parent)
        self._tone = tone
        self.setFixedSize(38, 38)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        dark = self.palette().window().color().lightness() < 140
        if self._tone == "green":
            bg = QColor("#092920" if dark else "#ECFDF5")
            bd = QColor("#134E3A" if dark else "#A7F3D0")
            fg = QColor("#34D399" if dark else "#059669")
        else:
            bg = QColor("#1B2A47" if dark else "#EFF6FF")
            bd = QColor("#2B4470" if dark else "#BFDBFE")
            fg = QColor("#60A5FA" if dark else "#2563EB")

        rect = QRectF(1.0, 1.0, self.width() - 2.0, self.height() - 2.0)
        painter.setBrush(bg)
        painter.setPen(QPen(bd, 1.2))
        painter.drawRoundedRect(rect, 11.0, 11.0)

        # 绘制细腻的圆圈与 i 矢量符号
        pen = QPen(fg, 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QRectF(10.0, 10.0, 18.0, 18.0))
        painter.drawLine(QPointF(19.0, 17.5), QPointF(19.0, 23.0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(fg)
        painter.drawEllipse(QPointF(19.0, 14.3), 1.25, 1.25)
        painter.end()


class HelpInfoDialog(QDialog):
    """统一设计语言的指标说明弹窗，替代生硬的原生 QMessageBox。"""

    def __init__(self, title: str, help_text: str, *, tone: str = "green", parent=None):
        super().__init__(parent)
        self.help_title = title
        self.help_text = help_text
        self.setObjectName("helpInfoDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedWidth(448)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        # 1) 顶部标题区
        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(_HelpBadge(tone, self), 0, Qt.AlignVCenter)
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_lbl = QLabel(title)
        title_lbl.setObjectName("helpDialogTitle")
        sub_lbl = QLabel("统计口径与能力验证规则")
        sub_lbl.setObjectName("muted")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        head.addLayout(title_col, 1)
        root.addLayout(head)

        # 2) 结构化说明内容
        paragraphs = [p.strip() for p in (help_text or "").split("\n\n") if p.strip()]
        if paragraphs:
            lead = QFrame()
            lead.setObjectName("helpLeadCard")
            lead.setProperty("tone", tone)
            lead_box = QVBoxLayout(lead)
            lead_box.setContentsMargins(14, 11, 14, 11)
            lead_lbl = QLabel(f"<p style='line-height: 160%; margin: 0;'>{html.escape(paragraphs[0])}</p>")
            lead_lbl.setObjectName("helpLeadText")
            lead_lbl.setWordWrap(True)
            lead_lbl.setTextFormat(Qt.RichText)
            lead_box.addWidget(lead_lbl)
            root.addWidget(lead)

        if len(paragraphs) > 1:
            body_card = QFrame()
            body_card.setObjectName("card")
            body_box = QVBoxLayout(body_card)
            body_box.setContentsMargins(16, 14, 16, 14)
            body_box.setSpacing(11)
            for idx, para in enumerate(paragraphs[1:]):
                if idx > 0:
                    sep = QFrame()
                    sep.setObjectName("helpDivider")
                    body_box.addWidget(sep)
                row = QHBoxLayout()
                row.setSpacing(10)
                dot_wrap = QVBoxLayout()
                dot_wrap.setContentsMargins(0, 7, 0, 0)
                dot = QFrame()
                dot.setObjectName("helpBulletDot")
                dot.setProperty("tone", tone)
                dot.setFixedSize(6, 6)
                dot_wrap.addWidget(dot, 0, Qt.AlignTop)
                dot_wrap.addStretch(1)
                txt = QLabel(f"<p style='line-height: 165%; margin: 0;'>{html.escape(para)}</p>")
                txt.setObjectName("helpBodyText")
                txt.setWordWrap(True)
                txt.setTextFormat(Qt.RichText)
                row.addLayout(dot_wrap)
                row.addWidget(txt, 1)
                body_box.addLayout(row)
            root.addWidget(body_card)

        # 3) 底部操作行
        footer = QHBoxLayout()
        footer.addStretch(1)
        self.ok_button = QPushButton("我知道了")
        self.ok_button.setObjectName("primary")
        self.ok_button.setDefault(True)
        self.ok_button.setMinimumWidth(104)
        self.ok_button.setMinimumHeight(36)
        self.ok_button.setCursor(Qt.PointingHandCursor)
        self.ok_button.clicked.connect(self.accept)
        footer.addWidget(self.ok_button)
        root.addLayout(footer)


def show_help_dialog(parent, title: str, help_text: str, *, tone: str = "green") -> int:
    dialog = HelpInfoDialog(title, help_text, tone=tone, parent=parent)
    return dialog.exec()


class MetricPill(QFrame):
    """紧凑指标胶囊卡，用于顶部快速概览。"""

    def __init__(self, label: str, value: str = "0", *, tone: str = "default", help_text: str = "", parent=None):
        super().__init__(parent)
        self._tone = tone
        self._help_text = help_text
        self.setObjectName("metricPill")
        self.setProperty("tone", tone)
        box = QVBoxLayout(self)
        box.setContentsMargins(11, 8, 11, 8)
        box.setSpacing(2)
        self.caption_label = QLabel(label)
        self.caption_label.setObjectName("muted")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("metricPillValue")
        if help_text:
            header = QHBoxLayout()
            header.setSpacing(6)
            header.addWidget(self.caption_label, 1)
            help_button = MetricHelpButton(label, tone=tone, parent=self)
            help_button.clicked.connect(lambda: show_help_dialog(self, label, help_text, tone=tone))
            header.addWidget(help_button, 0, Qt.AlignVCenter)
            box.addLayout(header)
        else:
            box.addWidget(self.caption_label)
        box.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)
