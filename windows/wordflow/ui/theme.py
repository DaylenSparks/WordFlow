"""WordFlow 统一现代桌面设计系统（浅色暖雾纸感 + 深色静谧墨蓝）。"""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen


def sidebar_color(mode: str) -> str:
    return "#0C111E" if mode == "dark" else "#131C2E"


def sidebar_is_light(mode: str) -> bool:
    return False


def accent_color(mode: str) -> str:
    return "#60A5FA" if mode == "dark" else "#2563EB"


def nav_icon_colors(mode: str) -> tuple[str, str]:
    if mode == "dark":
        return "#8B9BB5", "#FFFFFF"
    return "#9CB0CC", "#FFFFFF"


def _icon_dir() -> Path:
    folder = Path(tempfile.gettempdir()) / "wordflow_ui_icons_v3"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _paint_icon(kind: str, color_hex: str) -> str:
    safe = color_hex.lstrip("#").lower()
    path = _icon_dir() / f"{kind}_{safe}.png"
    if not path.exists():
        image = QImage(24, 24, QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        color = QColor(color_hex)
        pen = QPen(color)
        pen.setWidthF(2.2)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        if kind == "chevron_down":
            painter.drawPolyline([QPointF(6.5, 9.5), QPointF(12.0, 15.0), QPointF(17.5, 9.5)])
        elif kind == "chevron_up":
            painter.drawPolyline([QPointF(6.5, 14.5), QPointF(12.0, 9.0), QPointF(17.5, 14.5)])
        elif kind == "check":
            pen.setWidthF(2.6)
            painter.setPen(pen)
            painter.drawPolyline([QPointF(5.5, 12.5), QPointF(10.0, 17.0), QPointF(18.5, 7.5)])
        elif kind == "radio_dot":
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(12.0, 12.0), 4.5, 4.5)
        painter.end()
        image.save(str(path), "PNG")
    return path.as_posix()


