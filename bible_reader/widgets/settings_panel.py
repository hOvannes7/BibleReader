"""Выдвижная панель настроек: тема, типографика, интерфейс, библиотека, о приложении."""
from __future__ import annotations

from typing import Any, Callable, Optional

from PySide6.QtCore import QCoreApplication, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .. import i18n, icons, theme
from ..data import Library
from ..settings import APP_VERSION, Settings
from ..theme import Palette
from .common import RoundedComboBox, SegmentedControl, WrapCheckBox, icon_button, set_button_icon


class WheelSafeSlider(QSlider):
    """Ползунок не меняет значение от колеса мыши — колесо листает настройки."""

    def wheelEvent(self, event):  # noqa: N802
        # Передаём колесо в QScrollArea настроек, чтобы панель продолжала
        # прокручиваться, когда курсор оказался над ползунком.
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, QScrollArea):
            parent = parent.parentWidget()
        if parent is None:
            event.ignore()
            return
        viewport = parent.viewport()
        local = viewport.mapFromGlobal(event.globalPosition().toPoint())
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
        QCoreApplication.sendEvent(viewport, forwarded)
        event.accept()


class WheelValueLabel(QLabel):
    """Числовое значение параметра: колесо над ним меняет значение ползунка."""

    stepRequested = Signal(int)

    def wheelEvent(self, event):  # noqa: N802
        delta = event.angleDelta().y()
        if delta == 0:
            delta = event.pixelDelta().y()
        if delta == 0:
            event.ignore()
            return
        self.stepRequested.emit(1 if delta > 0 else -1)
        event.accept()


class ThemeSwatch(QPushButton):
    """Мини-превью темы: фон, «страница» с образцом текста и акцентом + название."""

    def __init__(self, theme_id: str, name: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("ThemeSwatch")
        self.setCheckable(True)
        self.setFixedSize(80, 82)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.theme_id = theme_id
        self._name = name
        self.ui_palette: Palette = theme.palette(theme_id)

    def set_name(self, name: str) -> None:
        self._name = name
        self.update()

    def paintEvent(self, event):  # noqa: N802
        pal = theme.palette(self.theme_id)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = self.rect()
        # подложка и название — цвета текущей темы, образец внутри — своей
        ui = self.ui_palette
        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(ui.accent_soft))
            p.drawRoundedRect(QRectF(1, 1, r.width() - 2, r.height() - 2), 12, 12)
        box = QRectF(10, 8, r.width() - 20, 40)
        p.setPen(QPen(QColor(pal.accent if self.isChecked() else pal.border), 1.6))
        p.setBrush(QColor(pal.bg))
        p.drawRoundedRect(box, 8, 8)
        page = box.adjusted(5, 5, -5, -5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal.page))
        p.drawRoundedRect(page, 4, 4)
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(pal.text))
        p.drawText(
            page.adjusted(5, 0, -18, 0),
            int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
            "Aa",
        )
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal.accent))
        p.drawEllipse(QPointF(page.right() - 10, page.center().y()), 3.2, 3.2)
        f2 = QFont(self.font())
        f2.setPixelSize(12)
        f2.setBold(self.isChecked())
        p.setFont(f2)
        p.setPen(QColor(ui.text))
        p.drawText(
            QRectF(0, 52, r.width(), 24),
            int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
            self._name,
        )
        p.end()


