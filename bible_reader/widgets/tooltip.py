"""Свой «стеклянный» тултип: скруглённая полупрозрачная плашка с тенью.

Стандартный QToolTip на Windows остаётся непрозрачным даже с rgba в QSS
(под ним рисуется системный фон), поэтому подсказки рисуем сами: безрамочное
прозрачное окно-подсказка, показывается по QEvent.ToolTip из MainWindow."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QWidget

from ..theme import Palette


class GlassTooltip(QWidget):
    SHADOW = 8
    RADIUS = 10

    def __init__(self, palette: Palette):
        super().__init__(
            None,
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._palette = palette

        lay = QHBoxLayout(self)
        lay.setContentsMargins(self.SHADOW + 12, self.SHADOW + 7, self.SHADOW + 12, self.SHADOW + 7)
        lay.setSpacing(0)
        self.label = QLabel(self)
        self.label.setObjectName("GlassTooltipLabel")
        self.label.setWordWrap(False)
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self.label)

        f = QFont(self.label.font())
        f.setPixelSize(12)
        self.label.setFont(f)

    def set_palette(self, pal: Palette) -> None:
        self._palette = pal
        self._apply_label_color()
        self.update()

    def _apply_label_color(self) -> None:
        self.label.setStyleSheet(
            f"color: {self._palette.text}; background: transparent; border: none;"
        )

    def show_text(self, text: str, global_pos: QPoint) -> None:
        if not text:
            self.hide_tip()
            return
        self.label.setText(text)
        self._apply_label_color()
        self.adjustSize()
        w, h = self.width(), self.height()
        x = global_pos.x() + 14
        y = global_pos.y() + 20
        scr = QApplication.screenAt(global_pos) or QApplication.primaryScreen()
        if scr is not None:
            geo = scr.availableGeometry()
            if x + w > geo.right():
                x = global_pos.x() - w + 8
            if y + h > geo.bottom():
                y = global_pos.y() - h - 4
            x = max(geo.left(), min(x, geo.right() - w))
            y = max(geo.top(), min(y, geo.bottom() - h))
        self.move(x, y)
        self.show()
        self.raise_()
        self.update()

    def hide_tip(self) -> None:
        if self.isVisible():
            self.hide()

    def paintEvent(self, event) -> None:  # noqa: N802
        pal = self._palette
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(self.SHADOW, self.SHADOW, -self.SHADOW, -self.SHADOW)
        # мягкая тень несколькими слоями
        for i in range(4):
            grow = i * 1.7
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 28 if pal.is_dark else 16))
            p.drawRoundedRect(
                r.adjusted(-grow, -grow + 2.0, grow, grow + 2.0),
                self.RADIUS + grow,
                self.RADIUS + grow,
            )
        # стеклянный фон
        fill = QColor(pal.card if pal.is_dark else pal.page)
        fill.setAlpha(205 if pal.is_dark else 228)
        if pal.is_dark:
            border = QColor(255, 255, 255, 36)
        else:
            border = QColor(0, 0, 0, 26)
        p.setPen(QPen(border, 1.0))
        p.setBrush(fill)
        p.drawRoundedRect(r, self.RADIUS, self.RADIUS)
        # лёгкий блик сверху (стекло)
        gloss = QRectF(r.left() + 1, r.top() + 1, r.width() - 2, r.height() * 0.45)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 12 if pal.is_dark else 60))
        p.drawRoundedRect(gloss, self.RADIUS - 1.0, self.RADIUS - 1.0)
        p.end()
