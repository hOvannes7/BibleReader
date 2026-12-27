"""Виджеты-помощники: кнопки с иконками, сегментированный переключатель,
строка-«пилюля» поиска, разделители."""
from __future__ import annotations

from typing import Callable, Iterable, Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizeGrip,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..theme import Palette


def set_button_icon(btn: QPushButton, name: str, color: str, size: int = 18) -> None:
    """Ставит кнопке векторную иконку и запоминает её для перекраски при смене темы."""
    btn.setProperty("icon_name", name)
    btn.setProperty("icon_size", size)
    btn.setIcon(icons.icon(name, color, size))
    btn.setIconSize(QSize(size, size))


def refresh_icons(root: QWidget, color: str) -> None:
    """Перекрашивает все кнопки с запомненной иконкой под текущую тему."""
    for btn in root.findChildren(QPushButton):
        name = btn.property("icon_name")
        if name:
            size = int(btn.property("icon_size") or 18)
            btn.setIcon(icons.icon(str(name), color, size))
            btn.setIconSize(QSize(size, size))


def icon_button(icon_name: str, tooltip: str, color: str, size: int = 18, parent: Optional[QWidget] = None) -> QPushButton:
    btn = QPushButton(parent)
    btn.setObjectName("IconBtn")
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setToolTip(tooltip)
    set_button_icon(btn, icon_name, color, size)
    return btn


def hline() -> QFrame:
    line = QFrame()
    line.setObjectName("HLine")
    line.setFixedHeight(1)
    line.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    return line


def vline() -> QFrame:
    line = QFrame()
    line.setObjectName("VLine")
    line.setFixedWidth(1)
    line.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
    return line


