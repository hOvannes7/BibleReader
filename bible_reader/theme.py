"""Темы оформления: палитры, QSS и тёмная рамка окна Windows."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from string import Template

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QWidget

from . import icons
from .settings import config_dir

THEME_ORDER: tuple[str, ...] = (
    "dark",
    "sepia",
    "light",
    "midnight",
    "forest",
    "ocean",
    "rose",
    "olive",
)
DEFAULT_THEME = "dark"


@dataclass(frozen=True)
class Palette:
    id: str
    is_dark: bool
    bg: str
    panel: str
    page: str
    card: str
    card_hover: str
    text: str
    text_dim: str
    text_faint: str
    accent: str
    accent_hover: str
    accent_soft: str
    accent_text: str
    border: str
    verse_num: str
    highlight_bg: str
    focus_bg: str
    danger: str
    scroll: str


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _mix(a: str, b: str, t: float) -> str:
    """Смешение цветов: t=0 → a, t=1 → b."""
    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    r = round(ra + (rb - ra) * t)
    g = round(ga + (gb - ga) * t)
    bl = round(ba + (bb - ba) * t)
    return f"#{r:02x}{g:02x}{bl:02x}"


def _make(
    tid: str,
    is_dark: bool,
    *,
    bg: str,
    panel: str,
    page: str,
    card: str,
    card_hover: str,
    text: str,
    text_dim: str,
    accent: str,
    accent_hover: str,
    accent_soft: str,
    accent_text: str,
    border: str,
    verse_num: str,
    highlight_bg: str,
    focus_bg: str,
    danger: str,
) -> Palette:
    return Palette(
        id=tid,
        is_dark=is_dark,
        bg=bg,
        panel=panel,
        page=page,
        card=card,
        card_hover=card_hover,
        text=text,
        text_dim=text_dim,
        text_faint=_mix(text_dim, bg, 0.45),
        accent=accent,
        accent_hover=accent_hover,
        accent_soft=accent_soft,
        accent_text=accent_text,
        border=border,
        verse_num=verse_num,
        highlight_bg=highlight_bg,
        focus_bg=focus_bg,
        danger=danger,
        scroll=_mix(text_dim, bg, 0.55),
    )


PALETTES: dict[str, Palette] = {
    "dark": _make(
        "dark",
        True,
        bg="#0e1118",
        panel="#11141c",
        page="#0f1219",
        card="#191e2a",
        card_hover="#202737",
        text="#e3e7f0",
        text_dim="#8b94a8",
        accent="#6f9ffc",
        accent_hover="#8fb5ff",
        accent_soft="#22314f",
        accent_text="#081018",
        border="#232a3b",
        verse_num="#73809b",
        highlight_bg="#6b5520",
        focus_bg="#243758",
        danger="#e2687a",
    ),
    "sepia": _make(
        "sepia",
        False,
        bg="#f2e9d4",
        panel="#ece1c8",
        page="#f7f0df",
        card="#efe4cb",
        card_hover="#e7d9bc",
        text="#3a3124",
        text_dim="#8a7a62",
        accent="#9c5a2e",
        accent_hover="#b06a3a",
        accent_soft="#e9d8b8",
        accent_text="#fff8ec",
        border="#dbcdae",
        verse_num="#a69372",
        highlight_bg="#f2d27a",
        focus_bg="#ebd8ae",
        danger="#b5432f",
    ),
    "light": _make(
        "light",
        False,
        bg="#f3f3ef",
        panel="#ebebe5",
        page="#fcfbf8",
        card="#f2f1ec",
        card_hover="#e7e6df",
        text="#1f242d",
        text_dim="#6d7484",
        accent="#2f6fe4",
        accent_hover="#4a84ee",
        accent_soft="#dfe9ff",
        accent_text="#ffffff",
        border="#dfded6",
        verse_num="#9aa1b1",
        highlight_bg="#ffe38a",
        focus_bg="#e0eaff",
        danger="#d2433a",
    ),
    "midnight": _make(
        "midnight",
        True,
        bg="#090e1e",
        panel="#0b1124",
        page="#0a1020",
        card="#131c38",
        card_hover="#1a2649",
        text="#dee5ff",
        text_dim="#8996bd",
        accent="#a48dff",
        accent_hover="#b9a6ff",
        accent_soft="#2a2657",
        accent_text="#0f0b28",
        border="#1d2849",
        verse_num="#6e7cab",
        highlight_bg="#4d3f8f",
        focus_bg="#2c2a66",
        danger="#ff7d90",
    ),
    "forest": _make(
        "forest",
        True,
        bg="#0c1512",
        panel="#0f1b17",
        page="#0d1815",
        card="#16261f",
        card_hover="#1d3229",
        text="#e1efe7",
        text_dim="#86a595",
        accent="#5fd3a0",
        accent_hover="#7ee0b4",
        accent_soft="#1b3b2e",
        accent_text="#06140e",
        border="#1f3a2f",
        verse_num="#6e9483",
        highlight_bg="#5f541e",
        focus_bg="#1d4535",
        danger="#e8727d",
    ),
    "ocean": _make(
        "ocean",
        True,
        bg="#08161e",
        panel="#0a1c26",
        page="#091921",
        card="#102833",
        card_hover="#163544",
        text="#e0f0f7",
        text_dim="#82a3b4",
        accent="#4fc3e8",
        accent_hover="#72d2f0",
        accent_soft="#143a4c",
        accent_text="#04141c",
        border="#183848",
        verse_num="#6a93a5",
        highlight_bg="#5c4f1c",
        focus_bg="#164457",
        danger="#ee6f7f",
    ),
    "rose": _make(
        "rose",
        False,
        bg="#f7efec",
        panel="#f1e3de",
        page="#fcf6f3",
        card="#f3e7e2",
        card_hover="#ead7d1",
        text="#3b2b2b",
        text_dim="#8d7373",
        accent="#bf5d6b",
        accent_hover="#d07280",
        accent_soft="#f3d8dc",
        accent_text="#fff7f6",
        border="#e4d1cb",
        verse_num="#b19595",
        highlight_bg="#f3d489",
        focus_bg="#f2dade",
        danger="#b5432f",
    ),
    "olive": _make(
        "olive",
        False,
        bg="#f1f0e4",
        panel="#e9e8d7",
        page="#f8f7ee",
        card="#efeedd",
        card_hover="#e4e3cf",
        text="#2e3122",
        text_dim="#76785e",
        accent="#6c7f36",
        accent_hover="#7f9443",
        accent_soft="#e2e6c9",
        accent_text="#ffffff",
        border="#d8d7c1",
        verse_num="#9a9c80",
        highlight_bg="#f0d98c",
        focus_bg="#e6ebcf",
        danger="#b5432f",
    ),
}


def palette(theme_id: str) -> Palette:
    return PALETTES.get(theme_id, PALETTES[DEFAULT_THEME])


def is_dark(theme_id: str) -> bool:
    return palette(theme_id).is_dark


# ───────────────────────────── QSS ─────────────────────────────

_QSS_HEAD = r"""
* { outline: none; }
QWidget { color: $text; font-size: $body; }
QMainWindow, QDialog { background: $bg; }
#Root { background: $bg; border: 1px solid $border; }
#Body { background: $bg; }
#TopBar { background: $bg; border-bottom: 1px solid $border; }
#Sidebar { background: $panel; border-right: 1px solid $border; }
#SidebarScroll, #SettingsScroll, #NavScroll, #ChapterGridScroll, #BookmarksScroll { background: transparent; border: none; }
#ScrollBody { background: transparent; }
#ReaderArea { background: $page; }
#ReaderPane { background: $page; }
#PaneHeader { background: $page; border-bottom: 1px solid $border; }
#FooterBar { background: $bg; border-top: 1px solid $border; }
QTextBrowser#Reader { background: $page; border: none; color: $text; selection-background-color: $accent_soft; selection-color: $text; }
QLabel { background: transparent; }
QLabel#Muted { color: $text_dim; }
QLabel#Faint { color: $text_faint; }
QLabel#SectionLabel { color: $text_dim; font-size: $small; font-weight: 700; }
QLabel#CardTitle { color: $text; font-size: $h2; font-weight: 700; }
QLabel#Value { color: $text_dim; font-size: $small; }
QLabel#SearchPillText { color: $text_dim; }
QLabel#Badge { color: $accent; font-size: $small; font-weight: 700; }
QLabel#EmptyTitle { color: $text; font-size: $h1; font-weight: 700; }
QLabel#EmptyText { color: $text_dim; font-size: $h2; }
QLabel#FooterChapter { color: $text; font-size: $body; font-weight: 600; }
QLabel#FooterHints { color: $text_faint; font-size: $small; }
QLabel#SearchHint { color: $text_dim; font-size: $small; }

