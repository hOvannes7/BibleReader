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
    # Страница — самая «бумажная» поверхность, рамка вокруг чуть темнее.
    # Контраст основного текста держим около 9–13:1: читается долго и не режет глаза.
    # Графит: тёплый нейтральный серый, приглушённый голубой акцент.
    "dark": _make(
        "dark",
        True,
        bg="#18191b",
        panel="#1d1e21",
        page="#202124",
        card="#2a2c30",
        card_hover="#34363b",
        text="#d6d3cc",
        text_dim="#9d9b96",
        accent="#8fadd9",
        accent_hover="#a6c0e6",
        accent_soft="#2d3849",
        accent_text="#121821",
        border="#34363b",
        verse_num="#85837e",
        highlight_bg="#57491f",
        focus_bg="#2c3442",
        danger="#e07a7f",
    ),
    # Старая книга: кремовая бумага, коричневые чернила, киноварь.
    "sepia": _make(
        "sepia",
        False,
        bg="#e6d9bf",
        panel="#eadfc7",
        page="#f3ead6",
        card="#ddcdac",
        card_hover="#d3c09b",
        text="#43362a",
        text_dim="#6e5d48",
        accent="#94452b",
        accent_hover="#7c3720",
        accent_soft="#e2caa5",
        accent_text="#fdf6e8",
        border="#d2c09d",
        verse_num="#8d7759",
        highlight_bg="#ebcf7e",
        focus_bg="#e9d9b6",
        danger="#a83a2c",
    ),
    # Светлая: мягкая бумага без чистого белого, чернильно-синий акцент.
    "light": _make(
        "light",
        False,
        bg="#e9e8e4",
        panel="#efeeea",
        page="#f7f6f2",
        card="#e2e0da",
        card_hover="#d8d6cf",
        text="#2c2e33",
        text_dim="#5f6167",
        accent="#3b5f9e",
        accent_hover="#2f4e85",
        accent_soft="#d9e0ee",
        accent_text="#ffffff",
        border="#d5d3cc",
        verse_num="#83848a",
        highlight_bg="#f5dc8c",
        focus_bg="#e2e7f1",
        danger="#b83f38",
    ),
    # Полночь: индиго и свет латунной лампады.
    "midnight": _make(
        "midnight",
        True,
        bg="#111524",
        panel="#141929",
        page="#181d2f",
        card="#232a42",
        card_hover="#2d3551",
        text="#d3d2da",
        text_dim="#989bb2",
        accent="#d6b375",
        accent_hover="#e4c58d",
        accent_soft="#353043",
        accent_text="#1c1608",
        border="#2c334d",
        verse_num="#7f829d",
        highlight_bg="#55461f",
        focus_bg="#2b2d45",
        danger="#e8818e",
    ),
    # Лес: хвойная зелень, акцент цвета мха.
    "forest": _make(
        "forest",
        True,
        bg="#141b17",
        panel="#17201b",
        page="#1b251f",
        card="#25322a",
        card_hover="#2e3e34",
        text="#d3dacd",
        text_dim="#96a596",
        accent="#a9c686",
        accent_hover="#bdd89b",
        accent_soft="#2f412e",
        accent_text="#131b0d",
        border="#2f3f35",
        verse_num="#7c8c7d",
        highlight_bg="#554d20",
        focus_bg="#2a3b2c",
        danger="#df8178",
    ),
    # Море: глубокий петроль, акцент морской волны.
    "ocean": _make(
        "ocean",
        True,
        bg="#0f1c21",
        panel="#122228",
        page="#16282f",
        card="#1f363f",
        card_hover="#28434e",
        text="#cfdcdd",
        text_dim="#91a9ae",
        accent="#6fc6bd",
        accent_hover="#8bd8cf",
        accent_soft="#1d4044",
        accent_text="#06201e",
        border="#28424b",
        verse_num="#789298",
        highlight_bg="#544c22",
        focus_bg="#1e3b42",
        danger="#e4817f",
    ),
    # Роза: пудровая бумага, винный акцент.
    "rose": _make(
        "rose",
        False,
        bg="#eddfde",
        panel="#f1e5e4",
        page="#f9f0ee",
        card="#e6d3d3",
        card_hover="#ddc5c6",
        text="#43303a",
        text_dim="#745c66",
        accent="#9c3f60",
        accent_hover="#842f4e",
        accent_soft="#ecd2da",
        accent_text="#fff7f8",
        border="#ddc8ca",
        verse_num="#93787f",
        highlight_bg="#f2d78f",
        focus_bg="#f1dde1",
        danger="#ab3a30",
    ),
    # Олива: серо-зелёный лён, оливковый акцент.
    "olive": _make(
        "olive",
        False,
        bg="#e2e3d3",
        panel="#e7e8d9",
        page="#f1f1e5",
        card="#d8dac5",
        card_hover="#cdd0b7",
        text="#30342a",
        text_dim="#5d6250",
        accent="#5c6a23",
        accent_hover="#4a5619",
        accent_soft="#d9dfb6",
        accent_text="#fbfcf0",
        border="#cccfb6",
        verse_num="#7d826a",
        highlight_bg="#eed682",
        focus_bg="#e3e7c9",
        danger="#a94032",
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
#TopBar { background: $bg; border: none; }
#Sidebar { background: $bg; border: none; }
#SidebarScroll, #SettingsScroll, #NavScroll, #ChapterGridScroll, #BookmarksScroll { background: transparent; border: none; }
#ScrollBody { background: transparent; }
#ReaderArea { background: $page; }
#ReaderPane { background: $page; }
#PaneHeader { background: $page; border-bottom: 1px solid $border; }
#FooterBar { background: $bg; border: none; }
QTextBrowser#Reader { background: $page; border: none; color: $text; selection-background-color: $accent_soft; selection-color: $text; }
QLabel { background: transparent; }
QLabel#Muted { color: $text_dim; }
QLabel#Faint { color: $text_faint; }
QLabel#SectionLabel { color: $text_dim; font-size: $small; font-weight: 600; }
QLabel#CardTitle { color: $text; font-size: $h2; font-weight: 600; }
QLabel#Value { color: $text_dim; font-size: $small; }
QLabel#SearchPillText { color: $text_dim; }
QLabel#Badge { color: $accent; font-size: $small; font-weight: 600; }
QLabel#EmptyTitle { color: $text; font-size: $h1; font-weight: 600; }
QLabel#EmptyText { color: $text_dim; font-size: $h2; }
QLabel#FooterChapter { color: $text_dim; font-size: $small; font-weight: 500; }
QLabel#FooterHints { color: $text_dim; font-size: $small; }
QLabel#SearchHint { color: $text_dim; font-size: $small; }

QPushButton { background: transparent; border: none; color: $text; padding: $pad6 $pad10; border-radius: $r8; font-size: $btn; }
QPushButton:hover { background: $card_hover; }
QPushButton:pressed { background: $accent_soft; }
QPushButton:disabled { color: $text_faint; }
QPushButton#IconBtn { padding: $pad7; border-radius: $r8; background: transparent; }
QPushButton#IconBtn:hover { background: $card_hover; }
QPushButton#IconBtn:pressed { background: $accent_soft; }
QPushButton#IconBtn:checked { background: $accent_soft; }
QPushButton#PillBtn { background: $card; border: none; padding: $pad7 $pad14; border-radius: $r8; font-weight: 600; }
QPushButton#PillBtn:hover { background: $card_hover; }
QPushButton#PillBtn:pressed { background: $accent_soft; }
QPushButton#PillBtn:disabled { color: $text_faint; background: $card; }
QPushButton#CardBtn { background: $bg; border: none; padding: $pad7 $pad14; border-radius: $r8; font-weight: 600; }
QPushButton#CardBtn:hover { background: $card_hover; }
QPushButton#CardBtn:pressed { background: $accent_soft; }
QPushButton#CardBtn:disabled { color: $text_faint; background: $bg; }
QPushButton#AddressBtn { background: transparent; border: none; padding: $pad6 $pad10; border-radius: $r8; font-weight: 600; }
QPushButton#AddressBtn:hover { background: $card_hover; }
QPushButton#AddressBtn:pressed { background: $accent_soft; }
QPushButton#NavBtn { background: transparent; border: none; padding: $pad7 $pad10; border-radius: $r8; color: $text_dim; font-weight: 500; }
QPushButton#NavBtn:hover { background: $card; color: $text; }
QPushButton#NavBtn:pressed { background: $accent_soft; color: $text; }
QPushButton#NavBtn:disabled { color: $text_faint; }
QPushButton#AccentBtn { background: $accent; color: $accent_text; font-weight: 600; padding: $pad8 $pad16; border-radius: $r8; }
QPushButton#AccentBtn:hover { background: $accent_hover; }
QPushButton#LinkBtn { color: $accent; padding: $pad4 2px; text-align: left; background: transparent; }
QPushButton#LinkBtn:hover { background: transparent; color: $accent_hover; }
QPushButton#BookRow { text-align: left; padding: $pad7 $pad10; border-radius: $r8; color: $text; }
QPushButton#BookRow:hover { background: $card; }
QPushButton#BookRow:checked { background: $accent_soft; color: $accent; font-weight: 600; }
QPushButton#BookRow:disabled { color: $text_faint; }
QPushButton#SectionToggle { text-align: left; padding: $pad6 4px; border-radius: $r8; font-weight: 600; font-size: $body; }
QPushButton#SectionToggle:hover { background: $card; }
QPushButton#ChapterChip { background: transparent; border: none; border-radius: $r8; min-width: $chipw; max-width: $chipw; min-height: $chiph; max-height: $chiph; padding: 0px; font-size: $chipfont; color: $text_dim; }
QPushButton#ChapterChip:hover { background: $card; color: $text; }
QPushButton#ChapterChip[state="read"] { background: transparent; color: $accent; font-weight: 600; }
QPushButton#ChapterChip[state="read"]:hover { background: $accent_soft; }
QPushButton#ChapterChip[state="current"] { background: $accent; color: $accent_text; font-weight: 700; }
QPushButton#ChapterChip[state="current"]:hover { background: $accent_hover; color: $accent_text; }
QPushButton#SegBtn { background: transparent; border: none; border-radius: $r8; padding: $pad6 $pad10; color: $text_dim; }
QPushButton#SegBtn:hover { color: $text; background: $card_hover; }
QPushButton#SegBtn:checked { background: $accent_soft; color: $text; font-weight: 600; }
QPushButton#ThemeSwatch { background: transparent; border: none; border-radius: $r12; padding: 0px; }
QPushButton#IconPick { background: $card; border: 2px solid transparent; border-radius: $r10; padding: $pad4; }
QPushButton#IconPick:hover { border-color: $border; }
QPushButton#IconPick:checked { border-color: $accent; background: $accent_soft; }
QPushButton#FindRow { text-align: left; background: $accent_soft; border: none; border-radius: $r8; padding: $pad8 $pad12; color: $text; font-weight: 600; }
QPushButton#FindRow:hover { background: $accent; color: $accent_text; }
QPushButton#SearchPill { background: transparent; border: none; border-radius: $r8; padding: 0px; text-align: left; }
QPushButton#SearchPill:hover { background: $card_hover; }
QPushButton#SearchPill:pressed { background: $accent_soft; }
QPushButton#SearchPill:checked { background: $accent_soft; }
QPushButton#BookmarkRow { background: $card; border: none; border-radius: $r12; padding: $pad10; text-align: left; }
QPushButton#BookmarkRow:hover { background: $card_hover; }
QPushButton#DesignTile { background: transparent; border: none; padding: 0px; }

QLineEdit { background: $card; border: 1px solid transparent; border-radius: $r8; padding: $pad7 $pad10; color: $text; selection-background-color: $accent_soft; selection-color: $text; }
QLineEdit:focus { border-color: $accent; }
QLineEdit#BigInput { padding: $pad9 $pad12; font-size: $h2; border-radius: $r10; }
QLineEdit#BookSearchInput { padding: 0px $pad10; border-radius: $r8; min-height: $pillh; }
QComboBox { background: transparent; border: 1px solid transparent; border-radius: $r8; padding: $pad6 $pad28 $pad6 $pad10; color: $text; }
QComboBox:hover { background: $card_hover; }
QComboBox:focus { border-color: $accent; }
QComboBox::drop-down { border: none; width: $pad28; }
QComboBox::down-arrow { image: url($chevron); width: $arrow; height: $arrow; }
QComboBox QAbstractItemView { background: $card; border: 1px solid $border; border-radius: $r10; padding: 4px; outline: 0; }

QCheckBox { spacing: $pad8; color: $text; }
QCheckBox::indicator { width: $cb; height: $cb; border: 1px solid $border; border-radius: $r5; background: transparent; }
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url($check); }

