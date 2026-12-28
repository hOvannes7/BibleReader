"""Боковая панель: поиск книги, дерево книг по заветам и разделам,
сетка глав выбранной книги и прогресс чтения."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import canon, i18n, icons, theme
from ..data import Library
from ..settings import Settings
from ..theme import Palette
from .common import set_button_icon, WheelStepFilter


class BookRow(QFrame):
    """Строка книги: название + число глав; кликабельная, с состоянием «выбрана»."""

    clicked = Signal(int)

    def __init__(self, book_idx: int, name: str, count_text: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.book_idx = book_idx
        self.setObjectName("BookRow")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("selected", False)
        self.setProperty("absent", False)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(6)
        self.name_label = QLabel(name, self)
        self.name_label.setObjectName("RowName")
        self.name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.count_label = QLabel(count_text.split()[0], self)
        self.count_label.setToolTip(count_text)
        self.count_label.setObjectName("RowCount")
        self.count_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.name_label.setWordWrap(True)
        lay.addWidget(self.name_label, 1)
        lay.addWidget(self.count_label)

    def set_selected(self, selected: bool) -> None:
        if bool(self.property("selected")) != selected:
            self.setProperty("selected", selected)
            theme.repolish(self)

    def set_absent(self, absent: bool, tooltip: str = "") -> None:
        self.setProperty("absent", absent)
        self.setCursor(
            Qt.CursorShape.ArrowCursor if absent else Qt.CursorShape.PointingHandCursor
        )
        self.setToolTip(tooltip if absent else "")
        theme.repolish(self)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and not self.property("absent"):
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit(self.book_idx)
        super().mouseReleaseEvent(event)


class Sidebar(QWidget):
    bookSelected = Signal(int)           # индекс книги (открывается 1-я глава)
    chapterSelected = Signal(int, int)   # индекс книги, глава

    def __init__(self, library: Library, settings: Settings, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.library = library
        self.settings = settings
        self.book_idx = 0
        self.chapter_no = 1
        self.translation_id = settings.translation
        self.absent: set[str] = set()
        self.read: dict[str, set[int]] = {}
        self._section_open: dict[str, bool] = {"OT": True, "NT": True}
        self._chips: list[tuple[int, QPushButton]] = []
        self._book_rows: dict[int, BookRow] = {}
        self._lang = settings.lang
        self._palette: Palette = theme.palette(settings.theme)
        self._last_book_for_reveal: Optional[int] = None
        self._click_anchor: Optional[tuple[int, int]] = None  # книга и её Y на экране

        self.setFixedWidth(300)
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 8, 10)
        root.setSpacing(8)

        # Текст поиска книги живёт в шапке программы (поле «Найти книгу»);
        # сайдбар получает текст через set_search_query()
        self.search_query: str = ""

        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("SidebarScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_body = QWidget()
        self.scroll_body.setObjectName("ScrollBody")
        self.list_layout = QVBoxLayout(self.scroll_body)
        self.list_layout.setContentsMargins(0, 0, 6, 6)
        self.list_layout.setSpacing(1)
        self.scroll.setWidget(self.scroll_body)
        self._wheel_books = WheelStepFilter(self.scroll, 120)
        root.addWidget(self.scroll, 1)

        prog_box = QVBoxLayout()
        prog_box.setContentsMargins(2, 2, 6, 0)
        prog_box.setSpacing(6)
        self.progress_label = QLabel(self)
        self.progress_label.setObjectName("Muted")
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setObjectName("ReadProgress")
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        prog_box.addWidget(self.progress_label)
        prog_box.addWidget(self.progress_bar)
        root.addLayout(prog_box)

        self.apply_palette(self._palette)
        self.retranslate()

    # ── внешний вид ──
    def apply_palette(self, pal: Palette) -> None:
        self._palette = pal

    def retranslate(self, lang: Optional[str] = None) -> None:
        if lang:
            if lang == self._lang and self._book_rows:
                # Язык не изменился — дерево уже с нужными подписями,
                # не пересобираем 77 строк на старте повторно.
                return
            self._lang = lang
        self.rebuild()

    def update_strings_only(self, lang: str) -> None:
        self._lang = lang

    # ── состояние ──
    def set_state(
        self,
        book_idx: int,
        chapter_no: int,
        translation_id: str,
        read_map: dict[str, set[int]],
        absent_books: set[str],
    ) -> None:
        book_changed = book_idx != self.book_idx or translation_id != self.translation_id
        self.book_idx = book_idx
        self.chapter_no = chapter_no
        self.translation_id = translation_id
        self.read = read_map
        self.absent = absent_books
        if book_changed or not self._book_rows:
            self.rebuild()
        else:
            self.update_chapter_marks()
            self.rebuild_progress()

    def set_search_query(self, query: str) -> None:
        """Фильтр книг из поля «Найти книгу» в шапке."""
        query = query or ""
        if query == self.search_query:
            return
        self.search_query = query
        self.rebuild()

    def _book_matches(self, book: canon.Book, query: str) -> bool:
        if not query:
            return True
        q = query.lower()
        names = [book.ru, book.en, book.el, book.am, book.zh, book.ar, *book.alt_ru, *book.abbr_ru]
        return any(q in n.lower() for n in names)

    def rebuild(self) -> None:
        s = i18n.s(self._lang)
        pal = self._palette
        query = self.search_query.strip()
        old = self.scroll.verticalScrollBar().value()

        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._chips.clear()
        self._book_rows.clear()

        any_found = False
        for testament in canon.TESTAMENTS:
            all_books = canon.grouped_books(testament)
            groups: list[tuple[str, list[int]]] = []
            for group, indices in all_books:
                filtered = [
                    i for i in indices if self._book_matches(canon.BOOKS[i], query)
                ]
                if filtered:
                    groups.append((group, filtered))
            if not groups:
                continue
            any_found = True
            open_ = True if query else self._section_open.get(testament, True)

            toggle = QPushButton(self.scroll_body)
            toggle.setObjectName("SectionToggle")
            toggle.setCursor(Qt.CursorShape.PointingHandCursor)
            title = s.ot if testament == "OT" else s.nt
            toggle.setText(title)
            set_button_icon(toggle, "chevron-down" if open_ else "chevron-right", pal.text, 16)
            toggle.clicked.connect(lambda _=False, t=testament: self._toggle_section(t))
            self.list_layout.addWidget(toggle)

            if not open_:
                continue

            for group, indices in groups:
                group_title = getattr(s, f"g_{group}", group)
                label = QLabel(group_title, self.scroll_body)
                label.setObjectName("GroupLabel")
                self.list_layout.addSpacing(10)
                self.list_layout.addWidget(label)
                self.list_layout.addSpacing(4)
                # каждый раздел — отдельная карточка, чтобы список не сливался
                card = QFrame(self.scroll_body)
                card.setObjectName("GroupCard")
                box = QVBoxLayout(card)
                box.setContentsMargins(4, 4, 4, 4)
                box.setSpacing(1)
                self.list_layout.addWidget(card)
                for idx in indices:
                    book = canon.BOOKS[idx]
                    row = BookRow(
                        idx,
                        book.name(self._lang),
                        i18n.fill(s.chapters_short, n=self.library.chapter_total(self.translation_id, idx)),
                        card,
                    )
                    absent = book.id in self.absent
                    if absent:
                        row.set_absent(True, s.book_absent)
                    row.set_selected(idx == self.book_idx)
                    row.clicked.connect(self._on_book_clicked)
                    box.addWidget(row)
                    self._book_rows[idx] = row
                    if idx == self.book_idx and not absent and not query:
                        self._build_chapter_grid(idx, book, s, box)
            self.list_layout.addSpacing(12)

        if not any_found:
            empty = QLabel(s.nothing_found, self.scroll_body)
            empty.setObjectName("Muted")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.list_layout.addSpacing(20)
            self.list_layout.addWidget(empty)

        self.list_layout.addStretch(1)
        self.update_chapter_marks()
        self.rebuild_progress()
        anchor, self._click_anchor = self._click_anchor, None
        QTimer.singleShot(0, lambda: self._restore_scroll(old, anchor))

    def _row_top(self, row: BookRow) -> int:
        return row.mapTo(self.scroll_body, QPoint(0, 0)).y()

    def _restore_scroll(self, old: int, anchor: Optional[tuple[int, int]]) -> None:
        bar = self.scroll.verticalScrollBar()
        row = self._book_rows.get(anchor[0]) if anchor else None
        if row is None:
            bar.setValue(old)
            return
        # сначала пересчитываем раскладку, иначе координаты и диапазон старые
        self.list_layout.activate()
        self.scroll_body.adjustSize()
        bar.setValue(self._row_top(row) - anchor[1])

    def _toggle_section(self, testament: str) -> None:
        self._section_open[testament] = not self._section_open.get(testament, True)
        self.rebuild()

    def _build_chapter_grid(self, idx: int, book: canon.Book, s, target: QVBoxLayout) -> None:
        wrap = QWidget(target.parentWidget())
        wrap.setObjectName("ScrollBody")
        grid = QGridLayout(wrap)
        grid.setContentsMargins(0, 4, 0, 8)
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(4)
        cols = 5
        read_set = self.read.get(book.id, set())
        total = self.library.chapter_total(self.translation_id, idx)
        for n in range(1, total + 1):
            btn = QPushButton(str(n), wrap)
            btn.setObjectName("ChapterChip")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            state = "current" if n == self.chapter_no else ("read" if n in read_set else "")
            btn.setProperty("state", state)
            btn.clicked.connect(lambda _=False, ch=n: self.chapterSelected.emit(self.book_idx, ch))
            grid.addWidget(btn, (n - 1) // cols, (n - 1) % cols)
            self._chips.append((n, btn))
        # все главы сразу: вложенная прокрутка перехватывала бы колёсико
        target.addWidget(wrap)

    def update_chapter_marks(self) -> None:
        if not (0 <= self.book_idx < len(canon.BOOKS)):
            return
        book = canon.BOOKS[self.book_idx]
        read_set = self.read.get(book.id, set())
        for n, btn in self._chips:
            state = "current" if n == self.chapter_no else ("read" if n in read_set else "")
            if btn.property("state") != state:
                btn.setProperty("state", state)
                theme.repolish(btn)
        for idx, row in self._book_rows.items():
            row.set_selected(idx == self.book_idx)

    def set_chapter(self, chapter_no: int) -> None:
        self.chapter_no = chapter_no
        self.update_chapter_marks()
        self.rebuild_progress()

    def rebuild_progress(self) -> None:
        s = i18n.s(self._lang)
        tid = self.translation_id
        read_map = self.read
        total = 0
        read_n = 0
        for b in canon.BOOKS:
            avail = set(self.library.available(tid, b.id))
            if not avail:
                continue
            total += len(avail)
            read_n += len(avail & read_map.get(b.id, set()))
        self.progress_bar.setRange(0, max(1, total))
        self.progress_bar.setValue(min(read_n, max(1, total)))
        self.progress_label.setText(i18n.fill(s.progress_line, n=read_n, m=total))

    def _on_book_clicked(self, book_idx: int) -> None:
        row = self._book_rows.get(book_idx)
        if row is not None and book_idx != self.book_idx:
            self._click_anchor = (book_idx, self._row_top(row) - self.scroll.verticalScrollBar().value())
        self.bookSelected.emit(book_idx)

    def reveal_current(self) -> None:
        target: Optional[QWidget] = self._book_rows.get(self.book_idx)
        if self.chapter_no > 1:
            # дальняя глава: ведём прямо к ней, а не к названию книги
            target = next((b for n, b in self._chips if n == self.chapter_no), target)
        if target is not None:
            QTimer.singleShot(0, lambda: self._ensure_visible(target))

    def _ensure_visible(self, widget: QWidget) -> None:
        # после пересборки списка раскладка может быть ещё не посчитана
        self.list_layout.activate()
        self.scroll_body.adjustSize()
        self.scroll.ensureWidgetVisible(widget, 0, 60)

    def focus_search(self) -> None:
        # поле поиска теперь в шапке; метод оставлен для совместимости
        win = self.window()
        tb = getattr(win, "topbar", None)
        if tb is not None:
            tb.book_search.setFocus()
            tb.book_search.selectAll()