QPushButton { background: transparent; border: none; color: $text; padding: $pad6 $pad10; border-radius: $r8; font-size: $btn; }
QPushButton:hover { background: $card; }
QPushButton:pressed { background: $accent_soft; }
QPushButton:disabled { color: $text_faint; }
QPushButton#IconBtn { padding: $pad7; border-radius: $r9; background: transparent; }
QPushButton#IconBtn:hover { background: $card; }
QPushButton#IconBtn:pressed { background: $accent_soft; }
QPushButton#IconBtn:checked { background: $accent_soft; }
QPushButton#PillBtn { background: $card; border: 1px solid $border; padding: $pad7 $pad14; border-radius: $r10; font-weight: 600; }
QPushButton#PillBtn:hover { background: $card_hover; border-color: $accent; }
QPushButton#PillBtn:pressed { background: $accent_soft; }
QPushButton#PillBtn:disabled { color: $text_faint; background: $card; border-color: $border; }
QPushButton#AccentBtn { background: $accent; color: $accent_text; font-weight: 600; padding: $pad8 $pad16; border-radius: $r10; }
QPushButton#AccentBtn:hover { background: $accent_hover; }
QPushButton#LinkBtn { color: $accent; padding: $pad4 2px; text-align: left; background: transparent; }
QPushButton#LinkBtn:hover { background: transparent; color: $accent_hover; }
QPushButton#BookRow { text-align: left; padding: $pad7 $pad10; border-radius: $r8; color: $text; }
QPushButton#BookRow:hover { background: $card; }
QPushButton#BookRow:checked { background: $accent_soft; color: $accent; font-weight: 600; }
QPushButton#BookRow:disabled { color: $text_faint; }
QPushButton#SectionToggle { text-align: left; padding: $pad6 4px; border-radius: $r8; font-weight: 700; font-size: $h2; }
QPushButton#SectionToggle:hover { background: $card; }
QPushButton#ChapterChip { background: $card; border: 1px solid transparent; border-radius: $r8; min-width: $chipw; max-width: $chipw; min-height: $chiph; max-height: $chiph; padding: 0px; font-size: $chipfont; color: $text; }
QPushButton#ChapterChip:hover { background: $accent_soft; border-color: $accent; }
QPushButton#ChapterChip[state="read"] { background: $accent_soft; color: $accent; }
QPushButton#ChapterChip[state="current"] { background: $accent; color: $accent_text; font-weight: 700; border-color: $accent; }
QPushButton#SegBtn { background: transparent; border: 1px solid transparent; border-radius: $r8; padding: $pad6 $pad10; color: $text_dim; }
QPushButton#SegBtn:hover { color: $text; background: $card; }
QPushButton#SegBtn:checked { background: $card; color: $text; border-color: $border; font-weight: 600; }
QPushButton#ThemeSwatch { background: transparent; border: 2px solid transparent; border-radius: $r12; padding: 0px; }
QPushButton#ThemeSwatch:hover { border-color: $border; }
QPushButton#ThemeSwatch:checked { border-color: $accent; background: $card; }
QPushButton#IconPick { background: $card; border: 2px solid transparent; border-radius: $r10; padding: $pad4; }
QPushButton#IconPick:hover { border-color: $border; }
QPushButton#IconPick:checked { border-color: $accent; background: $accent_soft; }
QPushButton#FindRow { text-align: left; background: $accent_soft; border: 1px solid $accent; border-radius: $r10; padding: $pad8 $pad12; color: $text; font-weight: 600; }
QPushButton#FindRow:hover { background: $accent; color: $accent_text; }
QPushButton#SearchPill { background: $card; border: 1px solid $border; border-radius: $r10; padding: 0px $pad10; min-height: $pillh; text-align: left; }
QPushButton#SearchPill:hover { border-color: $accent; background: $card_hover; }
QPushButton#SearchPill:pressed { background: $accent_soft; border-color: $accent; }
QPushButton#SearchPill:checked { background: $accent_soft; border-color: $accent; }
QPushButton#SearchPill:checked:hover { background: $accent_soft; border-color: $accent; }
QPushButton#BookmarkRow { background: $card; border: 1px solid $border; border-radius: $r12; padding: $pad10; text-align: left; }
QPushButton#BookmarkRow:hover { border-color: $accent; background: $card_hover; }
QPushButton#DesignTile { background: transparent; border: none; padding: 0px; }

