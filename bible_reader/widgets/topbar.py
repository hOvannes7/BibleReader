"""Верхняя панель: боковая панель, навигация по главам, выбор перевода,
поиск, закладки, параллельное чтение, тема и настройки."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QPushButton, QWidget

from .. import i18n
from ..data import Library
from ..theme import Palette
from .common import SearchPill, icon_button, set_button_icon


class TopBar(QWidget):
    sidebarToggled = Signal()
    prevClicked = Signal()
    nextClicked = Signal()
    addressClicked = Signal()
    translationChanged = Signal(str)
    parallelToggled = Signal(bool)
    searchClicked = Signal()
    bookmarksClicked = Signal()
    themeToggled = Signal()
    settingsClicked = Signal()
    minimizeRequested = Signal()
    maximizeRequested = Signal()
    closeRequested = Signal()

    def __init__(self, library: Library, settings_pal: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setFixedHeight(58)
        self._palette = settings_pal
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)

        pal = self._palette
        self.btn_sidebar = icon_button("sidebar", "", pal.text, 18, self)
        self.btn_prev = icon_button("chevron-left", "", pal.text, 18, self)
        self.btn_address = QPushButton(self)
        self.btn_address.setObjectName("PillBtn")
        self.btn_address.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_address.setMinimumWidth(180)
        self.btn_address.setMaximumWidth(280)
        self.btn_next = icon_button("chevron-right", "", pal.text, 18, self)

        lay.addWidget(self.btn_sidebar)
        lay.addSpacing(2)
        lay.addWidget(self.btn_prev)
        lay.addWidget(self.btn_address)
        lay.addWidget(self.btn_next)
        lay.addStretch(1)

        self.combo = QComboBox(self)
        self.combo.setMinimumWidth(235)
        self.combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.combo.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        self.btn_parallel = icon_button("columns", "", pal.text, 18, self)
        self.btn_parallel.setCheckable(True)

        self.search_pill = SearchPill(self)
        self.search_pill.setFixedWidth(148)

        self.btn_bookmarks = icon_button("bookmark", "", pal.text, 18, self)
        self.btn_theme = icon_button("contrast", "", pal.text, 18, self)
        self.btn_settings = icon_button("settings", "", pal.text, 18, self)

        # кнопки окна (своя рамка вместо системной)
        self._is_maximized = False
        self.btn_min = icon_button("win-min", "", pal.text, 18, self)
        self.btn_max = icon_button("win-max", "", pal.text, 18, self)
        self.btn_close = icon_button("win-close", "", pal.text, 18, self)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        lay.addWidget(self.combo)
        lay.addWidget(self.btn_parallel)
        lay.addWidget(self.search_pill)
        lay.addWidget(self.btn_bookmarks)
        lay.addWidget(self.btn_theme)
        lay.addWidget(self.btn_settings)
        lay.addSpacing(4)
        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_max)
        lay.addWidget(self.btn_close)

        self.btn_sidebar.clicked.connect(self.sidebarToggled.emit)
        self.btn_prev.clicked.connect(self.prevClicked.emit)
        self.btn_next.clicked.connect(self.nextClicked.emit)
        self.btn_address.clicked.connect(self.addressClicked.emit)
        self.combo.currentIndexChanged.connect(self._on_combo)
        self.btn_parallel.toggled.connect(self.parallelToggled.emit)
        self.search_pill.clicked.connect(self.searchClicked.emit)
        self.btn_bookmarks.clicked.connect(self.bookmarksClicked.emit)
        self.btn_theme.clicked.connect(self.themeToggled.emit)
        self.btn_settings.clicked.connect(self.settingsClicked.emit)
        self.btn_min.clicked.connect(self.minimizeRequested.emit)
        self.btn_max.clicked.connect(self.maximizeRequested.emit)
        self.btn_close.clicked.connect(self.closeRequested.emit)

    # ── перетаскивание окна за шапку ──
    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            wh = win.windowHandle() if win is not None else None
            if wh is not None and wh.startSystemMove():
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximizeRequested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def _on_combo(self, idx: int) -> None:
        if idx < 0:
            return
        tid = self.combo.itemData(idx)
        if tid:
            self.translationChanged.emit(str(tid))

    # ── данные ──
    def set_translations(self, library: Library, lang: str, current_id: str) -> None:
        self.combo.blockSignals(True)
        self.combo.clear()
        for t in library.translations:
            self.combo.addItem(i18n.translation_name(lang, t.id), t.id)
        idx = self.combo.findData(current_id)
        if idx >= 0:
            self.combo.setCurrentIndex(idx)
        self.combo.blockSignals(False)

    def set_translation(self, tid: str) -> None:
        idx = self.combo.findData(tid)
        if idx >= 0 and self.combo.currentIndex() != idx:
            self.combo.blockSignals(True)
            self.combo.setCurrentIndex(idx)
            self.combo.blockSignals(False)

    def set_address(self, text: str) -> None:
        self.btn_address.setText(text)

    def set_nav_enabled(self, has_prev: bool, has_next: bool) -> None:
        self.btn_prev.setEnabled(has_prev)
        self.btn_next.setEnabled(has_next)

    def set_parallel_checked(self, checked: bool) -> None:
        self.btn_parallel.blockSignals(True)
        self.btn_parallel.setChecked(checked)
        self.btn_parallel.blockSignals(False)

    # ── локализация и тема ──
    def retranslate(self, s) -> None:
        self.btn_sidebar.setToolTip(s.nav_panel)
        self.btn_prev.setToolTip(s.prev_chapter)
        self.btn_next.setToolTip(s.next_chapter)
        self.btn_address.setToolTip(s.choose_book_chapter)
        self.btn_parallel.setToolTip(s.compare_tooltip)
        self.search_pill.setToolTip(s.search_tooltip)
        self.search_pill.set_text(s.search)
        self.btn_bookmarks.setToolTip(s.bookmarks_tooltip)
        self.btn_theme.setToolTip(s.theme_switch_tooltip)
        self.btn_settings.setToolTip(s.settings_tooltip)
        self.btn_min.setToolTip(s.win_minimize)
        self.btn_max.setToolTip(s.win_restore if self._is_maximized else s.win_maximize)
        self.btn_close.setToolTip(s.win_close)

    def set_maximized(self, maximized: bool, s=None) -> None:
        self._is_maximized = bool(maximized)
        set_button_icon(
            self.btn_max, "win-restore" if maximized else "win-max", self._palette.text, 18
        )
        if s is not None:
            self.btn_max.setToolTip(s.win_restore if maximized else s.win_maximize)

    def apply_palette(self, pal: Palette) -> None:
        self._palette = pal
        self.search_pill.set_palette_colors(pal.text_dim, pal.text)
