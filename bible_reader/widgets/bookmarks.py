"""Окно закладок: список сохранённых стихов с переходом и удалением."""
from __future__ import annotations

from typing import Any, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import canon, i18n, icons, search, theme
from ..data import Library
from ..settings import Settings
from ..theme import Palette
from .common import ThemedDialog, icon_button, set_button_icon


class BookmarkCard(QFrame):
    clicked = Signal(dict)
    deleteClicked = Signal(dict)

    def __init__(self, bm: dict[str, Any], ref_text: str, snippet: str, pal: Palette, tooltip_delete: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.bm = bm
        self.setObjectName("BookmarkRow")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 8, 10)
        lay.setSpacing(8)
        col = QVBoxLayout()
        col.setSpacing(3)
        self.ref_label = QLabel(ref_text, self)
        self.ref_label.setObjectName("ResultRef")
        self.text_label = QLabel(snippet, self)
        self.text_label.setObjectName("ResultText")
        self.text_label.setWordWrap(True)
        col.addWidget(self.ref_label)
        col.addWidget(self.text_label)
        lay.addLayout(col, 1)
        self.btn_del = QPushButton(self)
        self.btn_del.setObjectName("IconBtn")
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.setToolTip(tooltip_delete)
        set_button_icon(self.btn_del, "trash", pal.text_dim, 16)
        self.btn_del.clicked.connect(lambda: self.deleteClicked.emit(self.bm))
        lay.addWidget(self.btn_del, 0, Qt.AlignmentFlag.AlignTop)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self.bm)
        super().mouseReleaseEvent(event)


class BookmarksDialog(ThemedDialog):
    jumpRequested = Signal(dict)
    deleteRequested = Signal(dict)
    clearRequested = Signal()

    def __init__(self, library: Library, settings: Settings, parent: Optional[QWidget] = None):
        self.library = library
        self.settings = settings
        self._palette = theme.palette(settings.theme)
        super().__init__(self._palette, parent)
        self._lang = settings.lang
        self._bookmarks: list[dict[str, Any]] = []
        self._cards: list[BookmarkCard] = []

        self.setObjectName("BookmarksDialog")
        self.setModal(False)
        self.setWindowTitle(i18n.s(self._lang).bookmarks)
        self.setWindowIcon(icons.app_icon(settings.icon))
        self.resize(500 + 28, 600 + 28)
        self.setMinimumSize(420 + 28, 420 + 28)

        s = i18n.s(self._lang)
        root = self.root_layout

        header = QWidget(self.surface)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 14, 12, 10)
        hl.setSpacing(8)
        self.title_label = QLabel(s.bookmarks, header)
        self.title_label.setObjectName("CardTitle")
        hl.addWidget(self.title_label)
        hl.addStretch(1)
        self.btn_clear = QPushButton(s.bookmarks_clear, header)
        self.btn_clear.setObjectName("LinkBtn")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self.clearRequested.emit)
        hl.addWidget(self.btn_clear)
        self.btn_close = icon_button("close", "Esc", self._palette.text, 16, header)
        self.btn_close.clicked.connect(self.close)
        hl.addWidget(self.btn_close)
        self.make_draggable(header)
        root.addWidget(header)

        self.scroll = QScrollArea(self.surface)
        self.scroll.setObjectName("BookmarksScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body = QWidget()
        self.body.setObjectName("ScrollBody")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(14, 4, 14, 14)
        self.body_layout.setSpacing(8)
        self.scroll.setWidget(self.body)
        root.addWidget(self.scroll, 1)

    def apply_palette(self, pal: Palette) -> None:
        self._palette = pal
        set_button_icon(self.btn_close, "close", pal.text, 16)
        for c in self._cards:
            set_button_icon(c.btn_del, "trash", pal.text_dim, 16)

    def set_language(self, lang: str) -> None:
        self._lang = lang
        self.retranslate()
        self.reload()

    def retranslate(self) -> None:
        s = i18n.s(self._lang)
        self.setWindowTitle(s.bookmarks)
        self.title_label.setText(s.bookmarks)
        self.btn_clear.setText(s.bookmarks_clear)
        self.reload()

    def set_bookmarks(self, bookmarks: list[dict[str, Any]], lang: Optional[str] = None) -> None:
        if lang:
            self._lang = lang
        self._bookmarks = list(bookmarks)
        self.retranslate()

    def reload(self) -> None:
        s = i18n.s(self._lang)
        while self.body_layout.count():
            item = self.body_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._cards.clear()

        if not self._bookmarks:
            self.btn_clear.setVisible(False)
            empty = QWidget(self.body)
            el = QVBoxLayout(empty)
            el.setContentsMargins(24, 60, 24, 24)
            el.setSpacing(10)
            ic = QLabel(empty)
            ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ic.setPixmap(icons.render_pixmap("bookmark", self._palette.text_dim, 44, 2.0))
            title = QLabel(s.bookmarks_empty, empty)
            title.setObjectName("CardTitle")
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint = QLabel(s.bookmarks_empty_hint, empty)
            hint.setObjectName("Muted")
            hint.setWordWrap(True)
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            el.addWidget(ic)
            el.addWidget(title)
            el.addWidget(hint)
            el.addStretch(1)
            self.body_layout.addWidget(empty)
            self.body_layout.addStretch(1)
            return

        self.btn_clear.setVisible(True)
        items = sorted(self._bookmarks, key=lambda b: b.get("created", 0), reverse=True)
        for bm in items:
            book_idx = canon.BOOK_INDEX.get(str(bm.get("book", "")))
            if book_idx is None:
                continue
            tid = str(bm.get("translation", ""))
            tlang = self.library.tlang(tid)
            ref = search.format_ref(book_idx, int(bm.get("chapter", 1)), bm.get("verse"), tlang)
            tname = i18n.translation_name(self._lang, tid)
            ref_text = f"{ref}  ·  {tname}"
            raw = str(bm.get("text", "")).strip()
            snippet = raw if len(raw) <= 170 else raw[:167].rstrip() + "…"
            card = BookmarkCard(bm, ref_text, snippet, self._palette, s.__dict__["bookmark_remove"], self.body)
            card.clicked.connect(self.jumpRequested.emit)
            card.deleteClicked.connect(self.deleteRequested.emit)
            self.body_layout.addWidget(card)
            self._cards.append(card)
        self.body_layout.addStretch(1)