QLineEdit { background: $card; border: 1px solid $border; border-radius: $r9; padding: $pad7 $pad10; color: $text; selection-background-color: $accent_soft; selection-color: $text; }
QLineEdit:focus { border-color: $accent; }
QLineEdit#BigInput { padding: $pad9 $pad12; font-size: $h2; border-radius: $r10; }
QLineEdit#BookSearchInput { padding: 0px $pad10; border-radius: $r10; min-height: $pillh; }
QComboBox { background: $card; border: 1px solid $border; border-radius: $r9; padding: $pad7 $pad28 $pad7 $pad10; color: $text; }
QComboBox:hover { border-color: $accent; }
QComboBox:focus { border-color: $accent; }
QComboBox::drop-down { border: none; width: $pad28; }
QComboBox::down-arrow { image: url($chevron); width: $arrow; height: $arrow; }
QComboBox QAbstractItemView { background: $card; border: 1px solid $border; border-radius: $r8; padding: 4px; outline: 0; selection-background-color: $accent_soft; selection-color: $text; }
QComboBox QAbstractItemView::item { min-height: $itemh; padding: 4px 8px; border-radius: 6px; color: $text; }

QCheckBox { spacing: $pad8; color: $text; }
QCheckBox::indicator { width: $cb; height: $cb; border: 1px solid $border; border-radius: $r5; background: $card; }
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url($check); }

