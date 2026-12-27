"""Верхняя панель: боковая панель, навигация по главам, выбор перевода,
поиск, закладки, параллельное чтение, тема и настройки."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QSizePolicy, QWidget

from .. import i18n, icons
from ..data import Library
from ..theme import Palette
from .common import RoundedComboBox, SearchPill, icon_button, set_button_icon


class TopBar(QWidget):
    sidebarToggled = Signal()
    prevClicked = Signal()
    nextClicked = Signal()
    addressClicked = Signal()
    translationChanged = Signal(str)
    parallelToggled = Signal(bool)
    searchClicked = Signal()
    bookSearchChanged = Signal(str)
    bookmarksClicked = Signal()
    themeToggled = Signal()
    settingsClicked = Signal()
    minimizeRequested = Signal()
    maximizeRequested = Signal()
    closeRequested = Signal()

    def __init__(self, library: Library, settings_pal: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setFixedHeight(56)
        self._palette = settings_pal
        self._anchor_provider = None
        self._sidebar_open = True
        self._sidebar_search_width = 300
        pal = self._palette

        # Левая группа: боковая панель + поиск книги (поле занимает ширину сайдбара)
        self.btn_sidebar = icon_button("sidebar", "", pal.text, 18, self)
        self.btn_sidebar.setCheckable(True)
        self.book_search = QLineEdit(self)
        self.book_search.setObjectName("BookSearchInput")
        self.book_search.setClearButtonEnabled(True)
        self.book_search.setMinimumWidth(100)
        self.book_search.setFixedHeight(34)
        self.book_search.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._search_action = self.book_search.addAction(
            icons.icon("search", pal.text_dim, 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        # Центральная группа (адрес и стрелки) — выставляется вручную по центру
        self.btn_prev = icon_button("chevron-left", "", pal.text, 18, self)
        self.btn_address = QPushButton(self)
        self.btn_address.setObjectName("AddressBtn")
        self.btn_address.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_address.setMinimumWidth(180)
        self.btn_address.setMaximumWidth(280)
        self.btn_next = icon_button("chevron-right", "", pal.text, 18, self)

        # Правая группа: перевод, параллельное чтение, поиск-лупа, закладки, тема,
        # настройки и кнопки окна
        self.combo = RoundedComboBox(self)
        self.combo.setMinimumWidth(190)
        self.combo.setMaximumWidth(230)
        self.combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.combo.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        self.btn_parallel = icon_button("columns", "", pal.text, 18, self)
        self.btn_parallel.setCheckable(True)

        self.search_pill = SearchPill(self)
        self.search_pill.setCheckable(True)
        self.search_pill.set_icon_only()

        self.btn_bookmarks = icon_button("bookmark", "", pal.text, 18, self)
        self.btn_bookmarks.setCheckable(True)
        self.btn_theme = icon_button("contrast", "", pal.text, 18, self)
        self.btn_settings = icon_button("settings", "", pal.text, 18, self)
        self.btn_settings.setCheckable(True)

        # кнопки окна (своя рамка вместо системной)
        self._is_maximized = False
        self.btn_min = icon_button("win-min", "", pal.text_dim, 16, self)
        self.btn_max = icon_button("win-max", "", pal.text_dim, 16, self)
        self.btn_close = icon_button("win-close", "", pal.text_dim, 16, self)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for b in (
            self.btn_sidebar, self.btn_prev, self.btn_next, self.btn_parallel,
            self.btn_bookmarks, self.btn_theme, self.btn_settings,
            self.btn_min, self.btn_max, self.btn_close,
        ):
            b.setFixedSize(32, 32)

        self._left = QWidget(self)
        left_lay = QHBoxLayout(self._left)
        left_lay.setContentsMargins(10, 0, 0, 0)
        left_lay.setSpacing(6)
        left_lay.addWidget(self.btn_sidebar)
        left_lay.addWidget(self.book_search, 1)

        self._right = QWidget(self)
        right_lay = QHBoxLayout(self._right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(4)
        right_lay.addWidget(self.combo)
        right_lay.addWidget(self.btn_parallel)
        right_lay.addWidget(self.search_pill)
        right_lay.addWidget(self.btn_bookmarks)
        right_lay.addWidget(self.btn_theme)
        right_lay.addWidget(self.btn_settings)
        right_lay.addSpacing(10)
        right_lay.addWidget(self.btn_min)
        right_lay.addWidget(self.btn_max)
        right_lay.addWidget(self.btn_close)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 8, 10, 8)
        lay.setSpacing(8)
        lay.addWidget(self._left)
        lay.addStretch(1)
        lay.addWidget(self._right)

        self._center = QWidget(self)
        center_lay = QHBoxLayout(self._center)
        center_lay.setContentsMargins(0, 0, 0, 0)
        center_lay.setSpacing(6)
        center_lay.addWidget(self.btn_prev)
        center_lay.addWidget(self.btn_address)
        center_lay.addWidget(self.btn_next)
        self._center.raise_()

        self.btn_sidebar.clicked.connect(self.sidebarToggled.emit)
        self.btn_prev.clicked.connect(self.prevClicked.emit)
        self.btn_next.clicked.connect(self.nextClicked.emit)
        self.btn_address.clicked.connect(self.addressClicked.emit)
        self.combo.currentIndexChanged.connect(self._on_combo)
        self.btn_parallel.toggled.connect(self.parallelToggled.emit)
        self.search_pill.clicked.connect(self.searchClicked.emit)
        self.book_search.textChanged.connect(self.bookSearchChanged.emit)
        self.btn_bookmarks.clicked.connect(self.bookmarksClicked.emit)
        self.btn_theme.clicked.connect(self.themeToggled.emit)
        self.btn_settings.clicked.connect(self.settingsClicked.emit)
        self.btn_min.clicked.connect(self.minimizeRequested.emit)
        self.btn_max.clicked.connect(self.maximizeRequested.emit)
        self.btn_close.clicked.connect(self.closeRequested.emit)

    # ── боковая панель и центрирование адреса ──
    def set_sidebar_open(self, is_open: bool) -> None:
        """Поле «Найти книгу» видно только при открытом сайдбаре."""
        self._sidebar_open = bool(is_open)
        self.btn_sidebar.setChecked(self._sidebar_open)
        self.book_search.setVisible(self._sidebar_open)
        self._left.setFixedWidth(self._sidebar_search_width if self._sidebar_open else 42)
        QTimer.singleShot(0, self._position_center)

    def sync_panel_toggles(self, *, sidebar: bool, bookmarks: bool, search: bool, settings: bool) -> None:
        """Единое состояние кнопок-переключателей шапки (подсветка открытых панелей)."""
        for btn, value in (
            (self.btn_sidebar, sidebar),
            (self.btn_bookmarks, bookmarks),
            (self.search_pill, search),
            (self.btn_settings, settings),
        ):
            if btn.isChecked() != bool(value):
                btn.blockSignals(True)
                btn.setChecked(bool(value))
                btn.blockSignals(False)

    def set_sidebar_search_width(self, width: int) -> None:
        """Ширина левого блока: поле тянется до основного скроллбара сайдбара."""
        width = max(150, int(width))
        if width == self._sidebar_search_width:
            return
        self._sidebar_search_width = width
        if self._sidebar_open:
            self._left.setFixedWidth(width)
            QTimer.singleShot(0, self._position_center)

    def set_center_anchor_provider(self, provider) -> None:
        """Функция возвращает X (в координатах TopBar), по которому центрировать адрес."""
        self._anchor_provider = provider
        self._position_center()

    def refresh_center(self) -> None:
        self._position_center()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._position_center()

    def _position_center(self) -> None:
        # До показа окна геометрия ещё не нужна: не форсируем раскладку
        # (иначе первый DirectWrite-расчёт шрифтов случается ещё до show()).
        if not self.isVisible():
            return
        lay = self.layout()
        if lay is not None:
            lay.activate()
        hint = self._center.sizeHint()
        cw = max(hint.width(), 240)
        ch = max(hint.height(), 36)
        if self._center.width() != cw or self._center.height() != ch:
            self._center.setFixedSize(cw, ch)
        gap = 10
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        # в RTL группы меняются сторонами
        first, last = (self._right, self._left) if rtl else (self._left, self._right)
        left_end = first.geometry().right()
        right_start = last.geometry().left()
        if self._anchor_provider is not None:
            anchor = self._anchor_provider()
        else:
            anchor = self.width() / 2.0
        x = int(round(anchor - cw / 2.0))
        min_x = left_end + gap
        max_x = right_start - gap - cw
        if min_x <= max_x:
            x = max(min_x, min(x, max_x))
        else:
            x = max(min_x, x)
        y = (self.height() - ch) // 2
        self._center.move(x, y)
        self._center.raise_()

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
        # Подсказка нужна только у закрытого поля (полное название перевода,
        # если оно не влезло); пока список открыт, её глушит MainWindow.eventFilter
        self.combo.setToolTip(self.combo.currentText())
        QTimer.singleShot(0, self._position_center)

    def set_translation(self, tid: str) -> None:
        idx = self.combo.findData(tid)
        if idx >= 0 and self.combo.currentIndex() != idx:
            self.combo.blockSignals(True)
            self.combo.setCurrentIndex(idx)
            self.combo.blockSignals(False)
            self.combo.setToolTip(self.combo.currentText())
            QTimer.singleShot(0, self._position_center)

    def set_address(self, text: str) -> None:
        self.btn_address.setText(text)
        self._position_center()

    def set_nav_enabled(self, has_prev: bool, has_next: bool) -> None:
        self.btn_prev.setEnabled(has_prev)
        self.btn_next.setEnabled(has_next)

    def set_parallel_checked(self, checked: bool) -> None:
        self.btn_parallel.blockSignals(True)
        self.btn_parallel.setChecked(checked)
        self.btn_parallel.blockSignals(False)
        # В параллельном режиме у каждой колонки своя шапка с выбором перевода,
        # поэтому общий селектор в верхней панели скрываем — он больше не нужен
        # и только путает, какой перевод за что отвечает.
        self.combo.setVisible(not checked)
        QTimer.singleShot(0, self._position_center)

    # ── локализация и тема ──
    def retranslate(self, s) -> None:
        self.btn_sidebar.setToolTip(s.nav_panel)
        self.book_search.setPlaceholderText(s.find_book)
        self.book_search.setAccessibleName(s.find_book)
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        set_button_icon(self.btn_prev, "chevron-right" if rtl else "chevron-left", self._palette.text, 18)
        set_button_icon(self.btn_next, "chevron-left" if rtl else "chevron-right", self._palette.text, 18)
        self.btn_prev.setToolTip(s.prev_chapter)
        self.btn_next.setToolTip(s.next_chapter)
        self.btn_address.setToolTip(s.choose_book_chapter)
        self.btn_parallel.setToolTip(s.compare_tooltip)
        self.search_pill.setToolTip(s.search_tooltip)
        self.btn_bookmarks.setToolTip(s.bookmarks_tooltip)
        self.btn_theme.setToolTip(s.theme_switch_tooltip)
        self.btn_settings.setToolTip(s.settings_tooltip)
        self.btn_min.setToolTip(s.win_minimize)
        self.btn_max.setToolTip(s.win_restore if self._is_maximized else s.win_maximize)
        self.btn_close.setToolTip(s.win_close)
        QTimer.singleShot(0, self._position_center)

    def set_maximized(self, maximized: bool, s=None) -> None:
        self._is_maximized = bool(maximized)
        set_button_icon(
            self.btn_max, "win-restore" if maximized else "win-max", self._palette.text, 18
        )
        if s is not None:
            self.btn_max.setToolTip(s.win_restore if maximized else s.win_maximize)

    def apply_palette(self, pal: Palette) -> None:
        self._palette = pal
        self._search_action.setIcon(icons.icon("search", pal.text_dim, 16))
        self.search_pill.set_palette_colors(pal.text_dim, pal.text)
