"""Область чтения: ChapterView (QTextBrowser с якорями стихов) и ReaderPane
(панель одного перевода — в обычном режиме одна, в параллельном две)."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, QPoint, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QApplication,
    QMenu,
    QSizePolicy,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .. import canon, data, i18n, icons, render, theme
from ..data import Chapter, ChapterError, Verse
from ..settings import Settings
from ..theme import Palette
from .common import RoundedComboBox, set_button_icon


def text_families(serif: bool) -> list[str]:
    if serif:
        return ["PT Serif", "Georgia", "Sylfaen", "SimSun", "Microsoft YaHei", "Segoe UI"]
    return ["Inter Variable Text", "Inter Variable", "Segoe UI", "Microsoft YaHei UI", "Sylfaen", "Noto Sans", "Arial"]


# Внутренние поля колонки: текст отступает от краёв viewport на HPAD слева/справа,
# чтобы скруглённая плашка выделения стиха имела одинаковый «воздух» со всех сторон.
HPAD = 12
VPAD = 10
SELECT_RADIUS = 10


class ChapterView(QTextBrowser):
    """Текст главы с типографикой, якорями стихов, контекстным меню и подсветкой."""

    verseActivated = Signal(int, bool, bool)  # стих, Ctrl (добавить), Shift (диапазон)
    copyVersesRequested = Signal(list, bool)  # список стихов, со ссылкой?
    bookmarkToggleRequested = Signal(list)    # список стихов
    postcardRequested = Signal(list)          # список стихов
    copyChapterRequested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Reader")
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.setReadOnly(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.verticalScrollBar().rangeChanged.connect(self._on_scroll_range_changed)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.document().setDocumentMargin(0)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._palette: Palette = theme.palette("dark")
        self._strings = i18n.s("ru")
        self._bookmarks: set[int] = set()
        self._selected_verses: set[int] = set()
        self._column_px: int = 700
        self._serif: bool = True
        self._text_px: int = 21
        self._text_color: str = "#e3e7f0"
        self._rendered_html: str = ""
        self._font_key: Optional[tuple[bool, int]] = None
        self._look_key: Optional[tuple] = None
        self._verse_format_ready = False
        self._press_pos: Optional[QPoint] = None
        self._suppress_click = False
        self._margin_press = False
        # (начало, конец, номер стиха) для каждого фрагмента-якоря стиха
        self._verse_spans: list[tuple[int, int, int]] = []
        self._focus_verse: Optional[int] = None

    # ── внешний вид ──
    def apply_look(self, pal: Palette, settings: Settings) -> None:
        self._palette = pal
        self._strings = i18n.s(settings.lang)
        self._bookmarks = set()
        self._serif = settings.font_serif
        # Типографика Писания не зависит от масштаба интерфейса:
        # размер шрифта и ширина колонки — отдельные настройки.
        self._text_px = max(12, round(settings.font_size))
        self._column_px = max(360, round(settings.column_width))
        self._text_color = pal.text
        # На старте apply_look вызывается несколько раз подряд (тема, язык,
        # отрисовка главы) — не переставляем палитру и шрифт без изменений.
        look_key = (
            pal.id, pal.page, pal.text, pal.accent, pal.accent_soft,
            self._serif, self._text_px, self._column_px,
        )
        if look_key == self._look_key:
            return
        self._look_key = look_key
        # палитра виджета: выделение текста — мягкое, как в теме
        qp = QPalette()
        qp.setColor(QPalette.ColorRole.Base, QColor(pal.page))
        qp.setColor(QPalette.ColorRole.Text, QColor(pal.text))
        qp.setColor(QPalette.ColorRole.Window, QColor(pal.page))
        qp.setColor(QPalette.ColorRole.Highlight, QColor(pal.accent_soft))
        qp.setColor(QPalette.ColorRole.HighlightedText, QColor(pal.text))
        qp.setColor(QPalette.ColorRole.Link, QColor(pal.accent))
        self.setPalette(qp)
        self.viewport().setPalette(qp)
        # Смена темы пересоздаёт QSS и может сбросить шрифт документа к
        # системному — заново применяем выбранный шрифт главы.
        self._font_key = None
        self._apply_document_font()
        self.document().setDocumentMargin(HPAD)
        self._apply_column()

    def _doc_font(self) -> QFont:
        f = QFont()
        f.setFamilies(text_families(self._serif))
        f.setPixelSize(self._text_px)
        return f

    def _apply_document_font(self) -> None:
        key = (self._serif, self._text_px)
        if key == self._font_key:
            return
        self.document().setDefaultFont(self._doc_font())
        self._font_key = key

    def refresh_document_font(self) -> None:
        """Принудительно возвращает шрифт документа после смены QSS/темы."""
        self._font_key = None
        self._apply_document_font()

    def _on_scroll_range_changed(self, _minimum: int, _maximum: int) -> None:
        self._apply_column()

    def set_scrollbar_hidden(self, hidden: bool) -> None:
        """Скрывает полосу прокрутки, сохраняя её место (ширина текста не меняется)."""
        bar = self.verticalScrollBar()
        hidden = bool(hidden)
        if bool(bar.property("scrollHidden")) == hidden:
            return
        bar.setProperty("scrollHidden", hidden)
        bar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, hidden)
        bar.setFocusPolicy(Qt.FocusPolicy.NoFocus if hidden else Qt.FocusPolicy.StrongFocus)
        theme.repolish(bar)
        self._apply_column()

    def _apply_column(self) -> None:
        w = self.width()
        if w <= 0:
            return
        bar = self.verticalScrollBar()
        sbw = bar.sizeHint().width() or 10
        outer = self._column_px + 2 * HPAD
        margin = max(24, (w - sbw - outer) // 2)
        policy = self.verticalScrollBarPolicy()
        if policy == Qt.ScrollBarPolicy.ScrollBarAlwaysOn:
            bar_visible = True
        elif policy == Qt.ScrollBarPolicy.ScrollBarAlwaysOff:
            bar_visible = False
        else:
            bar_visible = bar.maximum() > bar.minimum()
        # Резервируем ширину полосы прокрутки даже когда её нет: иначе при
        # появлении/скрытии скроллбара текст прыгает по ширине и по центру.
        right_margin = margin if bar_visible else margin + sbw
        self.setViewportMargins(margin, 0, right_margin, 0)
        vw = self.viewport().width()
        if vw > 0:
            # QTextEdit не пересчитывает ширину документа после смены отступов
            # viewport — задаём её явно, чтобы колонка переносилась по ширине.
            self.document().setTextWidth(vw)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._apply_column()

    # ── отрисовка выделения стихов скруглёнными плашками ──
    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._paint_highlights(painter)
        painter.end()
        super().paintEvent(event)

    def _paint_highlights(self, painter: QPainter) -> None:
        if not self._verse_spans:
            return
        if not self._selected_verses and self._focus_verse is None:
            return
        pal = self._palette
        vh = self.viewport().height()

        def draw(verse_no: int, fill: str, border: str, alpha: int) -> None:
            rects = [
                r
                for r in self._verse_box_rects(verse_no)
                if not (r.bottom() < -2 or r.top() > vh + 2) and r.width() > 0 and r.height() > 0
            ]
            if not rects:
                return
            bc = QColor(border)
            bc.setAlpha(alpha)
            path = QPainterPath()
            for rect in rects:
                path.addRoundedRect(rect, SELECT_RADIUS, SELECT_RADIUS)
            if len(rects) > 1:
                # абзацный режим: строки-плашки сливаем в один контур
                path = path.simplified()
            painter.setPen(QPen(bc, 1.3))
            painter.setBrush(QColor(fill))
            painter.drawPath(path)

        for v in sorted(self._selected_verses):
            draw(v, pal.accent_soft, pal.accent, 125)
        if self._focus_verse is not None and self._focus_verse not in self._selected_verses:
            draw(self._focus_verse, pal.focus_bg, pal.accent, 70)

    def _verse_box_rects(self, verse_no: int) -> list[QRectF]:
        """Прямоугольники (координаты viewport) под текст стиха — с полями.

        В режиме «по стихам» это одна плашка на всю ширину колонки; в абзацном —
        рамка вокруг выбранного фрагмента абзаца."""
        spans = [(s, e) for (s, e, v) in self._verse_spans if v == verse_no]
        if not spans:
            return []
        start = min(s for s, _ in spans)
        end = max(e for _, e in spans)
        doc = self.document()
        layout = doc.documentLayout()
        vw = self.viewport().width()
        scroll_y = self.verticalScrollBar().value()
        out: list[QRectF] = []
        block = doc.begin()
        while block.isValid():
            bpos = block.position()
            blen = block.length()
            if bpos + blen <= start or bpos >= end:
                block = block.next()
                continue
            block_verses = {v for (s, e, v) in self._verse_spans if bpos <= s < bpos + blen}
            if len(block_verses) <= 1:
                br = layout.blockBoundingRect(block)
                out.append(
                    QRectF(2.0, br.top() - scroll_y - VPAD, vw - 4.0, br.height() + 2 * VPAD)
                )
            else:
                # абзацный режим: вся глава — один блок, собираем строки,
                # попавшие в диапазон [start, end)
                br = layout.blockBoundingRect(block)
                left = br.left()
                tl = block.layout()
                if tl is not None:
                    picked: list[tuple[float, float, float, float]] = []
                    for i in range(tl.lineCount()):
                        line = tl.lineAt(i)
                        ls = bpos + line.textStart()
                        le = ls + line.textLength()
                        if le <= start or ls >= end:
                            continue
                        r = line.naturalTextRect()
                        x1 = r.left() + left
                        x2 = r.right() + left
                        if ls < start:
                            cur = QTextCursor(doc)
                            cur.setPosition(max(bpos, start))
                            x1 = max(x1, self.cursorRect(cur).left() - 2.0)
                        if le > end:
                            cur = QTextCursor(doc)
                            cur.setPosition(min(bpos + blen - 1, end))
                            x2 = min(x2, self.cursorRect(cur).right() + 2.0)
                        picked.append((line.y(), line.height(), x1, x2))
                    if picked:
                        if len(picked) > 1:
                            pitches = [
                                picked[k + 1][0] - picked[k][0] for k in range(len(picked) - 1)
                            ]
                            pitch = sorted(pitches)[len(pitches) // 2]
                        else:
                            pitch = picked[0][1] + 13.0
                        for ly, lh, x1, x2 in picked:
                            # поля перекрывают межстрочный интервал — строки сливаются
                            # в один контур без щелей, с «воздухом» как у режима стихов
                            vp = max(7.0, (pitch - lh) / 2.0 + 1.0)
                            out.append(
                                QRectF(
                                    x1 - 6.0,
                                    br.top() + ly - scroll_y - vp,
                                    max(8.0, x2 - x1 + 12.0),
                                    lh + 2.0 * vp,
                                )
                            )
            block = block.next()
        return out

    # ── HTML и якоря ──
    def set_html(self, html: str, keep_scroll: bool = False) -> None:
        sb = self.verticalScrollBar()
        old_val = sb.value() if keep_scroll else 0
        self._rendered_html = html
        self._verse_format_ready = False
        self.setUpdatesEnabled(False)
        try:
            self._apply_document_font()
            self.setHtml(html)
            self.document().setDocumentMargin(HPAD)
            self._apply_column()
            self._style_verse_anchors()
            if keep_scroll:
                # позицию возвращаем до перерисовки, иначе мелькает начало главы
                self.document().documentLayout().documentSize()
                sb.setValue(min(old_val, sb.maximum()))
        finally:
            self.setUpdatesEnabled(True)
        self._verse_format_ready = True

        def restore():
            sb2 = self.verticalScrollBar()
            if keep_scroll:
                sb2.setValue(min(old_val, sb2.maximum()))
            else:
                sb2.setValue(0)

        QTimer.singleShot(0, restore)

    def _style_verse_anchors(self) -> None:
        """Убирает «ссылочный» синий цвет и подчёркивание у якорей стихов,
        сохраняя фон (подсветку/выделение)."""
        doc = self.document()
        items: list[tuple[int, int, str, Optional[QBrush]]] = []
        spans: list[tuple[int, int, int]] = []
        block = doc.begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    fmt = frag.charFormat()
                    if fmt.isAnchor() and fmt.anchorHref().startswith("verse:"):
                        bg: Optional[QBrush] = None
                        if fmt.hasProperty(QTextFormat.Property.BackgroundBrush):
                            bg = QBrush(fmt.background())
                        href = fmt.anchorHref()
                        items.append((frag.position(), frag.length(), href, bg))
                        try:
                            vnum = int(href.split(":", 1)[1])
                        except ValueError:
                            vnum = 0
                        if vnum:
                            spans.append((frag.position(), frag.position() + frag.length(), vnum))
                it += 1
            block = block.next()
        self._verse_spans = spans
        # Один общий блок правок: без него QTextDocument переверстывает главу
        # после каждого стиха (в Пс. 118 — 176 раз подряд).
        edit = QTextCursor(doc)
        edit.beginEditBlock()
        for pos, length, href, bg in items:
            cur = QTextCursor(doc)
            cur.setPosition(pos)
            cur.setPosition(pos + length, QTextCursor.MoveMode.KeepAnchor)
            nf = QTextCharFormat()
            nf.setAnchor(True)
            nf.setAnchorHref(href)
            nf.setForeground(QColor(self._text_color))
            nf.setFontUnderline(False)
            if bg is not None:
                nf.setBackground(bg)
            cur.mergeCharFormat(nf)
        edit.endEditBlock()

    def update_strings(self, lang: str) -> None:
        self._strings = i18n.s(lang)

    # ── переходы и прокрутка ──
    def _first_verse_pos(self, verse_no: int) -> Optional[int]:
        doc = self.document()
        href = f"verse:{verse_no}"
        block = doc.begin()
        while block.isValid():
            it = block.begin()
            while not it.atEnd():
                frag = it.fragment()
                if frag.isValid():
                    fmt = frag.charFormat()
                    if fmt.isAnchor() and fmt.anchorHref() == href:
                        return frag.position()
                it += 1
            block = block.next()
        return None

    def verse_at(self, pos: QPoint) -> Optional[int]:
        """Стих под точкой `pos` (координаты viewport).

        Выделение работает не только по буквам: клик по пустому месту строки
        справа/слева, по номеру стиха, по зачалу или по полям страницы тоже
        попадает в нужный стих.
        """
        if not self._verse_spans:
            return None
        anchor = self.anchorAt(pos)
        if anchor.startswith("verse:"):
            try:
                return int(anchor.split(":", 1)[1])
            except ValueError:
                return None
        return self._nearest_verse(pos)

    def _nearest_verse(self, pos: QPoint) -> Optional[int]:
        """Стих ближайшей к точке строки: промежутки между строками и стихами
        тоже относятся к стиху. Дальше 24 px от текста — стиха нет."""
        doc = self.document()
        layout = doc.documentLayout()
        x = pos.x()
        y = pos.y() + self.verticalScrollBar().value()
        reach = 24.0
        best: Optional[int] = None
        best_key = (reach, float("inf"))
        block = doc.begin()
        while block.isValid():
            br = layout.blockBoundingRect(block)
            tl = block.layout()
            if tl is not None and br.top() - reach <= y <= br.bottom() + reach:
                bpos = block.position()
                for i in range(tl.lineCount()):
                    line = tl.lineAt(i)
                    top = br.top() + line.y()
                    dy = max(top - y, y - (top + line.height()), 0.0)
                    if dy > best_key[0]:
                        continue
                    ls = bpos + line.textStart()
                    le = ls + line.textLength()
                    for start, end, verse in self._verse_spans:
                        if end <= ls or start >= le:
                            continue
                        x1 = br.left() + line.cursorToX(max(start, ls) - bpos)[0]
                        x2 = br.left() + line.cursorToX(min(end, le) - bpos)[0]
                        key = (dy, max(min(x1, x2) - x, x - max(x1, x2), 0.0))
                        if key < best_key:
                            best, best_key = verse, key
            block = block.next()
        return best

    def center_on_verse(self, verse_no: int, fraction: float = 0.28) -> None:
        pos = self._first_verse_pos(verse_no)
        if pos is None:
            return
        cur = QTextCursor(self.document())
        cur.setPosition(pos)
        rect = self.cursorRect(cur)
        target = int(self.viewport().height() * fraction)
        sb = self.verticalScrollBar()
        sb.setValue(sb.value() + rect.top() - target)

    def event(self, event):  # noqa: N802
        """Клики в полях страницы (вне viewport) QAbstractScrollArea перехватывает
        сама — mousePressEvent для них не вызывается. Ловим их здесь, чтобы
        попадание по пустому месту строки/полю тоже выбирало стих."""
        et = event.type()
        if et == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = self.viewport().mapFromGlobal(event.globalPosition().toPoint())
            self._margin_press = True
            return True
        if (
            et == QEvent.Type.MouseButtonRelease
            and event.button() == Qt.MouseButton.LeftButton
            and self._margin_press
        ):
            self._margin_press = False
            pos = self.viewport().mapFromGlobal(event.globalPosition().toPoint())
            press = self._press_pos
            self._press_pos = None
            if press is not None and (pos - press).manhattanLength() < QApplication.startDragDistance():
                verse = self.verse_at(pos)
                if verse is not None:
                    mods = event.modifiers()
                    ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
                    shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
                    self.verseActivated.emit(verse, ctrl, shift)
                    event.accept()
                    return True
            return super().event(event)
        if et == QEvent.Type.MouseMove:
            # движение по полям страницы (viewport шлёт свои события отдельно)
            pos = self.viewport().mapFromGlobal(event.globalPosition().toPoint())
            if self.verse_at(pos) is not None:
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
        return super().event(event)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = self.viewport().mapFromGlobal(event.globalPosition().toPoint())
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        # двойной клик выделяет слово — не считаем его выбором стиха
        self._suppress_click = True
        super().mouseDoubleClickEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        """Клик по стиху (без протяжки) включает выбор стиха/стихов.

        Ctrl — добавить/убрать стих, Shift — диапазон от последнего клика.
        Shift-клик в QTextBrowser создаёт текстовое выделение, поэтому ориентируемся
        на смещение мыши между нажатием и отпусканием, а не на наличие selection.
        """
        if event.button() == Qt.MouseButton.LeftButton and self._press_pos is not None:
            pos = self.viewport().mapFromGlobal(event.globalPosition().toPoint())
            press = self._press_pos
            self._press_pos = None
            if self._suppress_click:
                self._suppress_click = False
                super().mouseReleaseEvent(event)
                return
            moved = (pos - press).manhattanLength()
            if moved < QApplication.startDragDistance():
                verse = self.verse_at(pos)
                if verse is not None:
                    mods = event.modifiers()
                    ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
                    shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
                    self.verseActivated.emit(verse, ctrl, shift)
                    event.accept()
                    return
        super().mouseReleaseEvent(event)

    def mouseMoveEvent(self, event):  # noqa: N802
        pos = self.viewport().mapFromGlobal(event.globalPosition().toPoint())
        if self.verse_at(pos) is not None:
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self.viewport().unsetCursor()
        self.unsetCursor()
        super().leaveEvent(event)

    def contextMenuEvent(self, event):  # noqa: N802
        pos: QPoint = self.viewport().mapFromGlobal(event.globalPos())
        verse = self.verse_at(pos)
        if verse is not None and verse not in self._selected_verses:
            self.verseActivated.emit(verse, False, False)
        menu = self.build_menu(pos)
        menu.exec(event.globalPos())

    def build_menu(self, pos: QPoint) -> QMenu:
        """Контекстное меню для точки `pos` (в координатах viewport)."""
        verse: Optional[int] = self.verse_at(pos)
        pal = self._palette
        strings = self._strings
        menu = QMenu(self)
        targets: list[int] = []
        if verse is not None:
            if verse in self._selected_verses and len(self._selected_verses) > 1:
                targets = sorted(self._selected_verses)
            else:
                targets = [verse]
        if targets:
            n = len(targets)
            copy_label = strings.copy_verse if n == 1 else i18n.fill(strings.copy_verses, n=n)
            ref_label = strings.copy_with_ref if n == 1 else i18n.fill(strings.copy_verses_ref, n=n)
            act = menu.addAction(icons.icon("copy", pal.text, 16), copy_label)
            act.triggered.connect(lambda *_, ts=targets: self.copyVersesRequested.emit(list(ts), False))
            act = menu.addAction(icons.icon("copy", pal.text, 16), ref_label)
            act.triggered.connect(lambda *_, ts=targets: self.copyVersesRequested.emit(list(ts), True))
            act = menu.addAction(icons.icon("postcard", pal.text, 16), strings.postcard_menu)
            act.triggered.connect(lambda *_, ts=targets: self.postcardRequested.emit(list(ts)))
            all_bm = all(t in self._bookmarks for t in targets)
            bm_icon = icons.icon(
                "bookmark-filled" if all_bm else "bookmark",
                pal.accent if all_bm else pal.text,
                16,
            )
            act = menu.addAction(bm_icon, strings.bookmark_remove if all_bm else strings.bookmark_add)
            act.triggered.connect(lambda *_, ts=targets: self.bookmarkToggleRequested.emit(list(ts)))
            menu.addSeparator()
        act = menu.addAction(icons.icon("book", pal.text, 16), strings.copy_chapter)
        act.triggered.connect(lambda *_: self.copyChapterRequested.emit())
        return menu


class ReaderPane(QWidget):
    """Панель чтения одного перевода: (опциональная шапка) + ChapterView."""

    verseActivated = Signal(int, int, bool, bool)  # pane_index, verse, ctrl, shift
    copyVersesRequested = Signal(int, list, bool)  # pane_index, verses, with_ref
    bookmarkRequested = Signal(int, list)          # pane_index, verses
    postcardRequested = Signal(int, list)          # pane_index, verses
    copyChapterRequested = Signal(int)             # pane_index
    translationChanged = Signal(int, str)          # pane_index, tid

    def __init__(self, pane_index: int, library: data.Library, settings: Settings, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("ReaderPane")
        self.pane_index = pane_index
        self.library = library
        self.settings = settings
        self.translation_id = "ru"
        self.book_idx = 0
        self.chapter_no = 1
        self.chapter_data: Optional[Chapter] = None
        self.focus_verse: Optional[int] = None
        self.selected_verses: set[int] = set()
        self.highlight_terms: list[str] = []
        self.bookmarks: set[int] = set()
        self._palette: Palette = theme.palette(settings.theme)
        self._lang: str = settings.lang

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Шапка панели видна в параллельном режиме у обеих колонок
        self.header = QWidget(self)
        self.header.setObjectName("PaneHeader")
        self.header.setFixedHeight(44)
        hl = QHBoxLayout(self.header)
        hl.setContentsMargins(16, 4, 16, 4)
        hl.setSpacing(8)
        self.translation_combo = RoundedComboBox(self.header)
        self.translation_combo.setMinimumWidth(230)
        self.translation_combo.setMaximumWidth(360)
        self.translation_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        hl.addWidget(self.translation_combo)
        hl.addStretch(1)
        self.header.setVisible(False)
        layout.addWidget(self.header)

        self.view = ChapterView(self)
        layout.addWidget(self.view, 1)

        self.view.verseActivated.connect(
            lambda n, ctrl, shift: self.verseActivated.emit(self.pane_index, n, ctrl, shift)
        )
        self.view.copyVersesRequested.connect(
            lambda vs, wr: self.copyVersesRequested.emit(self.pane_index, list(vs), wr)
        )
        self.view.bookmarkToggleRequested.connect(
            lambda vs: self.bookmarkRequested.emit(self.pane_index, list(vs))
        )
        self.view.postcardRequested.connect(
            lambda vs: self.postcardRequested.emit(self.pane_index, list(vs))
        )
        self.view.copyChapterRequested.connect(
            lambda: self.copyChapterRequested.emit(self.pane_index)
        )
        self.translation_combo.currentIndexChanged.connect(self._on_combo_changed)

        self._fill_translation_combo()

    # ── окружение ──
    def set_environment(self, pal: Palette, lang: str) -> None:
        self._palette = pal
        self._lang = lang
        self.view.apply_look(pal, self.settings)
        # QSS-переполировка (смена темы/сброс настроек) может сбросить шрифт
        # QTextDocument — восстанавливаем его даже при том же наборе настроек.
        self.view.refresh_document_font()
        self._fill_translation_combo()

    def _fill_translation_combo(self) -> None:
        combo = self.translation_combo
        combo.blockSignals(True)
        combo.clear()
        for t in self.library.translations:
            combo.addItem(i18n.translation_name(self._lang, t.id), t.id)
        idx = combo.findData(self.translation_id)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        combo.blockSignals(False)

    def _on_combo_changed(self, index: int) -> None:
        if index < 0:
            return
        tid = self.translation_combo.itemData(index)
        if tid and tid != self.translation_id:
            self.translationChanged.emit(self.pane_index, str(tid))

    def set_translation(self, tid: str, emit: bool = False) -> None:
        self.translation_id = tid
        combo = self.translation_combo
        idx = combo.findData(tid)
        if idx >= 0 and combo.currentIndex() != idx:
            combo.blockSignals(True)
            combo.setCurrentIndex(idx)
            combo.blockSignals(False)
        if emit:
            self.translationChanged.emit(self.pane_index, tid)

    def set_header_visible(self, visible: bool, translation_id: Optional[str] = None) -> None:
        self.header.setVisible(visible)
        if translation_id:
            self.set_translation(translation_id)
        self._fill_translation_combo()

    # ── показ главы ──
    def show_chapter(
        self,
        book_idx: int,
        chapter_no: int,
        *,
        translation_id: Optional[str] = None,
        focus_verse: Optional[int] = None,
        selected_verses: Optional[set[int]] = None,
        highlight_terms: Optional[list[str]] = None,
        bookmarks: Optional[set[int]] = None,
        keep_scroll: bool = False,
    ) -> None:
        if translation_id is not None:
            self.set_translation(translation_id)
        self.book_idx = book_idx
        self.chapter_no = chapter_no
        self.focus_verse = focus_verse
        self.selected_verses = set(selected_verses or set())
        self.highlight_terms = list(highlight_terms or [])
        self.bookmarks = set(bookmarks or set())
        self.render(keep_scroll=keep_scroll)

    def update_selection(self, selected_verses: set[int]) -> None:
        new_set = set(selected_verses)
        if self.selected_verses == new_set:
            return
        self.selected_verses = new_set
        self.render(keep_scroll=True)

    def update_focus(self, focus_verse: Optional[int], highlight_terms: Optional[list[str]] = None) -> None:
        self.focus_verse = focus_verse
        if highlight_terms is not None:
            self.highlight_terms = list(highlight_terms)
        self.render(keep_scroll=not bool(focus_verse))
        if focus_verse:
            QTimer.singleShot(10, lambda: self.view.center_on_verse(focus_verse))

    def render(self, keep_scroll: bool = False) -> None:
        pal = self._palette
        s = i18n.s(self._lang)
        self.view.update_strings(self._lang)
        self.view.apply_look(pal, self.settings)
        self.view._bookmarks = set(self.bookmarks)
        self.view._selected_verses = set(self.selected_verses)
        self.view._focus_verse = self.focus_verse

        books = canon.BOOKS
        if not (0 <= self.book_idx < len(books)):
            self.view.set_html(
                render.build_message_html(
                    "", s.book_absent, pal, max(14, self.settings.font_size)
                ),
                keep_scroll=False,
            )
            self.chapter_data = None
            return
        book = books[self.book_idx]
        tlang = self.library.tlang(self.translation_id)
        translation = self.library.translation(self.translation_id)
        rtl = bool(translation and translation.direction == "rtl")
        title = book.name(tlang)
        subtitle = i18n.fill(s.chapter_short, n=self.chapter_no)
        eff_size = self.settings.font_size
        if not self.library.has_book(self.translation_id, book.id):
            self.chapter_data = None
            msg = " ".join(s.book_absent_long.split())
            self.view.set_html(
                render.build_message_html(title, msg, pal, eff_size), keep_scroll=False
            )
            return
        try:
            chapter = self.library.chapter(self.translation_id, book.id, self.chapter_no)
        except ChapterError as e:
            self.chapter_data = None
            if e.key == "chapter_not_downloaded":
                msg = s.chapter_not_downloaded
            elif e.key == "chapter_bad_json":
                msg = i18n.fill(s.chapter_bad_json, e=e.detail)
            else:
                msg = i18n.fill(s.chapter_read_error, e=e.detail)
            self.view.set_html(
                render.build_message_html(title, msg, pal, eff_size), keep_scroll=False
            )
            return

        self.chapter_data = chapter
        params = render.RenderParams(
            book_title=title,
            subtitle=subtitle,
            verses=chapter.verses,
            palette=pal,
            strings=s,
            font_size=eff_size,
            line_height=self.settings.line_height,
            paragraph=self.settings.paragraph,
            show_numbers=self.settings.show_verse_numbers,
            show_zach=self.settings.show_zach,
            lang=self.library.language(self.translation_id),
            rtl=rtl,
            focus_verse=self.focus_verse,
            selected_verses=self.selected_verses,
            highlight_terms=self.highlight_terms,
            bookmarks=self.bookmarks,
        )
        html = render.build_chapter_html(params)
        self.view.set_html(html, keep_scroll=keep_scroll)
        if not keep_scroll and self.focus_verse:
            fv = self.focus_verse
            QTimer.singleShot(15, lambda: self.view.center_on_verse(fv))