def build_qss(mode: str) -> str:
    side_bg = sidebar_color(mode)
    if mode == "dark":
        canvas, card, border = "#101624", "#182133", "#26334D"
        text, muted, primary, primary_hover = "#EEF2FA", "#94A3B8", "#3B82F6", "#60A5FA"
        accent_text = "#FFFFFF"
        soft, danger, ok, input_bg = "#1B2A47", "#FB7185", "#34D399", "#111827"
        selection, chip = "#1E3A5F", "#1D283D"
        secondary_hover, accent_line = "#243759", "#3B82F6"
        side_title, side_muted = "#F8FAFC", "#8395B0"
        nav_text, nav_hover_bg, nav_hover_text = "#B6C5DB", "rgba(255, 255, 255, 0.06)", "#FFFFFF"
        nav_on_bg, nav_on_text, nav_on_border = "#2563EB", "#FFFFFF", "#3B82F6"
        dict_bg, dict_text = "rgba(255, 255, 255, 0.06)", "#94A3B8"
        seg_track, seg_active_bg, seg_active_border = "#151D2E", "#222E46", "#334668"
        hero_bg, hero_border = "#182236", "#2B3D5E"
        soft_panel_bg, drop_bg, drop_border = "#141D2E", "#131C2D", "#334B73"
        danger_soft, danger_border = "rgba(251, 113, 133, 0.14)", "rgba(251, 113, 133, 0.36)"
        scroll_handle, scroll_hover = "rgba(148, 163, 184, 0.28)", "rgba(148, 163, 184, 0.50)"
        tag_bg, tag_fg = "#1E2D4A", "#93C5FD"
        pill_green_bg, pill_green_bd = "#092920", "#134E3A"
        pill_amber_bg, pill_amber_bd = "#2D1E08", "#5C3D0E"
        pill_violet_bg, pill_violet_bd = "#21153B", "#422778"
    else:
        canvas, card, border = "#F4F6FA", "#FFFFFF", "#E3E8F2"
        text, muted, primary, primary_hover = "#0F172A", "#64748B", "#2563EB", "#1D4ED8"
        accent_text = "#FFFFFF"
        soft, danger, ok, input_bg = "#EFF6FF", "#DC2626", "#059669", "#FFFFFF"
        selection, chip = "#DBEAFE", "#F1F5F9"
        secondary_hover, accent_line = "#DBEAFE", "#BFDBFE"
        side_title, side_muted = "#F8FAFC", "#8CA0BC"
        nav_text, nav_hover_bg, nav_hover_text = "#C8D5E8", "rgba(255, 255, 255, 0.07)", "#FFFFFF"
        nav_on_bg, nav_on_text, nav_on_border = "#2563EB", "#FFFFFF", "#3B82F6"
        dict_bg, dict_text = "rgba(255, 255, 255, 0.08)", "#B8C7DC"
        seg_track, seg_active_bg, seg_active_border = "#E9EEF6", "#FFFFFF", "#D8E1EE"
        hero_bg, hero_border = "#FFFFFF", "#D8E4FA"
        soft_panel_bg, drop_bg, drop_border = "#F4F7FD", "#F8FAFF", "#B8CDF5"
        danger_soft, danger_border = "#FEF2F2", "#FECACA"
        scroll_handle, scroll_hover = "rgba(100, 116, 139, 0.28)", "rgba(100, 116, 139, 0.50)"
        tag_bg, tag_fg = "#EFF6FF", "#1D4ED8"
        pill_green_bg, pill_green_bd = "#ECFDF5", "#A7F3D0"
        pill_amber_bg, pill_amber_bd = "#FFFBEB", "#FDE68A"
        pill_violet_bg, pill_violet_bd = "#F5F3FF", "#DDD6FE"

    chevron_down = _paint_icon("chevron_down", muted)
    chevron_up = _paint_icon("chevron_up", muted)
    check_icon = _paint_icon("check", accent_text)
    radio_dot = _paint_icon("radio_dot", accent_text)

    return f"""
    QWidget {{
        background: {canvas};
        color: {text};
        font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
        font-size: 14px;
    }}
    QMainWindow, QWidget#shell, QDialog#shell {{ background: {side_bg}; }}
    QDialog {{ background: {canvas}; }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QFrame#stage {{
        background: {canvas};
        border: none;
        border-radius: 18px;
    }}
    QLabel, QCheckBox, QRadioButton {{ background: transparent; }}

    /* ---- 左侧加宽导航栏 ---- */
    QFrame#sidebar {{
        background: {side_bg};
        border: none;
    }}
    QFrame#sidebar QLabel#appTitle {{ color: {side_title}; font-size: 17px; font-weight: 700; }}
    QFrame#sidebar QLabel#muted {{ color: {side_muted}; font-size: 12px; }}
    QFrame#sideDivider {{
        background: rgba(255, 255, 255, 0.08);
        max-height: 1px;
        min-height: 1px;
        border: none;
    }}
    QFrame#sidebar QLabel#dictChip {{
        background: {dict_bg};
        color: {dict_text};
        border-radius: 9px;
        padding: 7px 11px;
        font-size: 12px;
    }}
    QLabel#brandMark {{
        background: {primary};
        color: #FFFFFF;
        border-radius: 11px;
        font-size: 17px;
        font-weight: 700;
    }}
    QWidget#navHost, QScrollArea#sidebarScroll, QScrollArea#sidebarScroll > QWidget {{
        background: {side_bg};
        border: none;
    }}
    QPushButton#nav {{
        text-align: left;
        background: transparent;
        border: 1px solid transparent;
        border-radius: 11px;
        padding: 9px 13px;
        min-height: 24px;
        color: {nav_text};
        font-size: 14px;
        font-weight: 500;
    }}
    QPushButton#nav:hover {{
        background: {nav_hover_bg};
        color: {nav_hover_text};
        border: 1px solid transparent;
        border-radius: 11px;
    }}
    QPushButton#nav:checked {{
        background: {nav_on_bg};
        color: {nav_on_text};
        border: 1px solid {nav_on_border};
        border-radius: 11px;
        font-weight: 700;
    }}
    QPushButton#settingsNav {{
        text-align: left;
        background: transparent;
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 7px 11px;
        min-height: 22px;
        color: {side_muted};
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#settingsNav:hover {{
        background: {nav_hover_bg};
        color: #FFFFFF;
        border-radius: 10px;
    }}
    QPushButton#settingsNav:checked {{
        background: {nav_on_bg};
        color: #FFFFFF;
        border: 1px solid {nav_on_border};
        border-radius: 10px;
        font-weight: 700;
    }}
    QPushButton#importNotice {{
        background: rgba(59, 130, 246, 0.22);
        color: #FFFFFF;
        border: 1px solid rgba(96, 165, 250, 0.45);
        border-radius: 10px;
        padding: 6px 10px;
        font-size: 12px;
        font-weight: 600;
    }}

    /* ---- 顶部分段胶囊切换条 ---- */
    QFrame#sectionBarHost {{
        background: transparent;
        border: none;
    }}
    QFrame#segmentedTrack {{
        background: {seg_track};
        border: none;
        border-radius: 11px;
    }}
    QPushButton#sectionTab {{
        border: 1px solid transparent;
        background: transparent;
        color: {muted};
        border-radius: 8px;
        padding: 5px 15px;
        min-height: 24px;
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton#sectionTab:hover {{
        color: {text};
        background: rgba(128, 128, 128, 0.08);
    }}
    QPushButton#sectionTab:checked {{
        background: {seg_active_bg};
        color: {primary};
        border: 1px solid {seg_active_border};
        border-radius: 8px;
        font-weight: 700;
    }}

    /* ---- 卡片、Hero 与视觉面板 ---- */
    QFrame#card, QFrame#wordCard, QFrame#statCard {{
        background: {card};
        border: 1px solid {border};
        border-radius: 16px;
    }}
    QFrame#wordCard {{
        border-radius: 24px;
    }}
    QFrame#hero {{
        background: {hero_bg};
        border: 1px solid {hero_border};
        border-radius: 18px;
    }}
    QFrame#softPanel {{
        background: {soft_panel_bg};
        border: 1px solid {border};
        border-radius: 12px;
    }}
    QFrame#dropZone {{
        background: {drop_bg};
        border: 1.5px dashed {drop_border};
        border-radius: 16px;
    }}
    QFrame#player {{
        background: {card};
        border: 1px solid {border};
        border-radius: 16px;
    }}
    QFrame#statCard[accent="true"] {{
        background: {soft};
        border: 1px solid {accent_line};
    }}
    QFrame#metricPill {{
        background: {card};
        border: 1px solid {border};
        border-radius: 12px;
    }}
    QFrame#metricPill[tone="green"] {{
        background: {pill_green_bg};
        border: 1px solid {pill_green_bd};
    }}
    QFrame#metricPill[tone="amber"] {{
        background: {pill_amber_bg};
        border: 1px solid {pill_amber_bd};
    }}
    QFrame#metricPill[tone="violet"] {{
        background: {pill_violet_bg};
        border: 1px solid {pill_violet_bd};
    }}
    QFrame#metricPill[tone="blue"] {{
        background: {soft};
        border: 1px solid {accent_line};
    }}
    QLabel#metricPillValue {{
        font-size: 20px;
        font-weight: 700;
        color: {text};
    }}

    /* ---- 排版字阶 ---- */
    QLabel#pageTitle {{
        font-size: 22px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#sectionTitle {{
        font-size: 15px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#muted, QLabel#subtitle, QLabel#progressLabel {{
        color: {muted};
        font-size: 13px;
    }}
    QLabel#tileTitle {{
        font-size: 14px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#tileSubtitle {{
        font-size: 12px;
        color: {muted};
    }}
    QLabel#planItemTitle {{
        font-size: 14px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#planTag {{
        background: {tag_bg};
        color: {tag_fg};
        border-radius: 6px;
        padding: 2px 7px;
        font-size: 11px;
        font-weight: 700;
    }}
    QLabel#stepBadge {{
        background: {soft};
        color: {primary};
        border: 1px solid {accent_line};
        border-radius: 6px;
        padding: 3px 9px;
        font-size: 12px;
        font-weight: 700;
    }}
    QLabel#statValue {{
        font-size: 28px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#heroValue {{
        color: {primary};
        font-size: 38px;
        font-weight: 700;
    }}
    QLabel#wordTitle {{
        font-size: 48px;
        font-weight: 700;
        color: {text};
    }}
    QLabel#phonetic {{
        color: {primary};
        font-size: 16px;
        font-weight: 600;
    }}
    QLabel#sense {{
        font-size: 18px;
        font-weight: 600;
    }}
    QLabel#exampleLine {{ font-size: 16px; }}
    QLabel#listenSentence {{
        font-size: 22px;
        font-weight: 600;
        color: {text};
    }}
    QLabel#banner {{
        background: {soft};
        color: {text};
        border: 1px solid {accent_line};
        border-radius: 12px;
        padding: 11px 14px;
    }}

    /* ---- 可视化卡片按钮与计划列表项 ---- */
    QPushButton#actionTile {{
        background: {card};
        border: 1.5px solid {border};
        border-radius: 14px;
        padding: 0px;
        text-align: left;
    }}
    QPushButton#actionTile:hover {{
        border-color: {accent_line};
        background: {soft_panel_bg};
    }}
    QPushButton#actionTile:checked {{
        background: {soft};
        border: 1.5px solid {primary};
    }}
    QPushButton#planItem {{
        background: {card};
        border: 1.5px solid {border};
        border-radius: 13px;
        padding: 0px;
        text-align: left;
    }}
    QPushButton#planItem:hover {{
        border-color: {accent_line};
        background: {soft_panel_bg};
    }}
    QPushButton#planItem:checked {{
        background: {soft};
        border: 1.5px solid {primary};
    }}

    /* ---- 常规按钮体系 ---- */
    QPushButton {{
        background: {card};
        color: {text};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 7px 14px;
        min-height: 30px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        border-color: {accent_line};
        background: {chip};
    }}
    QPushButton:pressed {{ background: {soft}; }}
    QPushButton:disabled {{ color: {muted}; background: {chip}; border-color: {border}; }}
    QPushButton:checked {{
        background: {soft};
        color: {primary};
        border: 1px solid {accent_line};
        font-weight: 600;
    }}
    QPushButton#metricHelp {{
        background: transparent;
        border: none;
        padding: 0px;
        min-width: 20px;
        max-width: 20px;
        min-height: 20px;
        max-height: 20px;
    }}
    QDialog#helpInfoDialog {{
        background: {canvas};
    }}
    QLabel#helpDialogTitle {{
        font-size: 16px;
        font-weight: 700;
        color: {text};
    }}
    QFrame#helpLeadCard {{
        background: {soft};
        border: 1px solid {accent_line};
        border-radius: 12px;
    }}
    QFrame#helpLeadCard[tone="green"] {{
        background: {pill_green_bg};
        border: 1px solid {pill_green_bd};
    }}
    QLabel#helpLeadText {{
        color: {text};
        font-size: 13px;
        font-weight: 600;
    }}
    QLabel#helpBodyText {{
        color: {text};
        font-size: 13px;
    }}
    QFrame#helpBulletDot {{
        background: {primary};
        border: none;
        border-radius: 3px;
    }}
    QFrame#helpBulletDot[tone="green"] {{
        background: {ok};
    }}
    QFrame#helpDivider {{
        background: {border};
        max-height: 1px;
        min-height: 1px;
        border: none;
    }}
    QPushButton#primary {{
        background: {primary};
        color: {accent_text};
        border: 1px solid {primary};
        font-weight: 700;
        padding: 8px 20px;
    }}
    QPushButton#primary:hover {{ background: {primary_hover}; border-color: {primary_hover}; }}
    QPushButton#primary:disabled {{ background: {chip}; color: {muted}; border-color: {border}; }}
    QPushButton#secondary {{
        background: {soft};
        color: {primary};
        border: 1px solid {accent_line};
        font-weight: 600;
    }}
    QPushButton#secondary:hover {{ background: {secondary_hover}; }}
    QPushButton#secondary:disabled {{
        background: {chip};
        color: {muted};
        border: 1px solid {border};
    }}
    QPushButton#ghostButton {{
        background: transparent;
        color: {muted};
        border: 1px solid transparent;
        font-weight: 500;
        padding: 6px 11px;
    }}
    QPushButton#ghostButton:hover {{
        background: {chip};
        color: {text};
        border-color: {border};
    }}
    QPushButton#danger {{
        background: {danger};
        color: {accent_text};
        border: none;
        font-weight: 700;
    }}
    QPushButton#dangerGhost {{
        background: transparent;
        color: {danger};
        border: 1px solid {danger_border};
        font-weight: 600;
    }}
    QPushButton#dangerGhost:hover {{ background: {danger_soft}; }}
    QPushButton#dangerGhost:disabled {{
        background: {chip};
        color: {muted};
        border: 1px solid {border};
    }}
    QPushButton#pillChip {{
        background: {card};
        color: {muted};
        border: 1px solid {border};
        border-radius: 16px;
        padding: 4px 13px;
        min-height: 24px;
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton#pillChip:hover {{ color: {text}; border-color: {accent_line}; }}
    QPushButton#pillChip:checked {{
        background: {primary};
        color: #FFFFFF;
        border: 1px solid {primary};
    }}
    QPushButton#speedButton {{ padding: 5px 8px; min-height: 26px; border-radius: 8px; }}
    QPushButton[state="correct"] {{ background: {ok}; color: {accent_text}; border: none; }}
    QPushButton[state="wrong"] {{ background: {danger}; color: {accent_text}; border: none; }}
    QPushButton[state="answer"] {{ background: {soft}; color: {text}; border: 1px solid {primary}; }}

    /* ---- 输入、下拉、表格与滚动条 ---- */
    QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QListWidget, QTextBrowser {{
        background: {input_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 6px 10px;
        min-height: 28px;
        selection-background-color: {selection};
        selection-color: {text};
    }}
    QComboBox {{ padding: 6px 32px 6px 11px; }}
    QComboBox::drop-down {{
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 28px;
        border: none;
        background: transparent;
    }}
    QComboBox::down-arrow {{
        image: url("{chevron_down}");
        width: 14px;
        height: 14px;
    }}
    QSpinBox, QDoubleSpinBox {{ padding-right: 26px; }}
    QSpinBox::up-button, QDoubleSpinBox::up-button {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 24px;
        border: none;
        background: transparent;
        margin-top: 2px;
        margin-right: 2px;
    }}
    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 24px;
        border: none;
        background: transparent;
        margin-bottom: 2px;
        margin-right: 2px;
    }}
    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
        image: url("{chevron_up}");
        width: 11px;
        height: 11px;
    }}
    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
        image: url("{chevron_down}");
        width: 11px;
        height: 11px;
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border: 1.5px solid {primary};
    }}
    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 5px;
        border: 1.5px solid {border};
        background: {input_bg};
    }}
    QCheckBox::indicator:hover {{ border-color: {primary}; }}
    QCheckBox::indicator:checked {{
        background: {primary};
        border-color: {primary};
        image: url("{check_icon}");
    }}
    QRadioButton {{ spacing: 7px; }}
    QRadioButton::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 8px;
        border: 1.5px solid {border};
        background: {input_bg};
    }}
    QRadioButton::indicator:hover {{ border-color: {primary}; }}
    QRadioButton::indicator:checked {{
        background: {primary};
        border-color: {primary};
        image: url("{radio_dot}");
    }}
    QComboBox QAbstractItemView {{
        background: {card};
        color: {text};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 4px;
        selection-background-color: {soft};
        selection-color: {primary};
        outline: none;
    }}
    QComboBox QAbstractItemView::item {{ min-height: 30px; padding: 4px 10px; border-radius: 6px; }}
    QTextBrowser#readerBrowser[cardMode="true"] {{
        background: {canvas};
        border: none;
        padding: 0px;
    }}
    QTextBrowser#readerBrowser[cardMode="true"]:focus {{
        border: none;
    }}
    QTableView {{
        background: {card};
        color: {text};
        border: 1px solid {border};
        border-radius: 14px;
        alternate-background-color: {chip};
        selection-background-color: {soft};
        selection-color: {text};
        gridline-color: transparent;
        padding: 4px;
    }}
    QTableView::item {{ padding: 6px 8px; border: none; }}
    QHeaderView::section {{
        background: {card};
        color: {muted};
        border: none;
        border-bottom: 1px solid {border};
        padding: 9px 8px;
        font-size: 12px;
        font-weight: 700;
        text-align: left;
    }}
    QListWidget::item {{ padding: 8px 10px; border-radius: 8px; }}
    QListWidget::item:selected {{ background: {soft}; color: {text}; }}
    QProgressBar {{
        border: none;
        border-radius: 6px;
        background: {border};
        text-align: center;
        min-height: 10px;
        max-height: 12px;
        font-size: 11px;
        font-weight: 600;
        color: {text};
    }}
    QProgressBar::chunk {{ background: {primary}; border-radius: 6px; }}
    QProgressBar#miniProgress {{
        border: none;
        background: {border};
        border-radius: 2px;
        min-height: 5px;
        max-height: 5px;
    }}
    QProgressBar#miniProgress::chunk {{ background: {primary}; border-radius: 2px; }}
    QProgressBar#studyProgress {{
        border: none;
        background: {border};
        border-radius: 4px;
        min-height: 8px;
        max-height: 8px;
    }}
    QProgressBar#studyProgress::chunk {{ background: {primary}; border-radius: 4px; }}
    QSlider::groove:horizontal {{
        height: 6px;
        background: {border};
        border-radius: 3px;
    }}
    QSlider::sub-page:horizontal {{ background: {primary}; border-radius: 3px; }}
    QSlider::handle:horizontal {{
        width: 15px;
        height: 15px;
        margin: -5px 0;
        background: {card};
        border: 2.5px solid {primary};
        border-radius: 8px;
    }}
    QScrollBar:vertical {{ width: 8px; background: transparent; margin: 4px 1px; }}
    QScrollBar:horizontal {{ height: 8px; background: transparent; margin: 1px 4px; }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {scroll_handle};
        border-radius: 4px;
        min-height: 28px;
        min-width: 28px;
    }}
    QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{ background: {scroll_hover}; }}
    QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed {{ background: {primary}; }}
    QScrollArea#sidebarScroll QScrollBar::handle:vertical {{ background: rgba(255, 255, 255, 0.28); }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QToolTip {{
        background: {card};
        color: {text};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 6px 10px;
    }}
    """