QSlider { min-height: $sldh; }
QSlider::groove:horizontal { height: 4px; background: $card_hover; border-radius: 2px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: 2px; }
QSlider::add-page:horizontal { background: $card_hover; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; background: $accent; }
QSlider::handle:horizontal:hover { background: $accent_hover; }

QScrollBar:vertical { background: transparent; width: $sbw; margin: 2px 1px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: 3px; min-height: 36px; }
QScrollBar::handle:vertical:hover { background: $text_dim; }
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

QMenu { background: $card; border: 1px solid $border; border-radius: $r12; padding: 6px; }
QMenu::item { padding: $pad7 24px $pad7 12px; border-radius: 6px; color: $text; }
QMenu::item:selected { background: $accent_soft; }
QMenu::item:disabled { color: $text_faint; }
QMenu::separator { height: 1px; background: $line_soft; margin: 5px 8px; }
QMenu::icon { padding-left: 8px; }

QToolTip { background-color: $tooltip_bg; color: $text; border: 1px solid $tooltip_border; border-radius: $r8; padding: $pad7 $pad10; font-size: $small; }

QProgressBar#ReadProgress { background: $card; border: none; border-radius: 3px; min-height: 6px; max-height: 6px; }
QProgressBar#ReadProgress::chunk { background: $accent; border-radius: 3px; }