class SettingsPanel(QFrame):
    settingChanged = Signal(str, object)
    refreshRequested = Signal()
    resetRequested = Signal()
    statsResetRequested = Signal()
    closed = Signal()

    def __init__(self, library: Library, settings: Settings, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("SettingsPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFixedWidth(414)

        self.library = library
        self.settings = settings
        self._lang = settings.lang
        self._palette: Palette = theme.palette(settings.theme)
        self._updating = False

        self._sliders: dict[str, tuple[QSlider, QLabel, Callable[[int], Any], Callable[[int], str]]] = {}
        self._theme_swatches: dict[str, ThemeSwatch] = {}
        self._icon_buttons: dict[str, QPushButton] = {}
        self._lang_combo: Optional[RoundedComboBox] = None
        self._serif_seg: Optional[SegmentedControl] = None
        self._mode_seg: Optional[SegmentedControl] = None
        self._check_numbers: Optional[QCheckBox] = None
        self._check_zach: Optional[QCheckBox] = None
        self._check_sync_scroll: Optional[QCheckBox] = None
        self._theme_group: Optional[QButtonGroup] = None
        self._icon_group: Optional[QButtonGroup] = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget(self)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 14, 12, 10)
        hl.setSpacing(8)
        self.title_label = QLabel(header)
        self.title_label.setObjectName("CardTitle")
        hl.addWidget(self.title_label)
        hl.addStretch(1)
        self.btn_close = icon_button("close", "Esc", self._palette.text, 16, header)
        self.btn_close.clicked.connect(self.closed.emit)
        hl.addWidget(self.btn_close)
        root.addWidget(header)

        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("SettingsScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body = QWidget()
        self.body.setObjectName("ScrollBody")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(16, 4, 14, 18)
        self.body_layout.setSpacing(12)
        self.scroll.setWidget(self.body)
        root.addWidget(self.scroll, 1)

        # Содержимое собирается при первом открытии панели — не тормозит запуск.
        self._built = False
        self.title_label.setText(i18n.s(self._lang).settings)

    def ensure_built(self) -> None:
        if not self._built:
            self._build_content()

    def showEvent(self, event):  # noqa: N802
        self.ensure_built()
        super().showEvent(event)

    # ── построение ──
    def _card(self) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame(self.body)
        card.setObjectName("Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 14)
        lay.setSpacing(10)
        return card, lay

    def _section(self, text: str) -> QLabel:
        lbl = QLabel(text, self.body)
        lbl.setObjectName("SectionLabel")
        return lbl

    def _clear_body(self) -> None:
        while self.body_layout.count():
            item = self.body_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._sliders.clear()
        self._theme_swatches.clear()
        self._icon_buttons.clear()
        self._lang_combo = None
        self._serif_seg = None
        self._mode_seg = None
        self._check_numbers = None
        self._check_zach = None
        self._check_sync_scroll = None
        self._theme_group = None
        self._icon_group = None

    def _add_slider(
        self,
        parent_layout: QVBoxLayout,
        title: str,
        key: str,
        minv: int,
        maxv: int,
        step: int,
        to_slider: Callable[[Any], int],
        from_slider: Callable[[int], Any],
        fmt: Callable[[int], str],
    ) -> None:
        row = QWidget(self.body)
        rl = QVBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(4)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel(title, row)
        val_lbl = WheelValueLabel("", row)
        val_lbl.setObjectName("Value")
        head.addWidget(lbl)
        head.addStretch(1)
        head.addWidget(val_lbl)
        rl.addLayout(head)
        slider = WheelSafeSlider(Qt.Orientation.Horizontal, row)
        slider.setRange(minv, maxv)
        slider.setSingleStep(step)
        slider.setPageStep(step * 2)
        slider.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        val_lbl.stepRequested.connect(
            lambda direction, s=slider: s.setValue(s.value() + direction * s.singleStep())
        )
        rl.addWidget(slider)
        parent_layout.addWidget(row)

        def on_change(v: int) -> None:
            val_lbl.setText(fmt(v))
            if not self._updating:
                self.settingChanged.emit(key, from_slider(v))

        slider.valueChanged.connect(on_change)
        self._sliders[key] = (slider, val_lbl, from_slider, fmt)
        self._sync_slider(key)

    def _sync_slider(self, key: str) -> None:
        info = self._sliders.get(key)
        if not info:
            return
        slider, val_lbl, from_slider, fmt = info
        # приводим значение настройки к ближайшему шагу ползунка
        target = None
        if key == "font_size":
            target = int(round(self.settings.font_size))
        elif key == "line_height":
            target = int(round(self.settings.line_height * 100))
        elif key == "column_width":
            target = int(round(self.settings.column_width))
        elif key == "ui_scale":
            target = int(round(self.settings.ui_scale * 100))
        if target is None:
            return
        target = max(slider.minimum(), min(slider.maximum(), target))
        self._updating = True
        slider.setValue(target)
        self._updating = False
        val_lbl.setText(fmt(target))

    def _build_content(self) -> None:
        self._clear_body()
        self._built = True
        s = i18n.s(self._lang)
        pal = self._palette
        self.title_label.setText(s.settings)

        # ── тема ──
        card, lay = self._card()
        lay.addWidget(self._section(s.theme))
        grid = QGridLayout()
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(4)
        self._theme_group = QButtonGroup(self)
        self._theme_group.setExclusive(True)
        for i, tid in enumerate(theme.THEME_ORDER):
            sw = ThemeSwatch(tid, getattr(s, f"theme_{tid}", tid), card)
            sw.ui_palette = self._palette
            sw.setChecked(tid == self.settings.theme)
            sw.clicked.connect(lambda _=False, t=tid: self._choose_theme(t))
            self._theme_group.addButton(sw)
            grid.addWidget(sw, i // 4, i % 4)
            self._theme_swatches[tid] = sw
        lay.addLayout(grid)
        self.body_layout.addWidget(card)

        # ── текст Писания ──
        card, lay = self._card()
        lay.addWidget(self._section(s.text_section))
        self._serif_seg = SegmentedControl([s.serif, s.sans], card)
        self._serif_seg.set_index(0 if self.settings.font_serif else 1)
        self._serif_seg.changed.connect(self._on_serif_changed)
        lay.addWidget(self._serif_seg)
        self._add_slider(
            lay, s.size, "font_size", 14, 40, 1,
            to_slider=lambda v: int(round(v)),
            from_slider=lambda i: float(i),
            fmt=lambda i: f"{i} px",
        )
        self._add_slider(
            lay, s.line_height, "line_height", 115, 260, 5,
            to_slider=lambda v: int(round(v * 100)),
            from_slider=lambda i: i / 100.0,
            fmt=lambda i: f"{i / 100:.2f}",
        )
        self._add_slider(
            lay, s.column_width, "column_width", 460, 1000, 20,
            to_slider=lambda v: int(round(v)),
            from_slider=lambda i: float(i),
            fmt=lambda i: f"{i} px",
        )
        self._mode_seg = SegmentedControl([s.by_verse, s.paragraph], card)
        self._mode_seg.set_index(1 if self.settings.paragraph else 0)
        self._mode_seg.changed.connect(self._on_mode_changed)
        lay.addWidget(self._mode_seg)
        self._check_numbers = WrapCheckBox(s.show_numbers, card)
        self._check_numbers.setChecked(self.settings.show_verse_numbers)
        self._check_numbers.toggled.connect(self._on_numbers_toggled)
        lay.addWidget(self._check_numbers)
        self._check_zach = WrapCheckBox(s.show_zach, card)
        self._check_zach.setChecked(self.settings.show_zach)
        self._check_zach.toggled.connect(self._on_zach_toggled)
        lay.addWidget(self._check_zach)
        self._check_sync_scroll = WrapCheckBox(s.sync_scroll, card)
        self._check_sync_scroll.setChecked(self.settings.sync_scroll)
        self._check_sync_scroll.toggled.connect(self._on_sync_scroll_toggled)
        lay.addWidget(self._check_sync_scroll)
        self.body_layout.addWidget(card)

        # ── интерфейс ──
        card, lay = self._card()
        lay.addWidget(self._section(s.interface))
        self._add_slider(
            lay, s.scale, "ui_scale", 80, 170, 5,
            to_slider=lambda v: int(round(v * 100)),
            from_slider=lambda i: i / 100.0,
            fmt=lambda i: f"{i}%",
        )
        lang_row = QHBoxLayout()
        lang_row.setContentsMargins(0, 0, 0, 0)
        lang_lbl = QLabel(s.language, card)
        self._lang_combo = RoundedComboBox(card)
        self._lang_combo.setMinimumWidth(150)
        self._lang_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._lang_combo.blockSignals(True)
        for code in i18n.ALL_LANGS:
            self._lang_combo.addItem(i18n.NATIVE_NAMES[code], code)
        idx = self._lang_combo.findData(self.settings.lang)
        if idx >= 0:
            self._lang_combo.setCurrentIndex(idx)
        self._lang_combo.blockSignals(False)
        self._lang_combo.currentIndexChanged.connect(self._on_lang_changed)
        lang_row.addWidget(lang_lbl)
        lang_row.addStretch(1)
        lang_row.addWidget(self._lang_combo)
        lay.addLayout(lang_row)

        icon_lbl = QLabel(s.app_icon, card)
        lay.addWidget(icon_lbl)
        icon_row = QHBoxLayout()
        icon_row.setSpacing(6)
        self._icon_group = QButtonGroup(self)
        self._icon_group.setExclusive(True)
        for icon_id in i18n.ICON_VARIANTS:
            btn = QPushButton(card)
            btn.setObjectName("IconPick")
            btn.setCheckable(True)
            btn.setFixedSize(48, 44)
            btn.setIcon(icons.app_icon(icon_id))
            btn.setIconSize(QSize(30, 30))
            btn.setToolTip(i18n.icon_title(self._lang, icon_id))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setChecked(icon_id == self.settings.icon)
            btn.clicked.connect(lambda _=False, iid=icon_id: self._choose_icon(iid))
            self._icon_group.addButton(btn)
            icon_row.addWidget(btn)
            self._icon_buttons[icon_id] = btn
        icon_row.addStretch(1)
        lay.addLayout(icon_row)
        self.body_layout.addWidget(card)

        # ── библиотека ──
        card, lay = self._card()
        lay.addWidget(self._section(s.library))
        t = self.library.translation(self.settings.translation)
        raw_path = str(self.library.data_root)
        # длинный путь без пробелов иначе распирает панель по минимальной ширине
        pretty_path = raw_path.replace("\\", "\\\u200b").replace("/", "/\u200b")
        path_lbl = QLabel(i18n.fill(s.about_data_path, path=pretty_path), card)
        path_lbl.setObjectName("Muted")
        path_lbl.setWordWrap(True)
        path_lbl.setToolTip(raw_path)
        lay.addWidget(path_lbl)
        if t is not None:
            cnt = QLabel(i18n.fill(s.chapters_status, n=t.chapters_downloaded), card)
            cnt.setObjectName("Muted")
            lay.addWidget(cnt)
        btns = QHBoxLayout()
        btns.setContentsMargins(0, 0, 0, 0)
        refresh_btn = QPushButton(s.refresh, card)
        refresh_btn.setObjectName("CardBtn")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        set_button_icon(refresh_btn, "refresh", pal.text, 16)
        refresh_btn.setToolTip(s.refresh_tooltip)
        refresh_btn.clicked.connect(self.refreshRequested.emit)
        btns.addWidget(refresh_btn)
        btns.addStretch(1)
        lay.addLayout(btns)
        self.body_layout.addWidget(card)

        # ── сброс настроек и статистики ──
        card, lay = self._card()
        lay.addWidget(self._section(s.reset_section))
        reset_settings_btn = QPushButton(s.settings_reset, card)
        reset_settings_btn.setObjectName("CardBtn")
        reset_settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_settings_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        reset_settings_btn.clicked.connect(self.resetRequested.emit)
        lay.addWidget(reset_settings_btn)
        reset_stats_btn = QPushButton(s.stats_reset, card)
        reset_stats_btn.setObjectName("CardBtn")
        reset_stats_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_stats_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        reset_stats_btn.clicked.connect(self.statsResetRequested.emit)
        lay.addWidget(reset_stats_btn)
        self.body_layout.addWidget(card)

        # ── о приложении ──
        card, lay = self._card()
        lay.addWidget(self._section(s.about))
        intro = QLabel(s.about_intro, card)
        intro.setWordWrap(True)
        lay.addWidget(intro)
        tr_title = QLabel(s.about_translations, card)
        tr_title.setObjectName("SectionLabel")
        lay.addWidget(tr_title)
        for t in self.library.translations:
            line = QLabel(
                f"•  {i18n.translation_name(self._lang, t.id)} — "
                + i18n.fill(s.chapters_status, n=t.chapters_downloaded),
                card,
            )
            line.setObjectName("Muted")
            line.setWordWrap(True)
            lay.addWidget(line)
        add_title = QLabel(s.about_add, card)
        add_title.setObjectName("SectionLabel")
        lay.addSpacing(2)
        lay.addWidget(add_title)
        add_text = QLabel(s.about_add_text, card)
        add_text.setObjectName("Muted")
        add_text.setWordWrap(True)
        lay.addWidget(add_text)
        ver = QLabel(i18n.fill(s.about_version, v=APP_VERSION), card)
        ver.setObjectName("Faint")
        lay.addSpacing(2)
        lay.addWidget(ver)
        self.body_layout.addWidget(card)

        self.body_layout.addStretch(1)
        self.load_from_settings()

    # ── синхронизация ──
    def load_from_settings(self) -> None:
        if not self._built:
            return
        self._updating = True
        try:
            for tid, sw in self._theme_swatches.items():
                sw.setChecked(tid == self.settings.theme)
            for icon_id, btn in self._icon_buttons.items():
                btn.setChecked(icon_id == self.settings.icon)
            if self._serif_seg is not None:
                self._serif_seg.set_index(0 if self.settings.font_serif else 1)
            if self._mode_seg is not None:
                self._mode_seg.set_index(1 if self.settings.paragraph else 0)
            if self._check_numbers is not None:
                self._check_numbers.setChecked(self.settings.show_verse_numbers)
            if self._check_zach is not None:
                self._check_zach.setChecked(self.settings.show_zach)
            if self._check_sync_scroll is not None:
                self._check_sync_scroll.setChecked(self.settings.sync_scroll)
            if self._lang_combo is not None:
                idx = self._lang_combo.findData(self.settings.lang)
                if idx >= 0:
                    self._lang_combo.blockSignals(True)
                    self._lang_combo.setCurrentIndex(idx)
                    self._lang_combo.blockSignals(False)
        finally:
            self._updating = False
        for key in list(self._sliders.keys()):
            self._sync_slider(key)
        for sw in self._theme_swatches.values():
            sw.update()

    def retranslate(self) -> None:
        """Полная пересборка содержимого на новом языке интерфейса."""
        self._lang = self.settings.lang
        if not self._built:
            self.title_label.setText(i18n.s(self._lang).settings)
            return
        scroll_pos = self.scroll.verticalScrollBar().value()
        self._build_content()
        self.scroll.verticalScrollBar().setValue(scroll_pos)

    def apply_palette(self, pal: Palette) -> None:
        self._palette = pal
        set_button_icon(self.btn_close, "close", pal.text, 16)
        for sw in self._theme_swatches.values():
            sw.ui_palette = pal
            sw.update()
        for btn in self.body.findChildren(QPushButton):
            name = btn.property("icon_name")
            if name:
                size = int(btn.property("icon_size") or 16)
                btn.setIcon(icons.icon(str(name), pal.text, size))

    def set_theme_checked(self, tid: str) -> None:
        sw = self._theme_swatches.get(tid)
        if sw is not None and not sw.isChecked():
            self._updating = True
            sw.setChecked(True)
            self._updating = False
            sw.update()

    def set_icon_checked(self, icon_id: str) -> None:
        btn = self._icon_buttons.get(icon_id)
        if btn is not None and not btn.isChecked():
            self._updating = True
            btn.setChecked(True)
            self._updating = False

    # ── обработчики ──
    def _choose_theme(self, tid: str) -> None:
        if self._updating or tid == self.settings.theme:
            return
        self.settingChanged.emit("theme", tid)

    def _choose_icon(self, icon_id: str) -> None:
        if self._updating or icon_id == self.settings.icon:
            return
        self.settingChanged.emit("icon", icon_id)

    def _on_serif_changed(self, idx: int) -> None:
        if not self._updating:
            self.settingChanged.emit("font_serif", idx == 0)

    def _on_mode_changed(self, idx: int) -> None:
        if not self._updating:
            self.settingChanged.emit("paragraph", idx == 1)

    def _on_numbers_toggled(self, checked: bool) -> None:
        if not self._updating:
            self.settingChanged.emit("show_verse_numbers", checked)

    def _on_zach_toggled(self, checked: bool) -> None:
        if not self._updating:
            self.settingChanged.emit("show_zach", checked)

    def _on_sync_scroll_toggled(self, checked: bool) -> None:
        if not self._updating:
            self.settingChanged.emit("sync_scroll", checked)

    def _on_lang_changed(self, idx: int) -> None:
        if self._updating or idx < 0 or self._lang_combo is None:
            return
        code = self._lang_combo.itemData(idx)
        if code and code != self.settings.lang:
            self.settingChanged.emit("lang", str(code))

    # ── позиция ──
    def place(self, top: int) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        rtl = parent.layoutDirection() == Qt.LayoutDirection.RightToLeft
        x = 0 if rtl else parent.width() - self.width()
        self.setGeometry(x, top, self.width(), parent.height() - top)