class SegmentedControl(QWidget):
    """Группа взаимоисключающих кнопок-«сегментов»."""

    changed = Signal(int)

    def __init__(self, items: Iterable[str], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: list[QPushButton] = []
        self._items: list[str] = []
        self._index = 0
        self.set_items(list(items))

    def set_items(self, items: list[str]) -> None:
        for b in self._buttons:
            self._group.removeButton(b)
            b.deleteLater()
        self._buttons.clear()
        self._items = list(items)
        for i, text in enumerate(self._items):
            btn = QPushButton(text)
            btn.setObjectName("SegBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._group.addButton(btn, i)
            self._layout.addWidget(btn)
            self._buttons.append(btn)
        self._group.idClicked.connect(self._on_clicked)
        self.set_index(self._index, emit=False)

    def _on_clicked(self, idx: int) -> None:
        self._index = idx
        self.changed.emit(idx)

    def set_index(self, idx: int, emit: bool = False) -> None:
        if not self._buttons:
            return
        idx = max(0, min(len(self._buttons) - 1, idx))
        self._index = idx
        b = self._buttons[idx]
        if not b.isChecked():
            b.setChecked(True)
        if emit:
            self.changed.emit(idx)

    def index(self) -> int:
        return self._index


class RoundedComboBox(QComboBox):
    """QComboBox с по-настоящему скруглённым всплывающим списком.

    Системное окно popup'а по умолчанию непрозрачное и прямоугольное,
    поэтому скругление из QSS (`QComboBox QAbstractItemView`) срезается
    углами окна. Делаем окно списка прозрачным и без рамки.
    """

    def showPopup(self):  # noqa: N802
        view = self.view()
        if view is not None:
            win = view.window()
            if win is not None and win is not self:
                win.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                win.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        super().showPopup()


class SearchPill(QPushButton):
    """Кнопка, выглядящая как поле поиска: иконка + текст."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("SearchPill")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 10, 0)
        lay.setSpacing(7)
        self._icon_label = QLabel(self)
        self._icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._text = QLabel(self)
        self._text.setObjectName("SearchPillText")
        self._text.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self._icon_label)
        lay.addWidget(self._text)

    def set_icon_only(self) -> None:
        """Сворачивает «пилюлю» до квадратной кнопки-лупы."""
        self._text.hide()
        lay = self.layout()
        if lay is not None:
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(0)
            lay.setAlignment(self._icon_label, Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(38, 36)

    def set_palette_colors(self, text_dim: str, text: str) -> None:
        self._icon_label.setPixmap(icons.render_pixmap("search", text_dim, 16, 2.0))

    def set_text(self, text: str) -> None:
        self._text.setText(text)


class ThemedDialog(QDialog):
    """Диалог без системной рамки: скруглённая карточка с тенью, своя шапка
    с кнопкой закрытия, перетаскивание за шапку и размерная ручка в углу."""

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None, *, resizable: bool = True):
        super().__init__(parent)
        self._palette = palette
        self._drag_area: Optional[QWidget] = None
        self._drag_offset: Optional[QPoint] = None
        self._header_close_btn: Optional[QPushButton] = None
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)
        outer.setSpacing(0)

        self.surface = QFrame(self)
        self.surface.setObjectName("DialogSurface")
        outer.addWidget(self.surface)

        shadow = QGraphicsDropShadowEffect(self.surface)
        shadow.setBlurRadius(42)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.surface.setGraphicsEffect(shadow)

        self.root_layout = QVBoxLayout(self.surface)
        self.root_layout.setContentsMargins(0, 0, 0, 0)
        self.root_layout.setSpacing(0)

        self._grip: Optional[QSizeGrip] = None
        if resizable:
            self._grip = QSizeGrip(self.surface)
            self._grip.setFixedSize(16, 16)
            self._grip.setObjectName("DialogGrip")

    def make_header(
        self,
        title: str,
        extra: Optional[list[QWidget]] = None,
        close_slot: Optional[Callable[[], None]] = None,
    ) -> QWidget:
        """Шапка диалога: заголовок, доп. кнопки и крестик; за неё можно таскать окно."""
        header = QWidget(self.surface)
        header.setObjectName("DialogHeader")
        lay = QHBoxLayout(header)
        lay.setContentsMargins(18, 14, 12, 10)
        lay.setSpacing(8)
        lbl = QLabel(title, header)
        lbl.setObjectName("CardTitle")
        lay.addWidget(lbl)
        lay.addStretch(1)
        if extra:
            for w in extra:
                lay.addWidget(w)
        btn = QPushButton(header)
        btn.setObjectName("IconBtn")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip("Esc")
        set_button_icon(btn, "close", self._palette.text, 16)
        btn.clicked.connect(close_slot if close_slot is not None else self.reject)
        lay.addWidget(btn)
        self.make_draggable(header)
        self._header_close_btn = btn
        return header

    def make_draggable(self, widget: QWidget) -> None:
        self._drag_area = widget
        widget.installEventFilter(self)
        for lbl in widget.findChildren(QLabel):
            lbl.installEventFilter(self)

    def eventFilter(self, obj, event):  # noqa: N802
        if self._drag_area is not None and (
            obj is self._drag_area
            or (isinstance(obj, QLabel) and self._drag_area.isAncestorOf(obj))
        ):
            et = event.type()
            if et == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if (
                et == QEvent.Type.MouseMove
                and self._drag_offset is not None
                and (event.buttons() & Qt.MouseButton.LeftButton)
            ):
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True
            if et == QEvent.Type.MouseButtonRelease:
                self._drag_offset = None
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if self._grip is not None and self.surface is not None:
            self._grip.move(
                self.surface.width() - self._grip.width() - 3,
                self.surface.height() - self._grip.height() - 3,
            )
            self._grip.raise_()


class WheelStepFilter(QObject):
    """Более быстрая прокрутка колёсиком для списков (книги, главы, навигатор).

    У читалки текста свой обычный темп — туда фильтр не ставится."""

    def __init__(self, area, step: int = 110):
        super().__init__(area)
        self._area = area
        self._step = step
        vp = area.viewport() if hasattr(area, "viewport") else area
        vp.installEventFilter(self)

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() == QEvent.Type.Wheel:
            sb = self._area.verticalScrollBar()
            delta = event.pixelDelta().y()
            if delta == 0:
                delta = int(event.angleDelta().y() / 120.0 * self._step)
            if delta:
                sb.setValue(sb.value() - delta)
            event.accept()
            return True
        return super().eventFilter(obj, event)