#FindPanel { background: $panel; border: 1px solid $border; border-radius: $r16; }
#SettingsPanel { background: $panel; border-left: 1px solid $border; }
#Toast { background: $card; border: 1px solid $border; border-radius: $r12; padding: $pad9 $pad16; }
#Toast QLabel { color: $text; }
QFrame#Card { background: $card; border: none; border-radius: $r12; }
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
QLabel#GroupLabel { color: $text_dim; font-size: $small; font-weight: 600; padding-left: 14px; }
QFrame#GroupCard { background: $page; border: 1px solid $border; border-radius: 12px; }
QLabel#ResultRef { color: $accent; font-size: $small; font-weight: 600; }
QLabel#ResultText { color: $text; }
QFrame#BookmarkRow { background: $card; border: none; border-radius: $r12; }
QFrame#BookmarkRow:hover { background: $card_hover; }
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
        # Цвет входит в имя файла: смена палитры не оставит старую иконку в кэше
        path: Path = cache / f"{name}-{pal.id}-{color.lstrip('#')}.png"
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
        "line_soft": _rgba(pal.text, 16 if pal.is_dark else 20),
        "body": px(13),
        "small": px(12),
        "btn": px(13),
        "h1": px(22),
        "h2": px(15),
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
        "r9": px(8),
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
