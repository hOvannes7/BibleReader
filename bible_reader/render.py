"""Сборка HTML главы для QTextBrowser.

QTextDocument понимает ограниченный CSS 2.1: размеры/цвета/фон/font-weight,
поэтому вся вёрстка — инлайновые стили и простые теги. Шрифт (семейство)
задаётся документу через defaultFont, а не в HTML, — так работает подстановка
системных шрифтов для армянского, греческого и китайского.

Каждый стих (а при подсветке — каждый его фрагмент) обёрнут в ссылку
`href="verse:N"`: так ChapterView надёжно узнаёт стих под курсором и по клику.
"""
from __future__ import annotations

import html
from dataclasses import dataclass, field
from typing import Any, Optional

from . import i18n
from .data import Verse
from .search import highlight_ranges
from .theme import Palette


def _esc(s: str) -> str:
    return html.escape(s, quote=False)


@dataclass
class RenderParams:
    book_title: str
    subtitle: str
    verses: list[Verse]
    palette: Palette
    strings: Any
    font_size: float  # эффективный размер текста Писания, px (с учётом масштаба)
    line_height: float = 1.75
    paragraph: bool = False
    show_numbers: bool = True
    show_zach: bool = True
    lang: str = "ru"
    rtl: bool = False
    focus_verse: Optional[int] = None
    selected_verses: set[int] = field(default_factory=set)
    highlight_terms: list[str] = field(default_factory=list)
    bookmarks: set[int] = field(default_factory=set)


def _anchor(seg: str, verse_no: int, style: str) -> str:
    if not seg:
        return ""
    return f'<a href="verse:{verse_no}" style="{style}">{_esc(seg)}</a>'


def _verse_anchor_html(
    text: str,
    verse_no: int,
    lang: str,
    terms: list[str],
    pal: Palette,
) -> str:
    """Текст стиха как последовательность ссылок-якорей (с подсветкой найденных слов).

    Выделение выбранных/фокусных стихов рисует ChapterView (скруглённые плашки
    под текстом), поэтому фонов здесь нет."""
    base = f"color:{pal.text}; text-decoration:none;"
    ranges = highlight_ranges(text, lang, terms) if terms else []
    if not ranges:
        return _anchor(text, verse_no, base)
    parts: list[str] = []
    pos = 0
    hl_style = (
        f"color:{pal.text}; text-decoration:none; background-color:{pal.highlight_bg};"
    )
    for a, b in ranges:
        if a > pos:
            parts.append(_anchor(text[pos:a], verse_no, base))
        parts.append(_anchor(text[a:b], verse_no, hl_style))
        pos = b
    if pos < len(text):
        parts.append(_anchor(text[pos:], verse_no, base))
    return "".join(parts)


def build_chapter_html(p: RenderParams) -> str:
    pal = p.palette
    size = round(p.font_size)
    num_size = max(10, round(size * 0.6))
    small = max(10, round(size * 0.5))
    h1 = round(size * 1.5)
    sub = max(11, round(size * 0.6))
    lh = max(120, round(p.line_height * 100))
    gap = max(8, round(size * 0.42))
    hdr_gap = max(10, round(size * 0.55))
    # direction="rtl" для арабского: блок-направление и выравнивание по правому краю
    d = ' dir="rtl"' if p.rtl else ""
    text_align = "right" if p.rtl else "left"

    out: list[str] = []
    out.append(
        f'<p{d} align="center" style="margin-top:4px; margin-bottom:2px; font-size:{h1}px; '
        f'line-height:125%; color:{pal.text};"><b>{_esc(p.book_title)}</b></p>'
    )
    out.append(
        f'<p{d} align="center" style="margin-top:0px; margin-bottom:6px; font-size:{sub}px; '
        f'color:{pal.text_dim};">{_esc(p.subtitle)}</p>'
    )
    out.append(
        f'<p{d} align="center" style="margin-top:0px; margin-bottom:{hdr_gap}px; '
        f'font-size:{sub}px; color:{pal.border};">—&nbsp;·&nbsp;—</p>'
    )

    def star_html(is_bm: bool) -> str:
        if not is_bm:
            return ""
        return f'<span style="font-size:{small}px; color:{pal.accent};">★</span>&nbsp;'

    if p.paragraph:
        out.append(
            f'<p{d} style="margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; '
            f'line-height:{lh}%; text-align:justify;">'
        )
        for v in p.verses:
            if not v.t:
                continue
            is_bm = v.n in p.bookmarks
            out.append(star_html(is_bm))
            if p.show_zach and v.zach:
                out.append(
                    f'<span style="font-size:{small}px; color:{pal.text_dim};">'
                    f'<b>{_esc(v.zach)}</b></span>&nbsp;'
                )
            if p.show_numbers:
                out.append(
                    f'<sup style="font-size:{num_size}px; color:{pal.verse_num};">'
                    f'<b>{v.n}</b></sup>&nbsp;'
                )
            out.append(_verse_anchor_html(v.t, v.n, p.lang, p.highlight_terms, pal))
            out.append("&nbsp; ")
        out.append("</p>")
    else:
        for v in p.verses:
            if not v.t:
                continue
            is_bm = v.n in p.bookmarks
            if p.show_zach and v.zach:
                label = i18n.fill(p.strings.zach_label, z=v.zach)
                out.append(
                    f'<p{d} style="margin-top:{max(4, gap - 4)}px; margin-bottom:{max(14, gap)}px; '
                    f'line-height:120%; font-size:{small}px; color:{pal.accent};">'
                    f"<b>{_esc(label)}</b></p>"
                )
            style = (
                f"margin-top:0px; margin-bottom:{gap}px; margin-left:0px; margin-right:0px; "
                f"line-height:{lh}%; text-align:{text_align};"
            )
            out.append(f'<p{d} style="{style}">')
            out.append(star_html(is_bm))
            if p.show_numbers:
                out.append(
                    f'<span style="font-size:{num_size}px; color:{pal.verse_num};">'
                    f"<b>{v.n}</b></span>&nbsp;&nbsp;"
                )
            out.append(_verse_anchor_html(v.t, v.n, p.lang, p.highlight_terms, pal))
            out.append("</p>")

    return "<html><body>" + "".join(out) + "</body></html>"


def build_message_html(title: str, text: str, palette: Palette, font_size: float = 20.0) -> str:
    """Пустое состояние: нет книги/главы или ошибка чтения."""
    h = round(font_size * 1.35)
    b = round(font_size * 0.72)
    return (
        "<html><body>"
        f'<p align="center" style="margin-top:70px; margin-bottom:8px; font-size:{h}px; '
        f'color:{palette.text};"><b>{_esc(title)}</b></p>'
        f'<p align="center" style="font-size:{b}px; color:{palette.text_dim};">{_esc(text)}</p>'
        "</body></html>"
    )
