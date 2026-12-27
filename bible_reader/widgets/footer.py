"""Нижняя панель области чтения: переходы по главам, счётчик и подсказки."""
from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class FooterBar(QWidget):
    prevClicked = Signal()
    nextClicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("FooterBar")
        self.setFixedHeight(52)
        self._anchor_provider: Optional[Callable[[], int]] = None
        self._counter_text = ""
        self._hints_text = ""

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 12, 6)
        lay.setSpacing(12)

        self.btn_prev = QPushButton(self)
        self.btn_prev.setObjectName("NavBtn")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setMaximumWidth(280)
        self.btn_next = QPushButton(self)
        self.btn_next.setObjectName("NavBtn")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setMaximumWidth(280)

        # Центральный блок (глава + подсказки) не в раскладке: его положение
        # задаётся вручную — по центру текста или по линии разделителя панелей.
        self._center = QWidget(self)
        center = QVBoxLayout(self._center)
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(0)
        self.lbl_counter = QLabel(self._center)
        self.lbl_counter.setObjectName("FooterChapter")
        self.lbl_counter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_hints = QLabel(self._center)
        self.lbl_hints.setObjectName("FooterHints")
        self.lbl_hints.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.addWidget(self.lbl_counter)
        center.addWidget(self.lbl_hints)

        lay.addWidget(self.btn_prev)
        lay.addStretch(1)
        lay.addWidget(self.btn_next)
        self._center.raise_()

        self.btn_prev.clicked.connect(self.prevClicked.emit)
        self.btn_next.clicked.connect(self.nextClicked.emit)

    # ── центрирование ──
    def set_center_anchor_provider(self, provider) -> None:
        """Функция возвращает X (в координатах FooterBar), по которому центрировать блок."""
        self._anchor_provider = provider
        self._position_center()

    def refresh_center(self) -> None:
        self._position_center()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._position_center()

    def _position_center(self) -> None:
        if not self.isVisible():
            return
        lay = self.layout()
        if lay is not None:
            lay.activate()
        # в RTL кнопки меняются местами
        first, last = self.btn_prev, self.btn_next
        if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            first, last = last, first
        min_left = first.geometry().right() + 12
        max_right = last.geometry().left() - 12
        if max_right <= min_left:
            return
        if self._anchor_provider is not None:
            anchor = self._anchor_provider()
        else:
            anchor = self.width() / 2.0
        # Чтобы блок реально стоял по центру якоря и не наезжал на кнопки,
        # ограничиваем ширину симметрично вокруг якоря; длинные подсказки
        # аккуратно сокращаем многоточием (полный текст остаётся в tooltip).
        half = max(60.0, min(anchor - min_left, max_right - anchor))
        max_cw = max(60, int(min(max_right - min_left, 2.0 * half)))
        fm_hints = self.lbl_hints.fontMetrics()
        fm_counter = self.lbl_counter.fontMetrics()
        natural = max(
            fm_hints.horizontalAdvance(self._hints_text),
            fm_counter.horizontalAdvance(self._counter_text),
        ) + 4
        cw = max(60, min(natural, max_cw))
        self.lbl_hints.setText(
            fm_hints.elidedText(self._hints_text, Qt.TextElideMode.ElideRight, cw)
        )
        self.lbl_counter.setText(
            fm_counter.elidedText(self._counter_text, Qt.TextElideMode.ElideRight, cw)
        )
        hint = self._center.sizeHint()
        ch = min(max(hint.height(), 30), self.height() - 4)
        if self._center.width() != cw or self._center.height() != ch:
            self._center.setFixedSize(cw, ch)
        x = int(round(anchor - cw / 2.0))
        if x < min_left:
            x = min_left
        if x + cw > max_right:
            x = max(min_left, max_right - cw)
        y = (self.height() - ch) // 2
        self._center.move(x, y)
        self._center.raise_()

    def set_state(
        self,
        prev_label: Optional[str],
        next_label: Optional[str],
        counter: str,
        hints: str,
    ) -> None:
        self.btn_prev.setEnabled(prev_label is not None)
        self.btn_next.setEnabled(next_label is not None)
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self.btn_prev.setText(prev_label or ("→" if rtl else "←"))
        self.btn_next.setText(next_label or ("←" if rtl else "→"))
        self._counter_text = counter
        self._hints_text = hints
        self.lbl_counter.setText(counter)
        self.lbl_hints.setText(hints)
        self.lbl_hints.setToolTip(hints)
        self._position_center()
