"""Нижняя панель области чтения: переходы по главам, счётчик и подсказки."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class FooterBar(QWidget):
    prevClicked = Signal()
    nextClicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("FooterBar")
        self.setFixedHeight(64)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(12)

        self.btn_prev = QPushButton(self)
        self.btn_prev.setObjectName("PillBtn")
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setMaximumWidth(280)
        self.btn_next = QPushButton(self)
        self.btn_next.setObjectName("PillBtn")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setMaximumWidth(280)

        center = QVBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(0)
        self.lbl_counter = QLabel(self)
        self.lbl_counter.setObjectName("FooterChapter")
        self.lbl_counter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_hints = QLabel(self)
        self.lbl_hints.setObjectName("FooterHints")
        self.lbl_hints.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.addWidget(self.lbl_counter)
        center.addWidget(self.lbl_hints)

        lay.addWidget(self.btn_prev)
        lay.addStretch(1)
        lay.addLayout(center)
        lay.addStretch(1)
        lay.addWidget(self.btn_next)

        self.btn_prev.clicked.connect(self.prevClicked.emit)
        self.btn_next.clicked.connect(self.nextClicked.emit)

    def set_state(
        self,
        prev_label: Optional[str],
        next_label: Optional[str],
        counter: str,
        hints: str,
    ) -> None:
        self.btn_prev.setEnabled(prev_label is not None)
        self.btn_next.setEnabled(next_label is not None)
        self.btn_prev.setText(prev_label or "←")
        self.btn_next.setText(next_label or "→")
        self.lbl_counter.setText(counter)
        self.lbl_hints.setText(hints)
        self.lbl_hints.setToolTip(hints)
