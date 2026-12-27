"""Главное окно читалки: сборка интерфейса, навигация, поиск, настройки, закладки."""
from __future__ import annotations

import time
from dataclasses import fields as dataclass_fields
from typing import Optional

from PySide6.QtCore import (
    QCoreApplication,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    Qt,
    QRectF,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QWheelEvent
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDialog,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenu,
    QSlider,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from . import canon, data, i18n, icons, search, settings as settings_mod, theme
from .settings import Settings
from .theme import Palette
from .widgets.bookmarks import BookmarksDialog
from .widgets.common import refresh_icons, round_menu
from .widgets.find_panel import FindPanel
from .widgets.footer import FooterBar
from .widgets.navigator import NavigatorDialog
from .widgets.postcard_dialog import PostcardDialog
from .widgets.reader import ChapterView, ReaderPane
from .widgets.settings_panel import SettingsPanel
from .widgets.sidebar import Sidebar
from .widgets.tooltip import GlassTooltip
from .widgets.topbar import TopBar

class _ResizeHandle(QWidget):
    """Невидимая полоска у края окна без системной рамки: тянет нативный ресайз."""

    def __init__(self, edges, cursor, parent: QWidget):
        super().__init__(parent)
        self._edges = edges
        self.setCursor(cursor)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            wh = win.windowHandle() if win is not None else None
            if wh is not None and wh.startSystemResize(self._edges):
                event.accept()
                return
        super().mousePressEvent(event)


class Toast(QLabel):
    """Всплывающее сообщение внизу области чтения с плавным появлением."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)
        self._anim = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim.setDuration(170)
        self._anim.finished.connect(self._on_anim_finished)
        self._fading_out = False
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._fade_out)
        self.hide()

    def show_message(self, text: str, ms: int = 2200) -> None:
        self._fading_out = False
        self.setText(text)
        self.ensurePolished()
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setStartValue(self._effect.opacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._hide_timer.start(ms)

    def _fade_out(self) -> None:
        self._fading_out = True
        self._anim.stop()
        self._anim.setStartValue(self._effect.opacity())
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _on_anim_finished(self) -> None:
        if self._fading_out and self._effect.opacity() <= 0.02:
            self.hide()

    def reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        x = (parent.width() - self.width()) // 2
        y = parent.height() - self.height() - 84
        self.move(max(8, x), max(8, y))


class PageCorners(QWidget):
    """Накладка поверх текста: скругляет углы страницы со стороны боковой панели."""

    RADIUS = 16

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._palette: Palette = theme.palette(theme.DEFAULT_THEME)

    def set_palette(self, pal: Palette) -> None:
        self._palette = pal
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            p.translate(w, 0)
            p.scale(-1, 1)
        sheet = QPainterPath()
        # правый край уведён за пределы виджета: скругляются только левые углы
        sheet.addRoundedRect(QRectF(0.5, 0.5, w + 2 * self.RADIUS, h - 1), self.RADIUS, self.RADIUS)
        outside = QPainterPath()
        outside.addRect(QRectF(0, 0, w, h))
        p.fillPath(outside.subtracted(sheet), QColor(self._palette.bg))
        p.setPen(QPen(QColor(self._palette.border), 1))
        p.drawPath(sheet)


class ReaderArea(QWidget):
    """Область чтения: один или два ReaderPane + нижняя панель + тост."""

    def __init__(self, library: data.Library, settings: Settings, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("ReaderArea")
        self.library = library
        self.settings = settings
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setHandleWidth(1)
        self.splitter.setChildrenCollapsible(False)
        self.pane_main = ReaderPane(0, library, settings, self)
        self.pane_second = ReaderPane(1, library, settings, self)
        self.splitter.addWidget(self.pane_main)
        self.splitter.addWidget(self.pane_second)
        self.pane_second.hide()
        lay.addWidget(self.splitter, 1)

        self.footer = FooterBar(self)
        lay.addWidget(self.footer, 0)

        self.corners = PageCorners(self)
        self.splitter.installEventFilter(self)
        self.toast = Toast(self)
        self._sync_scroll = False
        self._syncing_scroll = False
        self.pane_main.view.verticalScrollBar().valueChanged.connect(
            lambda value: self._on_scroll_value_changed(0, value)
        )
        self.pane_second.view.verticalScrollBar().valueChanged.connect(
            lambda value: self._on_scroll_value_changed(1, value)
        )
        self._install_wheel_forwarding()

    def _place_corners(self) -> None:
        self.corners.setGeometry(self.splitter.geometry())
        self.corners.raise_()
        self.toast.raise_()

    # ── синхронная прокрутка двух переводов ──
    def sync_scroll_active(self) -> bool:
        return self._sync_scroll

    def configure_sync_scroll(self) -> None:
        """Включает синхронный скролл и убирает полосу прокрутки у первого перевода."""
        active = bool(
            getattr(self.settings, "parallel", False)
            and getattr(self.settings, "sync_scroll", False)
            and not self.pane_second.isHidden()
        )
        self._sync_scroll = active
        # Полосу не убираем из раскладки (иначе меняется ширина текста и он
        # дёргается) — просто делаем её невидимой, место остаётся занятым.
        self.pane_main.view.set_scrollbar_hidden(active)
        if active:
            self._sync_scroll_from(0)

    def _on_scroll_value_changed(self, pane_idx: int, value: int) -> None:
        if not self._sync_scroll or self._syncing_scroll:
            return
        self._sync_scroll_from(pane_idx)

    def _sync_scroll_from(self, pane_idx: int) -> None:
        if self.pane_second.isHidden():
            return
        src = self.pane_main if pane_idx == 0 else self.pane_second
        dst = self.pane_second if pane_idx == 0 else self.pane_main
        src_bar = src.view.verticalScrollBar()
        dst_bar = dst.view.verticalScrollBar()
        src_max = src_bar.maximum()
        dst_max = dst_bar.maximum()
        if dst_max <= 0:
            target = 0
        elif src_max <= 0:
            target = 0
        else:
            target = int(round(src_bar.value() * dst_max / src_max))
        self._syncing_scroll = True
        try:
            if dst_bar.value() != target:
                dst_bar.setValue(target)
        finally:
            self._syncing_scroll = False

    def _install_wheel_forwarding(self) -> None:
        """Колёсико над любой частью области чтения (шапки колонок, поля,
        нижняя панель, разделитель) прокручивает текст нужной колонки."""
        self.installEventFilter(self)
        for w in self.findChildren(QWidget):
            w.installEventFilter(self)

    def _is_native_scroll_widget(self, widget: QWidget) -> bool:
        for pane in (self.pane_main, self.pane_second):
            view = pane.view
            # Только сам viewport и полосы прокрутки умеют крутить текст сами.
            # Клик/колесо по полям ChapterView (viewportMargins) приходят в сам
            # QTextBrowser, откуда колесо надо переслать в его viewport.
            if (
                widget is view.viewport()
                or widget is view.verticalScrollBar()
                or widget is view.horizontalScrollBar()
            ):
                return True
        return False

    def _pane_for_wheel(self, source: QWidget, global_pos: QPointF) -> ReaderPane:
        if not self.pane_second.isVisible():
            return self.pane_main
        w: Optional[QWidget] = source
        while w is not None and w is not self:
            if w is self.pane_second:
                return self.pane_second
            if w is self.pane_main:
                return self.pane_main
            w = w.parentWidget()
        second_left = self.pane_second.mapToGlobal(QPoint(0, 0)).x()
        return self.pane_second if global_pos.x() >= second_left else self.pane_main

    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self.splitter and event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
            self._place_corners()
        if (
            event.type() == QEvent.Type.Wheel
            and isinstance(obj, QWidget)
            and (obj is self or self.isAncestorOf(obj))
        ):
            if self._is_native_scroll_widget(obj):
                return super().eventFilter(obj, event)
            pane = self._pane_for_wheel(obj, event.globalPosition())
            vp = pane.view.viewport()
            local = vp.mapFromGlobal(event.globalPosition().toPoint())
            forwarded = QWheelEvent(
                QPointF(local),
                event.globalPosition(),
                event.pixelDelta(),
                event.angleDelta(),
                event.buttons(),
                event.modifiers(),
                event.phase(),
                event.inverted(),
                event.source(),
            )
            QCoreApplication.sendEvent(vp, forwarded)
            event.accept()
            return True
        return super().eventFilter(obj, event)

    def panes(self) -> tuple[ReaderPane, ReaderPane]:
        return self.pane_main, self.pane_second

    def show_toast(self, text: str, ms: int = 2200) -> None:
        self.toast.show_message(text, ms)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self.toast.reposition()
        for child in self.findChildren(FindPanel):
            if child.isVisible():
                child.place()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.library = data.Library()
        self.settings = settings_mod.load_settings()
        self._clamp_position()
        self._apply_layout_direction()
        self._palette: Palette = theme.palette(self.settings.theme)

        self._indexes: dict[str, search.Index] = {}
        self._building: set[str] = set()
        self._workers: list = []
        self._bookmarks_dialog: Optional[BookmarksDialog] = None

        self._sel_pane: Optional[int] = None
        self._sel_verses: set[int] = set()
        self._sel_anchor: Optional[int] = None
        self._focus_verse: Optional[int] = None
        self._highlight_query: str = ""
        self._fullscreen = False
        self._window_state_restored = False

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(350)
        self._save_timer.timeout.connect(self.save_now)

        self._setup_window()
        self._build_ui()
        self._wire()
        self._sync_topbar_toggles()
        self._setup_resize_handles()

        self._apply_theme(initial=True)
        self._sync_parallel_state()
        self._retranslate_all(keep_scroll=False)

        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    # ───────────────────────────── окно и интерфейс ─────────────────────────────
    def _setup_window(self) -> None:
        s = i18n.s(self.settings.lang)
        # своя рамка: шапка и кнопки окна нарисованы в стиле приложения
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setWindowTitle(s.app_title)
        self.setWindowIcon(icons.app_icon(self.settings.icon))
        self.resize(1600, 900)
        self.setMinimumSize(1120, 640)

    def _setup_resize_handles(self) -> None:
        E = Qt.Edge
        specs = {
            "left": (E.LeftEdge, Qt.CursorShape.SizeHorCursor),
            "right": (E.RightEdge, Qt.CursorShape.SizeHorCursor),
            "top": (E.TopEdge, Qt.CursorShape.SizeVerCursor),
            "bottom": (E.BottomEdge, Qt.CursorShape.SizeVerCursor),
            "tl": (E.LeftEdge | E.TopEdge, Qt.CursorShape.SizeFDiagCursor),
            "tr": (E.RightEdge | E.TopEdge, Qt.CursorShape.SizeBDiagCursor),
            "bl": (E.LeftEdge | E.BottomEdge, Qt.CursorShape.SizeBDiagCursor),
            "br": (E.RightEdge | E.BottomEdge, Qt.CursorShape.SizeFDiagCursor),
        }
        self._handles: dict[str, _ResizeHandle] = {
            key: _ResizeHandle(edges, cursor, self)
            for key, (edges, cursor) in specs.items()
        }

    def _layout_resize_handles(self) -> None:
        handles = getattr(self, "_handles", None)
        if not handles:
            return
        if self.isMaximized() or self.isFullScreen():
            for hnd in handles.values():
                hnd.hide()
            return
        w, h = self.width(), self.height()
        t, c = 4, 10
        geo = {
            "left": (0, c, t, max(0, h - 2 * c)),
            "right": (w - t, c, t, max(0, h - 2 * c)),
            "top": (c, 0, max(0, w - 2 * c), t),
            "bottom": (c, h - t, max(0, w - 2 * c), t),
            "tl": (0, 0, c, c),
            "tr": (w - c, 0, c, c),
            "bl": (0, h - c, c, c),
            "br": (w - c, h - c, c, c),
        }
        for key, hnd in handles.items():
            x, y, ww, hh = geo[key]
            hnd.setGeometry(x, y, ww, hh)
            hnd.show()
            hnd.raise_()

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event):  # noqa: N802
        if event.type() == QEvent.Type.WindowStateChange:
            self.topbar.set_maximized(self.isMaximized(), i18n.s(self.settings.lang))
            self._layout_resize_handles()
            self._position_overlays()
        super().changeEvent(event)

    def _build_ui(self) -> None:
        root = QWidget(self)
        root.setObjectName("Root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        self.topbar = TopBar(self.library, self._palette, root)
        v.addWidget(self.topbar)

        self.body = QWidget(root)
        self.body.setObjectName("Body")
        h = QHBoxLayout(self.body)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        self.sidebar = Sidebar(self.library, self.settings, self.body)
        self.reader_area = ReaderArea(self.library, self.settings, self.body)
        h.addWidget(self.sidebar)
        h.addWidget(self.reader_area, 1)
        v.addWidget(self.body, 1)

        self.sidebar.setVisible(self.settings.sidebar_open)
        self.topbar.set_sidebar_open(self.settings.sidebar_open)
        self.reader_area.corners.setVisible(self.settings.sidebar_open)
        self.topbar.set_center_anchor_provider(self._topbar_anchor_x)
        self.reader_area.footer.set_center_anchor_provider(self._footer_anchor_x)
        self.reader_area.splitter.splitterMoved.connect(self._on_splitter_moved)

        self.settings_panel = SettingsPanel(self.library, self.settings, root)
        self.settings_panel.hide()

        self.find_panel = FindPanel(
            self.library,
            self.settings,
            self._indexes,
            self._building,
            self._workers,
            self.reader_area,
        )
        self.find_panel.hide()

        self._tooltip = GlassTooltip(self._palette)
        self._tooltip_owner: Optional[QWidget] = None

    def _wire(self) -> None:
        tb = self.topbar
        tb.sidebarToggled.connect(self.toggle_sidebar)
        tb.prevClicked.connect(self.prev_chapter)
        tb.nextClicked.connect(self.next_chapter)
        tb.addressClicked.connect(self.open_navigator)
        tb.translationChanged.connect(self.set_translation)
        tb.parallelToggled.connect(self.set_parallel)
        tb.searchClicked.connect(self.toggle_find)
        tb.bookSearchChanged.connect(self._on_book_search_changed)
        tb.bookmarksClicked.connect(self.open_bookmarks)
        tb.themeToggled.connect(self.quick_theme)
        tb.settingsClicked.connect(self.toggle_settings)
        tb.minimizeRequested.connect(self.showMinimized)
        tb.maximizeRequested.connect(self._toggle_maximize)
        tb.closeRequested.connect(self.close)

        sb = self.sidebar
        sb.bookSelected.connect(self._on_sidebar_book)
        sb.chapterSelected.connect(self._on_sidebar_chapter)

        main_pane, second_pane = self.reader_area.panes()
        for pane in (main_pane, second_pane):
            pane.verseActivated.connect(self._on_verse_activated)
            pane.copyVersesRequested.connect(self._on_copy_verses)
            pane.bookmarkRequested.connect(self._on_bookmark_requested)
            pane.postcardRequested.connect(self._on_postcard_requested)
            pane.copyChapterRequested.connect(self._on_copy_chapter)
            pane.translationChanged.connect(self._on_second_translation)

        self.reader_area.footer.prevClicked.connect(self.prev_chapter)
        self.reader_area.footer.nextClicked.connect(self.next_chapter)

        self.find_panel.jumpRequested.connect(self._on_find_jump)
        self.find_panel.closed.connect(self.close_find)

        sp = self.settings_panel
        sp.settingChanged.connect(self._on_setting_changed)
        sp.refreshRequested.connect(self.reload_library)
        sp.resetRequested.connect(self.reset_settings)
        sp.statsResetRequested.connect(self.reset_stats)
        sp.closed.connect(self.close_settings)

    # ───────────────────────────── состояние и данные ─────────────────────────────
    def _clamp_position(self) -> None:
        st = self.settings
        ids = [t.id for t in self.library.translations]
        if ids and st.translation not in ids:
            st.translation = ids[0]
        if ids and st.parallel_translation not in ids:
            st.parallel_translation = next((x for x in ids if x != st.translation), st.translation)
        if ids and st.parallel_translation == st.translation:
            other = next((x for x in ids if x != st.translation), None)
            if other:
                st.parallel_translation = other
        books = canon.BOOKS
        if not (0 <= st.book < len(books)):
            st.book = 0
        if st.chapter < 1 or st.chapter > max(1, self.library.chapter_total(st.translation, st.book)):
            st.chapter = 1
        st.clamp()

    def _pane(self, pane_idx: int) -> ReaderPane:
        return self.reader_area.pane_main if pane_idx == 0 else self.reader_area.pane_second

    def _read_map(self, tid: str) -> dict[str, set[int]]:
        raw = self.settings.read_chapters.get(tid, {})
        if not isinstance(raw, dict):
            return {}
        return {
            str(bid): {int(c) for c in (lst or []) if isinstance(c, (int, float)) or str(c).isdigit()}
            for bid, lst in raw.items()
            if isinstance(lst, list)
        }

    def _mark_read(self, tid: str, book_id: str, chapter_no: int) -> None:
        fc = self.settings.read_chapters.setdefault(tid, {})
        if not isinstance(fc, dict):
            fc = {}
            self.settings.read_chapters[tid] = fc
        lst = fc.setdefault(book_id, [])
        if not isinstance(lst, list):
            lst = []
            fc[book_id] = lst
        if chapter_no not in lst:
            lst.append(chapter_no)
            lst.sort()

    def _bookmarks_for(self, tid: str, book_id: str, chapter_no: int) -> set[int]:
        out: set[int] = set()
        for bm in self.settings.bookmarks:
            try:
                if (
                    bm.get("translation") == tid
                    and bm.get("book") == book_id
                    and int(bm.get("chapter", 0)) == chapter_no
                    and bm.get("verse") is not None
                ):
                    out.add(int(bm["verse"]))
            except (TypeError, ValueError):
                continue
        return out

    def _find_bookmark(self, tid: str, book_id: str, chapter_no: int, verse: int) -> Optional[int]:
        for i, bm in enumerate(self.settings.bookmarks):
            try:
                if (
                    bm.get("translation") == tid
                    and bm.get("book") == book_id
                    and int(bm.get("chapter", 0)) == chapter_no
                    and bm.get("verse") is not None
                    and int(bm["verse"]) == verse
                ):
                    return i
            except (TypeError, ValueError):
                continue
        return None

    # ───────────────────────────── тема и локализация ─────────────────────────────
    def _apply_theme(self, initial: bool = False) -> None:
        app = QApplication.instance()
        self._palette = theme.apply_theme(app, self.settings.theme, self.settings.ui_scale)
        pal = self._palette
        refresh_icons(self, pal.text)
        self._tooltip.set_palette(pal)
        self.topbar.apply_palette(pal)
        self.sidebar.apply_palette(pal)
        self.reader_area.corners.set_palette(pal)
        self.find_panel.apply_palette(pal)
        self.settings_panel.apply_palette(pal)
        if self._bookmarks_dialog is not None:
            try:
                self._bookmarks_dialog.apply_palette(pal)
            except RuntimeError:
                self._bookmarks_dialog = None
        for pane in self.reader_area.panes():
            pane.set_environment(pal, self.settings.lang)
        if not initial:
            self._render_all(keep_scroll=True)

    def _apply_layout_direction(self) -> None:
        """Арабский интерфейс — справа налево: зеркалим раскладку Qt (включая диалоги)."""
        d = (
            Qt.LayoutDirection.RightToLeft
            if self.settings.lang == "ar"
            else Qt.LayoutDirection.LeftToRight
        )
        app = QApplication.instance()
        if app is not None and app.layoutDirection() != d:
            app.setLayoutDirection(d)
        if self.layoutDirection() != d:
            self.setLayoutDirection(d)

    def _retranslate_all(self, keep_scroll: bool = True) -> None:
        self._apply_layout_direction()
        s = i18n.s(self.settings.lang)
        self.topbar.retranslate(s)
        self.topbar.set_translations(self.library, self.settings.lang, self.settings.translation)
        self.topbar.set_parallel_checked(self.settings.parallel)
        self.sidebar.retranslate(self.settings.lang)
        self.find_panel.set_context(self.settings.translation, self.settings.lang)
        self.find_panel.set_language(self.settings.lang)
        self.settings_panel.retranslate()
        if self._bookmarks_dialog is not None:
            try:
                self._bookmarks_dialog.set_language(self.settings.lang)
            except RuntimeError:
                self._bookmarks_dialog = None
        for pane in self.reader_area.panes():
            pane.set_environment(self._palette, self.settings.lang)
        self._render_all(keep_scroll=keep_scroll)
        self._position_overlays()

    def _apply_icon(self) -> None:
        self.setWindowIcon(icons.app_icon(self.settings.icon))
        if self._bookmarks_dialog is not None:
            try:
                self._bookmarks_dialog.setWindowIcon(icons.app_icon(self.settings.icon))
            except RuntimeError:
                self._bookmarks_dialog = None

    def _sync_parallel_state(self) -> None:
        st = self.settings
        main_pane = self.reader_area.pane_main
        second = self.reader_area.pane_second
        self.topbar.set_parallel_checked(st.parallel)
        if st.parallel:
            # шапки у обеих колонок: выбор перевода слева в каждой,
            # заголовки глав на одной высоте
            main_pane.set_header_visible(True, st.translation)
            second.set_header_visible(True, st.parallel_translation)
            second.show()
            QTimer.singleShot(0, self._equalize_splitter)
        else:
            main_pane.set_header_visible(False)
            second.hide()
            second.set_header_visible(False)
        self.reader_area.configure_sync_scroll()
        QTimer.singleShot(0, self._refresh_centering)

    def _equalize_splitter(self) -> None:
        sp = self.reader_area.splitter
        w = max(200, sp.width() // 2)
        sp.setSizes([w, w])
        QTimer.singleShot(0, self._refresh_centering)

    def _on_splitter_moved(self, *_args) -> None:
        self._refresh_centering()

    # ───────────────────────────── отрисовка ─────────────────────────────
    def _render_all(self, keep_scroll: bool = False) -> None:
        st = self.settings
        book = canon.BOOKS[st.book]
        self._mark_read(st.translation, book.id, st.chapter)
        self._render_pane(0, keep_scroll=keep_scroll)
        if st.parallel:
            self._render_pane(1, keep_scroll=keep_scroll)
        self._sync_sidebar()
        self._update_chrome()
        if st.parallel or self.reader_area.sync_scroll_active():
            self.reader_area.configure_sync_scroll()
        self.schedule_save()
        QTimer.singleShot(0, self._refresh_centering)

    def _render_pane(self, pane_idx: int, keep_scroll: bool = False) -> None:
        st = self.settings
        pane = self._pane(pane_idx)
        tid = st.translation if pane_idx == 0 else st.parallel_translation
        book_id = canon.BOOKS[st.book].id
        bookmarks = self._bookmarks_for(tid, book_id, st.chapter)
        hl_terms = (
            search.terms(self._highlight_query, self.library.language(tid))
            if self._highlight_query
            else []
        )
        selected = set(self._sel_verses) if self._sel_pane == pane_idx else set()
        pane.show_chapter(
            st.book,
            st.chapter,
            translation_id=tid,
            focus_verse=self._focus_verse,
            selected_verses=selected,
            highlight_terms=hl_terms,
            bookmarks=bookmarks,
            keep_scroll=keep_scroll,
        )

    def _sync_sidebar(self) -> None:
        st = self.settings
        absent = {b.id for b in canon.BOOKS if not self.library.has_book(st.translation, b.id)}
        self.sidebar.set_state(
            st.book,
            st.chapter,
            st.translation,
            self._read_map(st.translation),
            absent,
        )

    def _update_chrome(self) -> None:
        st = self.settings
        s = i18n.s(st.lang)
        book = canon.BOOKS[st.book]
        tlang = self.library.tlang(st.translation)
        title = book.name(tlang)
        self.topbar.set_address(f"{title} {st.chapter}  ▾")
        self.topbar.set_translation(st.translation)
        self.topbar.set_parallel_checked(st.parallel)
        self.topbar.btn_bookmarks.setToolTip(s.bookmarks_tooltip)

        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        back, forward = ("→", "←") if rtl else ("←", "→")
        prev_ref = self.library.prev_chapter(st.translation, st.book, st.chapter)
        next_ref = self.library.next_chapter(st.translation, st.book, st.chapter)
        self.topbar.set_nav_enabled(prev_ref is not None, next_ref is not None)
        prev_label = None
        next_label = None
        if prev_ref is not None:
            prev_label = f"{back}  {canon.BOOKS[prev_ref[0]].name(tlang)} {prev_ref[1]}"
        if next_ref is not None:
            next_label = f"{canon.BOOKS[next_ref[0]].name(tlang)} {next_ref[1]}  {forward}"
        counter = i18n.fill(
            s.chapter_counter, n=st.chapter, m=self.library.chapter_total(st.translation, st.book)
        )
        if self._sel_pane is not None and self._sel_verses:
            hints = i18n.fill(s.selection_hints, n=len(self._sel_verses))
        else:
            # Постоянную строку подсказок по горячим клавишам не показываем:
            # она нужна только когда есть выделение (контекстные действия).
            hints = ""
        self.reader_area.footer.set_state(prev_label, next_label, counter, hints)
        self.setWindowTitle(f"{s.app_title} — {book.name(st.lang)} {st.chapter}")

    # ───────────────────────────── навигация ─────────────────────────────
    def go_to(
        self,
        book_idx: int,
        chapter_no: int,
        *,
        focus_verse: Optional[int] = None,
        highlight_query: str = "",
        reveal: bool = False,
        keep_scroll: bool = False,
    ) -> None:
        if not (0 <= book_idx < len(canon.BOOKS)):
            return
        chapter_no = max(
            1, min(int(chapter_no), max(1, self.library.chapter_total(self.settings.translation, book_idx)))
        )
        self.settings.book = book_idx
        self.settings.chapter = chapter_no
        self._clear_selection()
        self._focus_verse = focus_verse
        self._highlight_query = highlight_query or ""
        self._render_all(keep_scroll=keep_scroll)
        if reveal:
            self.sidebar.reveal_current()

    def prev_chapter(self) -> None:
        ref = self.library.prev_chapter(
            self.settings.translation, self.settings.book, self.settings.chapter
        )
        if ref is not None:
            self.go_to(ref[0], ref[1])

    def next_chapter(self) -> None:
        ref = self.library.next_chapter(
            self.settings.translation, self.settings.book, self.settings.chapter
        )
        if ref is not None:
            self.go_to(ref[0], ref[1])

    def _on_book_search_changed(self, text: str) -> None:
        self.sidebar.set_search_query(text)

    def _on_sidebar_book(self, book_idx: int) -> None:
        self.go_to(book_idx, 1)

    def _on_sidebar_chapter(self, book_idx: int, chapter_no: int) -> None:
        self.go_to(book_idx, chapter_no)

    def set_translation(self, tid: str) -> None:
        st = self.settings
        if tid == st.translation or self.library.translation(tid) is None:
            self.topbar.set_translation(st.translation)
            return
        st.translation = tid
        self._clear_selection()
        self._focus_verse = None
        self._highlight_query = ""
        self.topbar.set_translation(tid)
        self.find_panel.set_context(tid, st.lang)
        self._render_all(keep_scroll=False)

    def _on_second_translation(self, pane_idx: int, tid: str) -> None:
        if pane_idx == 0:
            self.set_translation(tid)
            return
        if tid == self.settings.parallel_translation:
            return
        if self.library.translation(tid) is None:
            return
        self.settings.parallel_translation = tid
        if self._sel_pane == 1:
            self._clear_selection()
        self._render_pane(1, keep_scroll=False)
        if self.reader_area.sync_scroll_active():
            self.reader_area.configure_sync_scroll()
        self.schedule_save()

    def set_parallel(self, flag: bool) -> None:
        st = self.settings
        if flag == st.parallel:
            self.topbar.set_parallel_checked(flag)
            return
        st.parallel = flag
        if flag and st.parallel_translation == st.translation:
            other = next(
                (t.id for t in self.library.translations if t.id != st.translation), None
            )
            if other:
                st.parallel_translation = other
        self._clear_selection()
        self._sync_parallel_state()
        self._render_all(keep_scroll=True)
        self.schedule_save()

    def toggle_sidebar(self) -> None:
        st = self.settings
        st.sidebar_open = not st.sidebar_open
        self.sidebar.setVisible(st.sidebar_open)
        self.topbar.set_sidebar_open(st.sidebar_open)
        self.reader_area.corners.setVisible(st.sidebar_open)
        self._sync_topbar_toggles()
        QTimer.singleShot(0, self._refresh_centering)
        self.schedule_save()

    def _sync_topbar_toggles(self) -> None:
        """Единое состояние всех кнопок-переключателей шапки."""
        dlg = self._bookmarks_dialog
        bookmarks_open = False
        if dlg is not None:
            try:
                bookmarks_open = bool(dlg.isVisible())
            except RuntimeError:
                self._bookmarks_dialog = None
        self.topbar.sync_panel_toggles(
            sidebar=bool(self.settings.sidebar_open),
            bookmarks=bookmarks_open,
            search=self.find_panel.isVisible(),
            settings=self.settings_panel.isVisible(),
        )

    # ───────────────────────────── настройки ─────────────────────────────
    def toggle_settings(self) -> None:
        if self.settings_panel.isVisible():
            self.close_settings()
        else:
            self.open_settings()

    def open_settings(self) -> None:
        self.close_find()
        self.settings_panel.ensure_built()
        self.settings_panel.load_from_settings()
        self.settings_panel.place(self.topbar.height())
        self.settings_panel.show()
        self.settings_panel.raise_()
        self._sync_topbar_toggles()

    def close_settings(self) -> None:
        if self.settings_panel.isVisible():
            self.settings_panel.hide()
        self._sync_topbar_toggles()

    def _on_setting_changed(self, key: str, value) -> None:
        st = self.settings
        if not hasattr(st, key):
            return
        current = getattr(st, key)
        if current == value:
            return
        setattr(st, key, value)
        st.clamp()
        if key == "theme":
            self.settings_panel.set_theme_checked(st.theme)
            self._apply_theme()
        elif key == "lang":
            self._retranslate_all(keep_scroll=True)
            self.schedule_save()
            return
        elif key == "icon":
            self._apply_icon()
            self.settings_panel.set_icon_checked(st.icon)
        elif key == "ui_scale":
            self._apply_theme()
            self.settings_panel.load_from_settings()
        elif key == "sync_scroll":
            self.reader_area.configure_sync_scroll()
            QTimer.singleShot(0, self._refresh_centering)
        else:
            self._render_all(keep_scroll=True)
        self.schedule_save()

    def quick_theme(self) -> None:
        order = theme.THEME_ORDER
        cur = self.settings.theme
        idx = order.index(cur) if cur in order else 0
        nxt = order[(idx + 1) % len(order)]
        self.settings.theme = nxt
        self.settings_panel.set_theme_checked(nxt)
        self._apply_theme()
        s = i18n.s(self.settings.lang)
        name = getattr(s, f"theme_{nxt}", nxt)
        self.reader_area.show_toast(name)
        self.schedule_save()

    def reload_library(self) -> None:
        s = i18n.s(self.settings.lang)
        self.library.reload()
        self._indexes.clear()
        self._building.clear()
        self._clamp_position()
        self.find_panel.set_context(self.settings.translation, self.settings.lang)
        self.settings_panel.retranslate()
        self.sidebar.rebuild()
        self._render_all(keep_scroll=True)
        self.reader_area.show_toast(s.library_updated)

    def reset_settings(self) -> None:
        """Сброс всех настроек к значениям по умолчанию.

        Закладки и статистика прочитанных глав — пользовательские данные,
        они сохраняются (для статистики есть отдельная кнопка «Сбросить статистику»).
        """
        defaults = Settings()
        keep = {"bookmarks", "read_chapters"}
        for f in dataclass_fields(Settings):
            if f.name not in keep:
                setattr(self.settings, f.name, getattr(defaults, f.name))
        self.settings.clamp()
        self._clear_selection()
        self._focus_verse = None
        self._highlight_query = ""
        self._apply_icon()
        self.sidebar.setVisible(self.settings.sidebar_open)
        self.topbar.set_sidebar_open(self.settings.sidebar_open)
        self.reader_area.corners.setVisible(self.settings.sidebar_open)
        self._sync_topbar_toggles()
        self._apply_theme(initial=True)
        self._sync_parallel_state()
        self._retranslate_all(keep_scroll=False)
        self.reader_area.show_toast(i18n.s(self.settings.lang).settings_reset_done)
        self.schedule_save()

    def reset_stats(self) -> None:
        """Сброс статистики прочитанных глав (книги/главы в сайдбаре)."""
        self.settings.read_chapters = {}
        self._sync_sidebar()
        self.reader_area.show_toast(i18n.s(self.settings.lang).stats_reset_done)
        self.schedule_save()

    def _zoom_text(self, delta: int) -> None:
        st = self.settings
        if delta == 0:
            st.font_size = 21.0
        else:
            st.font_size = max(14.0, min(40.0, st.font_size + delta))
        self.settings_panel.load_from_settings()
        self._render_all(keep_scroll=True)
        self.schedule_save()

    # ───────────────────────────── поиск ─────────────────────────────
    def open_find(self) -> None:
        if self.find_panel.isVisible():
            self.find_panel.focus_input()
            self._sync_topbar_toggles()
            return
        self.close_settings()
        self.find_panel.set_context(self.settings.translation, self.settings.lang)
        self.find_panel.open()
        self.find_panel.place()
        self._sync_topbar_toggles()

    def toggle_find(self) -> None:
        if self.find_panel.isVisible():
            self.close_find()
        else:
            self.open_find()

    def close_find(self) -> None:
        if self.find_panel.isVisible():
            self.find_panel.hide()
        self._sync_topbar_toggles()

    def _on_find_jump(self, book_idx: int, chapter_no: int, verse, tid: str, query: str) -> None:
        self.close_find()
        if tid != self.settings.translation and self.library.translation(tid) is not None:
            self.settings.translation = tid
            self.topbar.set_translation(tid)
            self.find_panel.set_context(tid, self.settings.lang)
        self.go_to(
            int(book_idx),
            int(chapter_no),
            focus_verse=int(verse) if verse is not None else None,
            highlight_query=query,
            reveal=True,
        )

    # ───────────────────────────── навигатор ─────────────────────────────
    def open_navigator(self) -> None:
        dlg = NavigatorDialog(self.library, self.settings, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_ref is not None:
            book_idx, chapter_no, verse = dlg.result_ref
            self.go_to(
                book_idx,
                chapter_no,
                focus_verse=verse,
                highlight_query="",
                reveal=True,
            )

    # ───────────────────────────── закладки ─────────────────────────────
    def open_bookmarks(self) -> None:
        if self._bookmarks_dialog is not None:
            try:
                if self._bookmarks_dialog.isVisible():
                    # повторное нажатие на кнопку закрывает окно закладок
                    self._bookmarks_dialog.close()
                    self._sync_topbar_toggles()
                    return
            except RuntimeError:
                self._bookmarks_dialog = None
        dlg = BookmarksDialog(self.library, self.settings, self)
        dlg.set_bookmarks(self.settings.bookmarks, self.settings.lang)
        dlg.jumpRequested.connect(self._on_bookmark_jump)
        dlg.deleteRequested.connect(self._on_bookmark_delete)
        dlg.clearRequested.connect(self._on_bookmarks_clear)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dlg.finished.connect(self._on_bookmarks_closed)
        dlg.destroyed.connect(lambda *_, d=dlg: self._on_bookmarks_destroyed(d))
        self._bookmarks_dialog = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        self._sync_topbar_toggles()

    def _on_bookmarks_closed(self, *_args) -> None:
        self._sync_topbar_toggles()

    def _on_bookmarks_destroyed(self, dlg=None) -> None:
        if dlg is None or self._bookmarks_dialog is dlg:
            self._bookmarks_dialog = None
        self._sync_topbar_toggles()

    def _reload_bookmarks_dialog(self) -> None:
        if self._bookmarks_dialog is not None:
            try:
                self._bookmarks_dialog.set_bookmarks(self.settings.bookmarks, self.settings.lang)
            except RuntimeError:
                self._bookmarks_dialog = None

    def _on_bookmark_jump(self, bm: dict) -> None:
        book_idx = canon.BOOK_INDEX.get(str(bm.get("book", "")))
        if book_idx is None:
            return
        tid = str(bm.get("translation") or self.settings.translation)
        if self.library.translation(tid) is None:
            tid = self.settings.translation
        if tid != self.settings.translation:
            self.settings.translation = tid
            self.topbar.set_translation(tid)
            self.find_panel.set_context(tid, self.settings.lang)
        try:
            verse = int(bm["verse"]) if bm.get("verse") is not None else None
            chapter_no = int(bm.get("chapter", 1))
        except (TypeError, ValueError):
            return
        self.go_to(book_idx, chapter_no, focus_verse=verse, reveal=True)

    def _same_bookmark(self, a: dict, b: dict) -> bool:
        keys = ("translation", "book", "chapter", "verse", "created")
        return all(a.get(k) == b.get(k) for k in keys)

    def _on_bookmark_delete(self, bm: dict) -> None:
        before = len(self.settings.bookmarks)
        self.settings.bookmarks = [
            b for b in self.settings.bookmarks if not self._same_bookmark(b, bm)
        ]
        if len(self.settings.bookmarks) != before:
            s = i18n.s(self.settings.lang)
            self._render_all(keep_scroll=True)
            self._reload_bookmarks_dialog()
            self.reader_area.show_toast(s.bookmark_removed)
            self.save_now()

    def _on_bookmarks_clear(self) -> None:
        if not self.settings.bookmarks:
            return
        self.settings.bookmarks = []
        s = i18n.s(self.settings.lang)
        self._render_all(keep_scroll=True)
        self._reload_bookmarks_dialog()
        self.reader_area.show_toast(s.bookmarks_cleared)
        self.save_now()

    def _toggle_bookmark(self, tid: str, book_id: str, chapter_no: int, verse_no: int, text: str) -> None:
        s = i18n.s(self.settings.lang)
        idx = self._find_bookmark(tid, book_id, chapter_no, verse_no)
        if idx is not None:
            self.settings.bookmarks.pop(idx)
            msg = s.bookmark_removed
        else:
            self.settings.bookmarks.append(
                {
                    "translation": tid,
                    "book": book_id,
                    "chapter": chapter_no,
                    "verse": verse_no,
                    "text": text,
                    "created": time.time(),
                }
            )
            msg = s.bookmark_added
        self._render_all(keep_scroll=True)
        self._reload_bookmarks_dialog()
        self.reader_area.show_toast(msg)
        self.save_now()

    def _bookmark_matches(self, bm: dict, tid: str, book_id: str, chapter_no: int, verse_set: set[int]) -> bool:
        try:
            return (
                bm.get("translation") == tid
                and bm.get("book") == book_id
                and int(bm.get("chapter", 0)) == chapter_no
                and bm.get("verse") is not None
                and int(bm["verse"]) in verse_set
            )
        except (TypeError, ValueError):
            return False

    def _on_bookmark_requested(self, pane_idx: int, verses: list[int]) -> None:
        pane = self._pane(pane_idx)
        if pane.chapter_data is None or not verses:
            return
        book_id = canon.BOOKS[pane.book_idx].id
        tid = pane.translation_id
        ch = pane.chapter_no
        s = i18n.s(self.settings.lang)
        by_num = {v.n: v for v in pane.chapter_data.verses}
        targets = [n for n in sorted(set(int(x) for x in verses)) if n in by_num]
        if not targets:
            return
        marked = [n for n in targets if self._find_bookmark(tid, book_id, ch, n) is not None]
        if len(marked) == len(targets):
            # все уже в закладках — убираем
            target_set = set(targets)
            self.settings.bookmarks = [
                b for b in self.settings.bookmarks
                if not self._bookmark_matches(b, tid, book_id, ch, target_set)
            ]
            msg = s.bookmark_removed
        else:
            for n in targets:
                if self._find_bookmark(tid, book_id, ch, n) is None:
                    self.settings.bookmarks.append(
                        {
                            "translation": tid,
                            "book": book_id,
                            "chapter": ch,
                            "verse": n,
                            "text": by_num[n].t,
                            "created": time.time(),
                        }
                    )
            msg = s.bookmark_added
        self._render_all(keep_scroll=True)
        self._reload_bookmarks_dialog()
        self.reader_area.show_toast(msg)
        self.save_now()

    def bookmark_selected_verse(self) -> None:
        if self._sel_pane is not None and self._sel_verses:
            self._on_bookmark_requested(self._sel_pane, sorted(self._sel_verses))

    bookmark_selected_verses = bookmark_selected_verse

    # ───────────────────────────── стихи: выбор и копирование ─────────────────────────────
    def _clear_selection(self) -> None:
        self._sel_pane = None
        self._sel_verses = set()
        self._sel_anchor = None

    def _on_verse_activated(self, pane_idx: int, verse_no: int, ctrl: bool = False, shift: bool = False) -> None:
        if self._sel_pane != pane_idx:
            self._sel_pane = pane_idx
            self._sel_verses = set()
            self._sel_anchor = None
        if shift and self._sel_anchor is not None:
            lo, hi = sorted((self._sel_anchor, verse_no))
            rng = set(range(lo, hi + 1))
            if ctrl:
                self._sel_verses |= rng
            else:
                self._sel_verses = rng
        elif ctrl:
            if verse_no in self._sel_verses:
                self._sel_verses.discard(verse_no)
            else:
                self._sel_verses.add(verse_no)
            self._sel_anchor = verse_no
        else:
            if self._sel_verses == {verse_no}:
                self._clear_selection()
            else:
                self._sel_verses = {verse_no}
                self._sel_anchor = verse_no
        if not self._sel_verses:
            self._clear_selection()
        self._render_all(keep_scroll=True)

    def _verse_text(self, pane_idx: int, verse_no: int):
        pane = self._pane(pane_idx)
        if pane.chapter_data is None:
            return None, None
        v = next((x for x in pane.chapter_data.verses if x.n == verse_no), None)
        return pane, v

    def copy_verse(self, pane_idx: int, verse_no: int, with_ref: bool) -> None:
        self.copy_verses(pane_idx, [verse_no], with_ref)

    def copy_verses(self, pane_idx: int, verses: list[int], with_ref: bool) -> None:
        pane = self._pane(pane_idx)
        if pane.chapter_data is None or not verses:
            return
        s = i18n.s(self.settings.lang)
        by_num = {v.n: v for v in pane.chapter_data.verses}
        nums = [n for n in sorted(set(int(x) for x in verses)) if n in by_num and by_num[n].t]
        if not nums:
            return
        texts = [by_num[n].t for n in nums]
        if with_ref:
            ref = search.format_verse_refs(
                pane.book_idx, pane.chapter_no, nums, self.library.tlang(pane.translation_id)
            )
            # В ссылке — только книга, глава и стихи, без названия перевода
            text = f"{' '.join(texts)}\n— {ref}"
            msg = s.verse_ref_copied if len(nums) == 1 else s.verses_ref_copied
        else:
            text = " ".join(texts)
            msg = s.verse_copied if len(nums) == 1 else s.verses_copied
        QApplication.clipboard().setText(text)
        self.reader_area.show_toast(msg)

    def _on_copy_verses(self, pane_idx: int, verses: list[int], with_ref: bool) -> None:
        self.copy_verses(pane_idx, verses, with_ref)

    def _on_copy_chapter(self, pane_idx: int) -> None:
        self.copy_chapter(pane_idx)

    def copy_chapter(self, pane_idx: int) -> None:
        pane = self._pane(pane_idx)
        if pane.chapter_data is None:
            return
        s = i18n.s(self.settings.lang)
        book = canon.BOOKS[pane.book_idx]
        title = book.name(self.library.tlang(pane.translation_id))
        lines = [f"{title} {pane.chapter_no}", ""]
        for v in pane.chapter_data.verses:
            if v.t:
                lines.append(f"{v.n}. {v.t}")
        QApplication.clipboard().setText("\n".join(lines))
        self.reader_area.show_toast(s.chapter_copied)

    def _copy_selected(self, with_ref: bool) -> None:
        if self._sel_pane is not None and self._sel_verses:
            self.copy_verses(self._sel_pane, sorted(self._sel_verses), with_ref)

    # ───────────────────────────── открытка ─────────────────────────────
    def _on_postcard_requested(self, pane_idx: int, verses: list[int]) -> None:
        pane = self._pane(pane_idx)
        if pane.chapter_data is None or not verses:
            return
        by_num = {v.n: v for v in pane.chapter_data.verses}
        nums = [n for n in sorted(set(int(x) for x in verses)) if n in by_num and by_num[n].t]
        if not nums:
            return
        text = " ".join(by_num[n].t for n in nums)
        tlang = self.library.tlang(pane.translation_id)
        # на открытке — только книга и стихи, без названия перевода
        reference = search.format_verse_refs(pane.book_idx, pane.chapter_no, nums, tlang)
        book_id = canon.BOOKS[pane.book_idx].id
        slug = f"{book_id.lower()}-{pane.chapter_no}-{nums[0]}" + (
            f"-{nums[-1]}" if len(nums) > 1 else ""
        )
        dlg = PostcardDialog(
            text=text,
            reference=reference,
            lang=self.settings.lang,
            palette=self._palette,
            icon_id=self.settings.icon,
            file_slug=slug,
            parent=self,
        )
        dlg.exec()

    # ───────────────────────────── сохранение ─────────────────────────────
    def schedule_save(self) -> None:
        self._save_timer.start()

    def save_now(self) -> None:
        self._save_timer.stop()
        settings_mod.save_settings(self.settings)

    # ───────────────────────────── события окна и клавиатуры ─────────────────────────────
    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._position_overlays()
        self._layout_resize_handles()
        QTimer.singleShot(0, self._refresh_centering)

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        if not self._window_state_restored:
            self._window_state_restored = True
            if self.settings.window_fullscreen:
                self._fullscreen = True
                self.showFullScreen()
            elif self.settings.window_maximized:
                self.showMaximized()
        self._position_overlays()
        self._layout_resize_handles()
        QTimer.singleShot(0, self._refresh_centering)

    def _content_center_global_x(self) -> int:
        """X-центр текста в одном режиме или линия разделителя в параллельном."""
        if self.settings.parallel and not self.reader_area.pane_second.isHidden():
            handle = self.reader_area.splitter.handle(1)
            if handle is not None and handle.width() > 0:
                return handle.mapToGlobal(QPoint(handle.width() // 2, 0)).x()
            return self.reader_area.pane_second.mapToGlobal(QPoint(0, 0)).x()
        vp = self.reader_area.pane_main.view.viewport()
        return vp.mapToGlobal(QPoint(vp.width() // 2, 0)).x()

    def _topbar_anchor_x(self) -> float:
        gx = self._content_center_global_x()
        return float(self.topbar.mapFromGlobal(QPoint(gx, 0)).x())

    def _footer_anchor_x(self) -> float:
        gx = self._content_center_global_x()
        return float(self.reader_area.footer.mapFromGlobal(QPoint(gx, 0)).x())

    def _align_sidebar_search(self) -> None:
        """Правый край поля «Найти книгу» — по левому краю скроллбара сайдбара."""
        if not self.settings.sidebar_open or not self.isVisible():
            return
        bar = self.sidebar.scroll.verticalScrollBar()
        if not bar.isVisible():
            return
        gx = bar.mapToGlobal(QPoint(0, 0)).x()
        edge = self.topbar.mapFromGlobal(QPoint(gx, 0)).x()
        if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            # панель справа: ширину считаем от правого края шапки
            edge = self.topbar.width() - edge - bar.width()
        if edge > 150:
            self.topbar.set_sidebar_search_width(edge)

    def _refresh_centering(self) -> None:
        self._align_sidebar_search()
        if hasattr(self, "topbar"):
            self.topbar.refresh_center()
        if hasattr(self, "reader_area"):
            self.reader_area.footer.refresh_center()

    def _position_overlays(self) -> None:
        self.settings_panel.place(self.topbar.height())
        if self.find_panel.isVisible():
            self.find_panel.place()
        self._refresh_centering()

    def closeEvent(self, event):  # noqa: N802
        self._tooltip.hide_tip()
        self.settings.window_maximized = bool(self.isMaximized())
        self.settings.window_fullscreen = bool(self._fullscreen or self.isFullScreen())
        self.save_now()
        for w in list(self._workers):
            try:
                w.requestInterruption()
                w.wait(1500)
            except Exception:
                pass
        try:
            QApplication.instance().removeEventFilter(self)
        except Exception:
            pass
        super().closeEvent(event)

    def _toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self.showFullScreen()
        else:
            self.showNormal()

    def _tooltip_text_for(self, obj: QWidget) -> str:
        w: Optional[QWidget] = obj
        while w is not None:
            tip = w.toolTip()
            if tip:
                return tip
            w = w.parentWidget()
        return ""

    def eventFilter(self, obj, event):  # noqa: N802
        et = event.type()
        # все меню, включая стандартные у полей ввода, — без квадратной рамки
        if et == QEvent.Type.Polish and isinstance(obj, QMenu):
            round_menu(obj)
        if et == QEvent.Type.ToolTip:
            # Пока открыт выпадающий список или меню, подсказки не показываем:
            # иначе они бегают за мышкой поверх пунктов списка.
            # Событие съедаем (return True), чтобы не всплыла и системная подсказка.
            if QApplication.activePopupWidget() is not None:
                self._tooltip.hide_tip()
                return True
            # свои «стеклянные» подсказки вместо системных прямоугольных
            if isinstance(obj, QWidget):
                text = self._tooltip_text_for(obj)
                if text:
                    self._tooltip_owner = obj
                    self._tooltip.show_text(text, event.globalPos())
                    return True
                self._tooltip.hide_tip()
            return False
        if self._tooltip.isVisible() and obj is not self._tooltip:
            if et in (
                QEvent.Type.MouseButtonPress,
                QEvent.Type.Wheel,
                QEvent.Type.KeyPress,
                QEvent.Type.Leave,
            ):
                self._tooltip.hide_tip()
            elif et == QEvent.Type.MouseMove:
                owner = self._tooltip_owner
                try:
                    under = QApplication.widgetAt(event.globalPosition().toPoint())
                    keep = (
                        owner is not None
                        and under is not None
                        and (under is owner or owner.isAncestorOf(under))
                    )
                except RuntimeError:
                    keep = False
                if not keep:
                    self._tooltip.hide_tip()
        if et == QEvent.Type.KeyPress:
            if isinstance(obj, QWidget) and obj.window() is self:
                if self._handle_key(obj, event):
                    return True
        elif et == QEvent.Type.Resize and obj is self.centralWidget():
            self._position_overlays()
        return super().eventFilter(obj, event)

    def _handle_key(self, obj, event) -> bool:
        key = event.key()
        mods = event.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        alt = bool(mods & Qt.KeyboardModifier.AltModifier)
        if alt:
            return False
        if ctrl:
            if key == Qt.Key.Key_F:
                self.open_find()
                return True
            if key == Qt.Key.Key_O:
                self.open_navigator()
                return True
            if key == Qt.Key.Key_B:
                self.toggle_sidebar()
                return True
            if key == Qt.Key.Key_Comma:
                self.toggle_settings()
                return True
            if key == Qt.Key.Key_D:
                self.bookmark_selected_verses()
                return True
            if key in (Qt.Key.Key_Equal, Qt.Key.Key_Plus):
                self._zoom_text(+1)
                return True
            if key == Qt.Key.Key_Minus:
                self._zoom_text(-1)
                return True
            if key == Qt.Key.Key_0:
                self._zoom_text(0)
                return True
            if key == Qt.Key.Key_C and shift:
                self._copy_selected(True)
                return True
            if key == Qt.Key.Key_C and not shift:
                fw = QApplication.focusWidget()
                if isinstance(fw, ChapterView):
                    if not fw.textCursor().hasSelection() and self._sel_verses:
                        self._copy_selected(False)
                        return True
            return False

        if key == Qt.Key.Key_Escape:
            if self.find_panel.isVisible():
                self.close_find()
                return True
            if self.settings_panel.isVisible():
                self.close_settings()
                return True
            if self._fullscreen:
                self._toggle_fullscreen()
                return True
            return False

        if key == Qt.Key.Key_F11:
            self._toggle_fullscreen()
            return True

        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right) and not (
            mods & ~Qt.KeyboardModifier.ShiftModifier
        ):
            fw = QApplication.focusWidget()
            if fw is not None:
                if isinstance(fw, (QLineEdit, QAbstractSpinBox, QSlider, QListWidget, QComboBox)):
                    return False
                if self.settings_panel.isAncestorOf(fw) or self.find_panel.isAncestorOf(fw):
                    return False
                if fw.window() is not self:
                    return False
            if key == Qt.Key.Key_Left:
                self.prev_chapter()
            else:
                self.next_chapter()
            return True
        return False