QSlider { min-height: $sldh; }
QSlider::groove:horizontal { height: 4px; background: $border; border-radius: 2px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: 2px; }
QSlider::add-page:horizontal { background: $border; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; background: $accent; }
QSlider::handle:horizontal:hover { background: $accent_hover; }

QScrollBar:vertical { background: transparent; width: $sbw; margin: 2px 1px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: 3px; min-height: 36px; }
QScrollBar::handle:vertical:hover { background: $accent; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar[scrollHidden="true"]:vertical { background: transparent; }
QScrollBar[scrollHidden="true"]::handle:vertical,
QScrollBar[scrollHidden="true"]::handle:vertical:hover { background: transparent; min-height: 0px; }
QScrollBar[scrollHidden="true"]::add-line:vertical, QScrollBar[scrollHidden="true"]::sub-line:vertical { height: 0px; }
QScrollBar[scrollHidden="true"]::add-page:vertical, QScrollBar[scrollHidden="true"]::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { height: 0px; }

QListWidget { background: transparent; border: none; outline: 0; }
QListWidget::item { border-radius: $r8; padding: 2px; color: $text; }
QListWidget::item:hover { background: $card; }
QListWidget::item:selected { background: $accent_soft; color: $text; }
QListWidget#FindList::item { padding: 0px; margin: 0px 0px 2px 0px; }
QListWidget#FindList::item:hover { background: transparent; }
QListWidget#FindList::item:selected { background: transparent; }

QMenu { background: $card; border: 1px solid $border; border-radius: $r10; padding: 6px; }
QMenu::item { padding: $pad7 24px $pad7 12px; border-radius: 6px; color: $text; }
QMenu::item:selected { background: $accent_soft; }
QMenu::item:disabled { color: $text_faint; }
QMenu::separator { height: 1px; background: $border; margin: 5px 8px; }
QMenu::icon { padding-left: 8px; }

QToolTip { background-color: $tooltip_bg; color: $text; border: 1px solid $tooltip_border; border-radius: $r10; padding: $pad7 $pad10; font-size: $small; }

QProgressBar#ReadProgress { background: $border; border: none; border-radius: 3px; min-height: 6px; max-height: 6px; }
QProgressBar#ReadProgress::chunk { background: $accent; border-radius: 3px; }

#FindPanel { background: $panel; border: 1px solid $border; border-radius: $r14; }
#SettingsPanel { background: $panel; border-left: 1px solid $border; }
#Toast { background: $card; border: 1px solid $border; border-radius: $r12; padding: $pad9 $pad16; }
#Toast QLabel { color: $text; }
QFrame#Card { background: $card; border: 1px solid $border; border-radius: $r12; }
QFrame#HLine { background: $border; border: none; }
QFrame#VLine { background: $border; border: none; }
QSplitter::handle { background: $border; }
QSplitter::handle:horizontal { width: 1px; }
QSplitter::handle:vertical { height: 1px; }

QFrame#BookRow { background: transparent; border-radius: $r8; }
QFrame#BookRow:hover { background: $card; }
QFrame#BookRow[selected="true"] { background: $accent_soft; }
QFrame#BookRow[absent="true"] QLabel#RowName { color: $text_faint; }
QFrame#BookRow[absent="true"] QLabel#RowCount { color: $text_faint; }
QLabel#RowName { color: $text; }
QLabel#RowCount { color: $text_dim; font-size: $small; }
QFrame#BookRow[selected="true"] QLabel#RowName { color: $accent; font-weight: 600; }
QFrame#BookRow[selected="true"] QLabel#RowCount { color: $accent; }
QLabel#GroupLabel { color: $text_dim; font-size: $small; font-weight: 700; padding-left: 12px; padding-top: 4px; }
QLabel#ResultRef { color: $accent; font-size: $small; font-weight: 700; }
QLabel#ResultText { color: $text; }
QFrame#BookmarkRow { background: $card; border: 1px solid $border; border-radius: $r12; }
QFrame#BookmarkRow:hover { border-color: $accent; background: $card_hover; }
QListWidget#NavBooks { background: transparent; border: 1px solid $border; border-radius: $r10; padding: 4px; }
QListWidget#NavBooks::item { padding: 7px 10px; border-radius: 6px; }
QListWidget#NavBooks::item:disabled { color: $text_faint; }
QDialog#NavigatorDialog, QDialog#BookmarksDialog, QDialog#PostcardDialog { background: transparent; border: none; }
#DialogSurface { background: $bg; border: 1px solid $border; border-radius: $r16; }
QSizeGrip { width: 16px; height: 16px; background: transparent; }
"""


def _ensure_qss_assets(pal: Palette) -> dict[str, str]:
    """Рисует PNG для QSS (стрелка комбобокса, галочка чекбокса) в кэш."""
    cache = config_dir() / "cache"
    try:
        cache.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

    def save(name: str, icon_name: str, color: str, size: int) -> str:
        path: Path = cache / f"{name}-{pal.id}.png"
        try:
            if not path.exists():
                pm = icons.render_pixmap(icon_name, color, size, 2.0)
                pm.save(str(path), "PNG")
        except Exception:
            pass
        return path.as_posix()

    return {
        "chevron": save("chevron-down", "chevron-down", pal.text_dim, 12),
        "check": save("check", "check", pal.accent_text, 12),
    }


def _rgba(hex_color: str, alpha: int) -> str:
    r, g, b = _rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def build_qss(pal: Palette, scale: float, assets: dict[str, str]) -> str:
    def px(v: float) -> str:
        return f"{max(1, round(v * scale))}px"

    mapping = {
        "bg": pal.bg,
        "panel": pal.panel,
        "page": pal.page,
        "card": pal.card,
        "card_hover": pal.card_hover,
        "text": pal.text,
        "text_dim": pal.text_dim,
        "text_faint": pal.text_faint,
        "accent": pal.accent,
        "accent_hover": pal.accent_hover,
        "accent_soft": pal.accent_soft,
        "accent_text": pal.accent_text,
        "border": pal.border,
        "scroll": pal.scroll,
        "danger": pal.danger,
        "body": px(13.5),
        "small": px(11.5),
        "btn": px(13.5),
        "h1": px(22),
        "h2": px(15.5),
        "chipfont": px(12.5),
        "pad4": px(4),
        "pad6": px(6),
        "pad7": px(7),
        "pad8": px(8),
        "pad9": px(9),
        "pad10": px(10),
        "pad12": px(12),
        "pad14": px(14),
        "pad16": px(16),
        "pad28": px(28),
        "r5": px(5),
        "r8": px(8),
        "r9": px(9),
        "r10": px(10),
        "r12": px(12),
        "r14": px(14),
        "r16": px(16),
        "sbw": px(10),
        "chipw": px(40),
        "chiph": px(32),
        "pillh": px(34),
        "arrow": px(12),
        "itemh": px(28),
        "cb": px(18),
        "sldh": px(26),
        "chevron": assets.get("chevron", ""),
        "check": assets.get("check", ""),
        "tooltip_bg": _rgba(pal.card if pal.is_dark else pal.page, 205 if pal.is_dark else 228),
        "tooltip_border": _rgba("#ffffff", 36) if pal.is_dark else _rgba("#000000", 26),
    }
    return Template(_QSS_HEAD).substitute(mapping)


def apply_theme(app: QApplication, theme_id: str, scale: float = 1.0) -> Palette:
    """Применяет тему ко всему приложению: QPalette + QSS."""
    pal = palette(theme_id)
    qp = QPalette()
    qp.setColor(QPalette.ColorRole.Window, QColor(pal.bg))
    qp.setColor(QPalette.ColorRole.WindowText, QColor(pal.text))
    qp.setColor(QPalette.ColorRole.Base, QColor(pal.card))
    qp.setColor(QPalette.ColorRole.AlternateBase, QColor(pal.panel))
    qp.setColor(QPalette.ColorRole.Text, QColor(pal.text))
    qp.setColor(QPalette.ColorRole.Button, QColor(pal.card))
    qp.setColor(QPalette.ColorRole.ButtonText, QColor(pal.text))
    qp.setColor(QPalette.ColorRole.Highlight, QColor(pal.accent))
    qp.setColor(QPalette.ColorRole.HighlightedText, QColor(pal.accent_text))
    qp.setColor(QPalette.ColorRole.ToolTipBase, QColor(pal.card))
    qp.setColor(QPalette.ColorRole.ToolTipText, QColor(pal.text))
    qp.setColor(QPalette.ColorRole.PlaceholderText, QColor(pal.text_dim))
    qp.setColor(QPalette.ColorRole.Link, QColor(pal.accent))
    qp.setColor(QPalette.ColorRole.BrightText, QColor(pal.danger))
    app.setPalette(qp)
    assets = _ensure_qss_assets(pal)
    app.setStyleSheet(build_qss(pal, scale, assets))
    return pal


def repolish(widget: QWidget) -> None:
    """Переприменить QSS к виджету после смены динамического свойства."""
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def set_dark_titlebar(widget: QWidget, dark: bool) -> None:
    """Тёмная системная полоса заголовка Windows 10/11 (если ОС позволяет)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        hwnd = int(widget.winId())
        value = ctypes.c_int(1 if dark else 0)
        dwmapi = ctypes.windll.dwmapi
        # 20 — DWMWA_USE_IMMERSIVE_DARK_MODE (Win10 2004+), 19 — старый билд
        for attr in (20, 19):
            try:
                dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value))
            except Exception:
                pass
    except Exception:
        pass
