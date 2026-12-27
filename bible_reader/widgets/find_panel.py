"""Панель полнотекстового поиска: индекс строится в фоновом потоке,
результаты подсвечиваются, работает переход по ссылкам вида «Ин 3:16»."""
from __future__ import annotations

import html
from typing import Optional

from PySide6.QtCore import QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import i18n, icons, search, theme
from ..data import Library
from ..settings import Settings
from ..theme import Palette
from .common import set_button_icon


class IndexWorker(QThread):
    built = Signal(str, object)

    def __init__(self, library: Library, tid: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.library = library
        self.tid = tid

    def run(self) -> None:  # noqa: D401
        idx = search.build_index(
            self.library, self.tid, cancelled=self.isInterruptionRequested
        )
        if not self.isInterruptionRequested():
            self.built.emit(self.tid, idx)


class _ResultItem(QWidget):
    def __init__(self, ref: str, text_html: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(2)
        self.ref = QLabel(ref, self)
        self.ref.setObjectName("ResultRef")
        self.text = QLabel(text_html, self)
        self.text.setObjectName("ResultText")
        self.text.setTextFormat(Qt.TextFormat.RichText)
        self.text.setWordWrap(True)
        lay.addWidget(self.ref)
        lay.addWidget(self.text)


class FindPanel(QFrame):
    jumpRequested = Signal(int, int, object, str, str)  # книга, глава, стих?, перевод, запрос
    closed = Signal()

    def __init__(
        self,
        library: Library,
        settings: Settings,
        indexes: dict[str, search.Index],
        building: set[str],
        workers: list,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("FindPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFixedWidth(470)

        self.library = library
        self.settings = settings
        self._indexes = indexes
        self._building = building
        self._workers = workers

        self._tid = settings.translation
        self._lang = settings.lang
        self._palette: Palette = theme.palette(settings.theme)
        self._results: list[int] = []
        self._total = 0
        self._terms: list[str] = []
        self._reference: Optional[search.Reference] = None
        self._query = ""

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(160)
        self._timer.timeout.connect(self._recompute)

        lay = QVBoxLayout(self)
        # Отступ 8 px: внешний радиус панели (16) = внутренний радиус поля (8) + отступ
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.input = QLineEdit(self)
        self.input.setObjectName("FindInput")
        self.input.setClearButtonEnabled(True)
        self.input.textChanged.connect(self._on_text_changed)
        self.input.returnPressed.connect(self._on_return)
        self.input.installEventFilter(self)
        self._input_action = self.input.addAction(
            icons.icon("search", self._palette.text_dim, 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.btn_close = QPushButton(self)
        self.btn_close.setObjectName("IconBtn")
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        set_button_icon(self.btn_close, "close", self._palette.text, 16)
        self.btn_close.clicked.connect(self.closed.emit)
        top.addWidget(self.input, 1)
        top.addWidget(self.btn_close)
        lay.addLayout(top)

        self.btn_ref = QPushButton(self)
        self.btn_ref.setObjectName("FindRow")
        self.btn_ref.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ref.clicked.connect(self._jump_reference)
        self.btn_ref.setVisible(False)
        lay.addWidget(self.btn_ref)

        self.status = QLabel(self)
        self.status.setObjectName("SearchHint")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)

        self.list = QListWidget(self)
        self.list.setObjectName("FindList")
        self.list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.list.itemClicked.connect(self._on_item_clicked)
        self.list.installEventFilter(self)
        self.list.setVisible(False)
        lay.addWidget(self.list)

        self._update_strings()
        self._relayout()

    # ── контекст ──
    def set_context(self, tid: str, lang: str) -> None:
        changed = tid != self._tid or lang != self._lang
        self._tid = tid
        self._lang = lang
        self._update_strings()
        if self.isVisible():
            self.ensure_index(tid)
            self._recompute()
        elif changed:
            self._query = ""

    def set_language(self, lang: str) -> None:
        self._lang = lang
        self._update_strings()
        if self.isVisible():
            self._recompute()

    def _update_strings(self) -> None:
        s = i18n.s(self._lang)
        tname = i18n.translation_name(self._lang, self._tid)
        self.input.setPlaceholderText(i18n.fill(s.search_placeholder, tname=tname))
        self.btn_close.setToolTip(s.settings)  # нейтральная подсказка
        self.btn_close.setToolTip("Esc")
        self._update_ref_btn()
        if not self.input.text().strip():
            self.status.setText(s.search_examples)

    def apply_palette(self, pal: Palette) -> None:
        self._palette = pal
        self._input_action.setIcon(icons.icon("search", pal.text_dim, 16))
        set_button_icon(self.btn_close, "close", pal.text, 16)
        if self.isVisible():
            self._recompute()

    # ── индекс ──
    def ensure_index(self, tid: str) -> None:
        if tid in self._indexes or tid in self._building:
            return
        t = self.library.translation(tid)
        if t is not None and t.chapters_downloaded == 0:
            self._indexes[tid] = search.Index(translation=tid, lang="ru", entries=[])
            return
        self._building.add(tid)
        worker = IndexWorker(self.library, tid, self)
        worker.built.connect(self._on_index_built)
        worker.finished.connect(lambda tid=tid, w=worker: self._on_worker_finished(tid, w))
        self._workers.append(worker)
        worker.start()

    def _on_worker_finished(self, tid: str, worker: object) -> None:
        try:
            self._workers.remove(worker)
        except ValueError:
            pass
        self._building.discard(tid)

    def _on_index_built(self, tid: str, idx: object) -> None:
        self._building.discard(tid)
        if isinstance(idx, search.Index):
            self._indexes[tid] = idx
        if self.isVisible() and tid == self._tid:
            self._recompute()

    # ── открытие/закрытие/позиция ──
    def open(self) -> None:
        self.ensure_index(self._tid)
        self._update_strings()
        self.show()
        self.raise_()
        self.focus_input()
        self._recompute()

    def focus_input(self) -> None:
        self.input.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.input.selectAll()

    def place(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        pw = parent.width()
        w = min(470, max(300, pw - 36))
        if self.width() != w:
            self.setFixedWidth(w)
        self.adjustSize()
        rtl = parent.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self.move(18 if rtl else pw - self.width() - 18, 18)

    def _relayout(self) -> None:
        self.adjustSize()
        if self.isVisible():
            self.place()

    # ── поиск ──
    def _on_text_changed(self, _text: str) -> None:
        self._update_ref_btn()
        self._timer.start()

    def _update_ref_btn(self) -> None:
        s = i18n.s(self._lang)
        query = self.input.text().strip()
        self._reference = (
            search.parse_reference(query, lambda b: self.library.chapter_total(self._tid, b))
            if query
            else None
        )
        if self._reference is not None:
            ref = self._reference
            tlang = self.library.tlang(self._tid)
            label = search.format_ref(ref.book, ref.chapter, ref.verse, tlang)
            self.btn_ref.setText(i18n.fill(s.go_to, label=label))
            self.btn_ref.setVisible(True)
        else:
            self.btn_ref.setVisible(False)

    def _clear_results(self) -> None:
        self._results = []
        self._total = 0
        self.list.clear()
        self.list.setVisible(False)
        self.list.setFixedHeight(0)

    def _recompute(self) -> None:
        self._timer.stop()
        s = i18n.s(self._lang)
        query = self.input.text().strip()
        self._query = query
        self._update_ref_btn()

        if not query:
            self.status.setText(s.search_examples)
            self.status.setVisible(True)
            self._clear_results()
            self._relayout()
            return

        idx = self._indexes.get(self._tid)
        if idx is None:
            self.ensure_index(self._tid)
            self.status.setText(s.search_indexing)
            self.status.setVisible(True)
            self._clear_results()
            self._relayout()
            return

        terms = search.terms(query, idx.lang)
        self._terms = terms
        self._results = []
        self._total = 0
        if terms and not (len(terms) == 1 and len(terms[0]) < 2):
            max_shown = search.MAX_SHOWN
            for i, e in enumerate(idx.entries):
                ok = True
                for t in terms:
                    if t not in e.norm:
                        ok = False
                        break
                if ok:
                    self._total += 1
                    if len(self._results) < max_shown:
                        self._results.append(i)

        self._populate(idx)
        self._update_status()
        self._relayout()

    def _update_status(self) -> None:
        s = i18n.s(self._lang)
        if self._results:
            if self._total > len(self._results):
                self.status.setText(
                    i18n.fill(
                        s.found_first,
                        total=self._total,
                        shown=len(self._results),
                    )
                )
            else:
                self.status.setText(i18n.fill(s.found, n=self._total))
            self.status.setVisible(True)
        elif self._reference is not None:
            self.status.setVisible(False)
        else:
            self.status.setText(s.nothing_found)
            self.status.setVisible(True)

    def _hl_html(self, text: str, lang: str, terms: list[str], pal: Palette) -> str:
        ranges = search.highlight_ranges(text, lang, terms)
        if not ranges:
            return html.escape(text, quote=False)
        parts: list[str] = []
        pos = 0
        for a, b in ranges:
            parts.append(html.escape(text[pos:a], quote=False))
            parts.append(
                f'<span style="background-color:{pal.highlight_bg};">'
                f"{html.escape(text[a:b], quote=False)}</span>"
            )
            pos = b
        parts.append(html.escape(text[pos:], quote=False))
        return "".join(parts)

    def _snippet_html(self, text: str, lang: str, terms: list[str], pal: Palette) -> str:
        max_len = 120
        ranges = search.highlight_ranges(text, lang, terms)
        start = 0
        if ranges:
            start = max(0, ranges[0][0] - 36)
        end = min(len(text), start + max_len)
        if end < len(text):
            sp = text.rfind(" ", start, end)
            if sp > start + max_len * 0.55:
                end = sp
        snip = text[start:end]
        prefix = "… " if start > 0 else ""
        suffix = " …" if end < len(text) else ""
        return prefix + self._hl_html(snip, lang, terms, pal) + suffix

    def _populate(self, idx: search.Index) -> None:
        self.list.clear()
        if not self._results:
            self.list.setVisible(False)
            self.list.setFixedHeight(0)
            return
        pal = self._palette
        tlang = self.library.tlang(self._tid)
        text_w = max(160, self.width() - 68)
        fm = QFontMetrics(self.font())
        ref_h = fm.height() + 2
        total_h = 0
        for ei in self._results:
            e = idx.entries[ei]
            ref = search.format_ref(e.book, e.chapter, e.verse, tlang)
            snip = self._snippet_html(e.text, idx.lang, self._terms, pal)
            w = _ResultItem(ref, snip, self.list)
            w.text.setFixedWidth(text_w)
            text_h = max(fm.height(), w.text.heightForWidth(text_w))
            row_h = 8 + ref_h + 2 + text_h + 8
            item = QListWidgetItem(self.list)
            item.setData(Qt.ItemDataRole.UserRole, (e.book, e.chapter, e.verse))
            item.setSizeHint(QSize(0, row_h))
            self.list.addItem(item)
            self.list.setItemWidget(item, w)
            total_h += row_h + 4
        self.list.setFixedHeight(min(336, max(52, total_h + 4)))
        self.list.setVisible(True)

    # ── действия ──
    def _jump_reference(self) -> None:
        ref = self._reference
        if ref is None:
            return
        self.jumpRequested.emit(
            ref.book, ref.chapter, ref.verse, self._tid, self.input.text().strip()
        )

    def _jump_entry(self, book: int, chapter: int, verse: int) -> None:
        self.jumpRequested.emit(book, chapter, verse, self._tid, self.input.text().strip())

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if data:
            self._jump_entry(int(data[0]), int(data[1]), int(data[2]))

    def _jump_selected(self) -> None:
        item = self.list.currentItem()
        if item is not None:
            self._on_item_clicked(item)

    def _on_return(self) -> None:
        if self._reference is not None:
            self._jump_reference()
        elif self._results:
            idx = self._indexes.get(self._tid)
            if idx is not None:
                e = idx.entries[self._results[0]]
                self._jump_entry(e.book, e.chapter, e.verse)
        self._timer.stop()

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() == event.Type.KeyPress:
            key = event.key()
            if obj is self.input and key == Qt.Key.Key_Down:
                if self.list.count() > 0:
                    self.list.setFocus(Qt.FocusReason.OtherFocusReason)
                    self.list.setCurrentRow(0)
                return True
            if obj is self.list:
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._jump_selected()
                    return True
                if key == Qt.Key.Key_Up and self.list.currentRow() <= 0:
                    self.input.setFocus(Qt.FocusReason.OtherFocusReason)
                    return True
        return super().eventFilter(obj, event)
