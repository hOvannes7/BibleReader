"""Диалог «Книга и глава» (Ctrl+O): поиск книги, сетка глав и переход по ссылке."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import canon, i18n, icons, search, theme
from ..data import Library
from ..settings import Settings
from ..theme import Palette
from .common import ThemedDialog, WheelStepFilter


class NavigatorDialog(ThemedDialog):
    def __init__(self, library: Library, settings: Settings, parent: Optional[QWidget] = None):
        self.library = library
        self.settings = settings
        self._lang = settings.lang
        self._tid = settings.translation
        self._palette: Palette = theme.palette(settings.theme)
        super().__init__(self._palette, parent)
        self._current_book = settings.book
        self._current_chapter = settings.chapter
        self.result_ref: Optional[tuple[int, int, Optional[int]]] = None
        self._selected_book: int = settings.book
        self._chips: list[QPushButton] = []
        # В списке — только книги, у которых есть текст хотя бы в одном переводе:
        # пустые слоты второканонических книг без данных не мозолят глаза.
        self._visible_books: list[int] = sorted(
            [
                i
                for i, b in enumerate(canon.BOOKS)
                if any(self.library.has_book(t.id, b.id) for t in self.library.translations)
            ],
            # ветхозаветный канон → второканонические → Новый Завет
            key=lambda i: (0 if canon.BOOKS[i].testament == "OT" else 1, canon.BOOKS[i].order),
        )

        self.setObjectName("NavigatorDialog")
        self.setModal(True)
        self.setWindowTitle(i18n.s(self._lang).nav_title)
        self.setWindowIcon(icons.app_icon(settings.icon))
        self.resize(860 + 28, 590 + 28)
        self.setMinimumSize(700 + 28, 460 + 28)

        s = i18n.s(self._lang)
        self.root_layout.addWidget(self.make_header(s.nav_title))
        content = QWidget(self.surface)
        root = QVBoxLayout(content)
        root.setContentsMargins(18, 4, 18, 16)
        root.setSpacing(12)

        self.input = QLineEdit(self)
        self.input.setObjectName("BigInput")
        self.input.setClearButtonEnabled(True)
        self.input.setPlaceholderText(s.navigator_placeholder)
        self._input_action = self.input.addAction(
            icons.icon("search", self._palette.text_dim, 18),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.input.textChanged.connect(self._on_text_changed)
        self.input.returnPressed.connect(self._on_return)
        self.input.installEventFilter(self)
        root.addWidget(self.input)

        self.go_btn = QPushButton(self)
        self.go_btn.setObjectName("FindRow")
        self.go_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.go_btn.setVisible(False)
        self.go_btn.clicked.connect(self._accept_reference)
        root.addWidget(self.go_btn)

        body = QHBoxLayout()
        body.setSpacing(14)

        self.books_list = QListWidget(self)
        self.books_list.setObjectName("NavBooks")
        self.books_list.setFixedWidth(260)
        self.books_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.books_list.currentItemChanged.connect(self._on_book_changed)
        self.books_list.itemDoubleClicked.connect(self._on_book_double_clicked)
        WheelStepFilter(self.books_list, 108)
        body.addWidget(self.books_list)

        right = QVBoxLayout()
        right.setSpacing(8)
        self.title_label = QLabel(self)
        self.title_label.setObjectName("CardTitle")
        self.subtitle_label = QLabel(self)
        self.subtitle_label.setObjectName("Muted")
        right.addWidget(self.title_label)
        right.addWidget(self.subtitle_label)
        self.chapters_scroll = QScrollArea(self)
        self.chapters_scroll.setObjectName("NavScroll")
        self.chapters_scroll.setWidgetResizable(True)
        self.chapters_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.chapters_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        WheelStepFilter(self.chapters_scroll, 108)
        right.addWidget(self.chapters_scroll, 1)
        body.addLayout(right, 1)
        root.addLayout(body, 1)
        self.root_layout.addWidget(content, 1)

        self._fill_books("")
        self._select_book(self._current_book)

    def _ui_lang_code(self) -> str:
        return self._lang

    def _book_absent(self, book_idx: int) -> bool:
        return not self.library.has_book(self._tid, canon.BOOKS[book_idx].id)

    def _fill_books(self, query: str) -> None:
        self.books_list.blockSignals(True)
        self.books_list.clear()
        q = query.strip().lower()
        for idx in self._visible_books:
            book = canon.BOOKS[idx]
            if q and not any(q in n.lower() for n in book.search_names()):
                continue
            item = QListWidgetItem(book.name(self._ui_lang_code()))
            item.setData(Qt.ItemDataRole.UserRole, idx)
            if self._book_absent(idx):
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
                item.setToolTip(i18n.s(self._lang).book_absent)
            self.books_list.addItem(item)
        self.books_list.blockSignals(False)

    def _select_book(self, book_idx: int) -> None:
        for row in range(self.books_list.count()):
            item = self.books_list.item(row)
            if item.data(Qt.ItemDataRole.UserRole) == book_idx:
                self.books_list.blockSignals(True)
                self.books_list.setCurrentRow(row)
                self.books_list.blockSignals(False)
                self._show_chapters(book_idx)
                self.books_list.scrollToItem(item)
                return
        self._show_chapters(book_idx)

    def _on_text_changed(self, text: str) -> None:
        q = text.strip()
        s = i18n.s(self._lang)
        ref = (
            search.parse_reference(q, lambda b: self.library.chapter_total(self._tid, b)) if q else None
        )
        self._fill_books(q if not ref else "")
        if ref is not None and not self._book_absent(ref.book):
            label = search.format_ref(ref.book, ref.chapter, ref.verse, self._lang)
            self.go_btn.setText(i18n.fill(s.go_to, label=label))
            self.go_btn.setVisible(True)
            self._select_book(ref.book)
        else:
            self.go_btn.setVisible(False)
            # сохранить выбор, если он ещё виден
            current = self.books_list.currentItem()
            if current is not None and current.data(Qt.ItemDataRole.UserRole) is not None:
                self._show_chapters(int(current.data(Qt.ItemDataRole.UserRole)))
            else:
                self._show_chapters(self._selected_book)

    def _accept_reference(self) -> None:
        ref = search.parse_reference(
            self.input.text().strip(), lambda b: self.library.chapter_total(self._tid, b)
        )
        if ref is not None and not self._book_absent(ref.book):
            self._accept(ref.book, ref.chapter, ref.verse)

    def _on_book_changed(self, current: Optional[QListWidgetItem], _prev) -> None:
        if current is None:
            return
        idx = current.data(Qt.ItemDataRole.UserRole)
        if idx is None:
            return
        self._selected_book = int(idx)
        self._show_chapters(self._selected_book)

    def _on_book_double_clicked(self, item: QListWidgetItem) -> None:
        idx = item.data(Qt.ItemDataRole.UserRole)
        if idx is not None and not self._book_absent(int(idx)):
            self._accept(int(idx), 1, None)

    def _show_chapters(self, book_idx: int) -> None:
        s = i18n.s(self._lang)
        if not (0 <= book_idx < len(canon.BOOKS)):
            return
        book = canon.BOOKS[book_idx]
        old_scroll = QWidget()
        self.chapters_scroll.setWidget(old_scroll)
        old_scroll.deleteLater()
        self._chips = []
        total = self.library.chapter_total(self._tid, book_idx)
        self.title_label.setText(book.name(self._ui_lang_code()))
        self.subtitle_label.setText(i18n.fill(s.chapters_short, n=total))

        wrap = QWidget()
        wrap.setObjectName("ScrollBody")
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(2, 4, 8, 8)
        lay.setSpacing(10)

        if self._book_absent(book_idx):
            msg = QLabel(s.book_absent_long, wrap)
            msg.setObjectName("Muted")
            msg.setWordWrap(True)
            lay.addWidget(msg)
            lay.addStretch(1)
            self.chapters_scroll.setWidget(wrap)
            return

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        cols = 7
        pal = self._palette
        for n in range(1, total + 1):
            chip = QPushButton(str(n), wrap)
            chip.setObjectName("ChapterChip")
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            if book_idx == self._current_book and n == self._current_chapter:
                chip.setProperty("state", "current")
            else:
                chip.setProperty("state", "")
            chip.clicked.connect(lambda _=False, ch=n: self._accept(book_idx, ch, None))
            grid.addWidget(chip, (n - 1) // cols, (n - 1) % cols)
            self._chips.append(chip)
        holder = QWidget(wrap)
        holder.setLayout(grid)
        lay.addWidget(holder)
        lay.addStretch(1)
        self.chapters_scroll.setWidget(wrap)

    def _accept(self, book: int, chapter: int, verse: Optional[int]) -> None:
        self.result_ref = (book, chapter, verse)
        self.accept()

    def _on_return(self) -> None:
        text = self.input.text().strip()
        ref = (
            search.parse_reference(text, lambda b: self.library.chapter_total(self._tid, b))
            if text
            else None
        )
        if ref is not None and not self._book_absent(ref.book):
            self._accept(ref.book, ref.chapter, ref.verse)
            return
        # одна видимая книга — переходим к ней
        visible: list[int] = []
        for row in range(self.books_list.count()):
            item = self.books_list.item(row)
            if item.flags() & Qt.ItemFlag.ItemIsEnabled:
                visible.append(int(item.data(Qt.ItemDataRole.UserRole)))
        if len(visible) == 1:
            self._accept(visible[0], 1, None)
        elif not text and 0 <= self._current_book < len(canon.BOOKS):
            self._accept(self._current_book, self._current_chapter, None)

    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self.input and event.type() == event.Type.KeyPress:
            if event.key() == Qt.Key.Key_Down and self.books_list.count() > 0:
                self.books_list.setFocus(Qt.FocusReason.OtherFocusReason)
                if self.books_list.currentRow() < 0:
                    self.books_list.setCurrentRow(0)
                return True
        return super().eventFilter(obj, event)

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        QTimer.singleShot(0, self.input.setFocus)
