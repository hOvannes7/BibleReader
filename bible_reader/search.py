"""Полнотекстовый поиск по стихам перевода и переход по ссылке
(«Ин 3:16», «1 Кор 13», «Gen 1:1»).

Индекс строится в фоновом потоке при первом открытии поиска (и при смене
перевода): для каждого стиха хранится нормализованная копия текста. Поиск —
подстрочный, по всем словам запроса сразу (порядок слов не важен); «ё» = «е»,
регистр и (для греческого) придыхания/ударения игнорируются.
"""
from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from . import canon
from .data import Library, sanitize_text, split_zach

MAX_SHOWN = 200  # сколько результатов показываем (остальное — «уточните запрос»)


# ───────────────────────────── нормализация ─────────────────────────────

def _push_norm(ch: str, lang: str, out: list[str], orig_map: Optional[list[int]], orig_idx: int) -> None:
    for lc in ch.lower():
        if lang == "el":
            for d in unicodedata.normalize("NFD", lc):
                if unicodedata.combining(d):
                    continue
                out.append("σ" if d == "ς" else d)
                if orig_map is not None:
                    orig_map.append(orig_idx)
        elif lang == "ru":
            out.append("е" if lc == "ё" else lc)
            if orig_map is not None:
                orig_map.append(orig_idx)
        elif lang == "ar":
            # арабский: снимаем огласовки (харакат), татвиль; أ/إ/آ→ا, ى→ي, ة→ه
            for d in unicodedata.normalize("NFD", lc):
                if unicodedata.combining(d) or d == "\u0640":
                    continue
                if d == "ٱ":
                    d = "ا"
                elif d == "ى":
                    d = "ي"
                elif d == "ة":
                    d = "ه"
                out.append(d)
                if orig_map is not None:
                    orig_map.append(orig_idx)
        else:
            out.append(lc)
            if orig_map is not None:
                orig_map.append(orig_idx)


def norm(text: str, lang: str) -> str:
    out: list[str] = []
    for ch in text:
        _push_norm(ch, lang, out, None, 0)
    return "".join(out)


def norm_with_map(text: str, lang: str) -> tuple[list[str], list[int]]:
    """Нормализованные символы + индекс исходного символа для каждого."""
    chars: list[str] = []
    orig_map: list[int] = []
    for i, ch in enumerate(text):
        _push_norm(ch, lang, chars, orig_map, i)
    return chars, orig_map


def terms(query: str, lang: str) -> list[str]:
    """Слова запроса. Текст в кавычках — одна «фраза»."""
    out: list[str] = []
    cur: list[str] = []
    in_quote = False
    for c in query:
        if c in "\"«»“”":
            if "".join(cur).strip():
                out.append(norm("".join(cur).strip(), lang))
            cur.clear()
            in_quote = not in_quote
        elif c.isspace() and not in_quote:
            if cur:
                out.append(norm("".join(cur), lang))
                cur.clear()
        else:
            cur.append(c)
    if "".join(cur).strip():
        out.append(norm("".join(cur).strip(), lang))
    return [t for t in out if t]


def highlight_mask(text: str, lang: str, term_list: list[str]) -> list[bool]:
    """Какие символы исходного текста нужно подсветить для данных слов."""
    n = len(text)
    mask = [False] * n
    chars, orig_map = norm_with_map(text, lang)
    for t in term_list:
        if not t or len(t) > len(chars):
            continue
        tlist = list(t)
        tl = len(tlist)
        i = 0
        while i + tl <= len(chars):
            if chars[i:i + tl] == tlist:
                for k in range(i, i + tl):
                    orig = orig_map[k]
                    if 0 <= orig < n:
                        mask[orig] = True
                i += tl
            else:
                i += 1
    return mask


def highlight_ranges(text: str, lang: str, term_list: list[str]) -> list[tuple[int, int]]:
    """Диапазоны (start, end) в исходных символах для подсветки совпадений."""
    mask = highlight_mask(text, lang, term_list)
    ranges: list[tuple[int, int]] = []
    start: Optional[int] = None
    for i, flag in enumerate(mask):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            ranges.append((start, i))
            start = None
    if start is not None:
        ranges.append((start, len(text)))
    return ranges


# ───────────────────────────── индекс ─────────────────────────────

@dataclass(slots=True)
class Entry:
    book: int
    chapter: int
    verse: int
    text: str
    norm: str


@dataclass(slots=True)
class Index:
    translation: str
    lang: str
    entries: list[Entry] = field(default_factory=list)


def build_index(
    library: Library,
    translation_id: str,
    progress: Optional[Callable[[int, int], None]] = None,
    cancelled: Optional[Callable[[], bool]] = None,
) -> Index:
    """Строит индекс по всем каноническим книгам перевода (читает JSON с диска)."""
    lang = library.language(translation_id)
    entries: list[Entry] = []
    jobs = list(enumerate(canon.BOOKS))
    total = sum(library.chapter_total(translation_id, i) for i, _ in jobs) or 1
    done = 0
    for book_idx, b in jobs:
        for ch in range(1, library.chapter_total(translation_id, book_idx) + 1):
            done += 1
            if cancelled is not None and cancelled():
                return Index(translation=translation_id, lang=lang, entries=entries)
            if progress is not None and ch == 1:
                progress(done, total)
            path = library.chapter_path(translation_id, b.id, ch)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
            except (OSError, ValueError):
                continue
            items = raw.get("verses") if isinstance(raw, dict) else None
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                try:
                    n = int(item.get("n", 0))
                except (TypeError, ValueError):
                    n = 0
                raw_text = item.get("t") or ""
                if not isinstance(raw_text, str):
                    continue
                _, rest = split_zach(raw_text)
                text = sanitize_text(rest, lang)
                if not text:
                    continue
                entries.append(
                    Entry(
                        book=book_idx,
                        chapter=ch,
                        verse=n,
                        text=text,
                        norm=norm(text, lang),
                    )
                )
    return Index(translation=translation_id, lang=lang, entries=entries)


# ───────────────────────────── переход по ссылке ─────────────────────────────

@dataclass(frozen=True)
class Reference:
    book: int
    chapter: int
    verse: Optional[int] = None


def _compact(s: str) -> str:
    """Буквы/цифры в нижнем регистре без диакритики — для сравнения названий."""
    folded = unicodedata.normalize("NFKD", s.casefold())
    out = []
    for ch in folded:
        if unicodedata.combining(ch) or ch == "\u0640":
            continue
        if ch == "ٱ":
            ch = "ا"
        elif ch == "ى":
            ch = "ي"
        elif ch == "ة":
            ch = "ه"
        if ch.isalnum():
            out.append(ch)
    return "".join(out)


_AR_ORDINALS = (
    ("الأولى", "١", "1"),
    ("الأول", "١", "1"),
    ("الثانية", "٢", "2"),
    ("الثاني", "٢", "2"),
    ("الثالثة", "٣", "3"),
    ("الثالث", "٣", "3"),
)

# Популярные краткие арабские названия и варианты написания.
_AR_EXTRA: dict[str, tuple[str, ...]] = {
    "Ps": ("مزمور", "زبور"),
    "Song": ("النشيد", "نشيد"),
    "Act": ("أعمال",),
    "Apok": ("رؤيا", "سفر الرؤيا"),
    "Sir": ("يشوع بن سيراخ", "ابن سيراخ"),
    "Solom": ("حكمة سليمان",),
    "Est": ("استير",),
    "Is": ("اشعياء",),
    "Jer": ("ارميا",),
    "Zah": ("زكرياء",),
    "Mt": ("انجيل متى", "إنجيل متى"),
    "Mk": ("انجيل مرقس", "إنجيل مرقس"),
    "Lk": ("انجيل لوقا", "إنجيل لوقا"),
    "Jn": ("انجيل يوحنا", "إنجيل يوحنا"),
}


def _ar_variants(book_id: str, name: str) -> list[str]:
    """Варианты арабского названия: без «ال», с цифрами вместо порядковых, 1/١."""
    if not name:
        return []
    out: list[str] = [name]
    if name.startswith("ال"):
        out.append(name[2:])
    for word, ar_digit, lat_digit in _AR_ORDINALS:
        if word in name:
            replaced = name.replace(word, ar_digit)
            base = replaced.replace(ar_digit, "").strip()
            out.extend([replaced, f"{ar_digit} {base}", f"{ar_digit}{base}"])
            replaced1 = replaced.replace(ar_digit, lat_digit)
            out.extend([replaced1, f"{lat_digit} {base}", f"{lat_digit}{base}"])
            break
    out.extend(_AR_EXTRA.get(book_id, ()))
    return out


def _book_names(book: canon.Book) -> list[str]:
    names: list[str] = [book.ru, book.en, book.el, book.am, book.zh, book.ar, book.id]
    names.extend(book.alt_ru)
    names.extend(book.abbr_ru)
    names.extend(_ar_variants(book.id, book.ar))
    out: list[str] = []
    for n in names:
        c = _compact(n)
        if c and c not in out:
            out.append(c)
    return out


_COMPACT_NAMES: list[tuple[int, list[str]]] = []
for _idx, _b in enumerate(canon.BOOKS):
    _COMPACT_NAMES.append((_idx, _book_names(_b)))


def _find_book(name_c: str) -> Optional[int]:
    if len(name_c) < 2:
        return None
    exact: Optional[int] = None
    prefix: Optional[int] = None
    for idx, names in _COMPACT_NAMES:
        if name_c in names:
            if exact is None:
                exact = idx
        elif prefix is None and any(n.startswith(name_c) for n in names):
            prefix = idx
    return exact if exact is not None else prefix


_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def parse_reference(
    query: str, max_ch_fn: Optional[Callable[[int], int]] = None
) -> Optional[Reference]:
    """Разбирает «Иоанна 3:16», «Ин 3», «1 Кор 13.4», «Gen 1 1», «يوحنا ٣:١٦»."""
    q = query.translate(_DIGITS).strip()
    if not q:
        return None
    chars = list(q)
    i = len(chars)
    nums: list[int] = []
    end = len(chars)
    while True:
        while i > 0 and chars[i - 1] in " :.,\u00a0":
            i -= 1
        digits_end = i
        while i > 0 and "0" <= chars[i - 1] <= "9":
            i -= 1
        if i == digits_end:
            break
        if len(nums) == 2:
            break
        s = "".join(chars[i:digits_end])
        try:
            n = int(s)
        except ValueError:
            return None
        nums.append(n)
        end = i
    nums.reverse()
    if not nums:
        return None
    name_part = q[:end].strip()
    name_c = _compact(name_part)
    if not name_c:
        return None
    if name_c.isdigit():
        return None
    book = _find_book(name_c)
    if book is None:
        return None
    max_ch = max_ch_fn(book) if max_ch_fn is not None else canon.BOOKS[book].chapters
    chapter = nums[0]
    if chapter <= 0 or chapter > max_ch:
        return None
    verse = nums[1] if len(nums) > 1 and nums[1] > 0 else None
    return Reference(book=book, chapter=chapter, verse=verse)


def format_ref(book_idx: int, chapter: int, verse: Optional[int], lang_code: str) -> str:
    """«Ин 3:16» / «Бытие 1» на языке текста."""
    name = canon.BOOKS[book_idx].name(lang_code) if 0 <= book_idx < len(canon.BOOKS) else "?"
    if verse:
        return f"{name} {chapter}:{verse}"
    return f"{name} {chapter}"


def format_verse_refs(book_idx: int, chapter: int, verses: list[int], lang_code: str) -> str:
    """«От Иоанна 3:16–18», «От Иоанна 3:16, 18» — ссылка на несколько стихов одной главы."""
    name = canon.BOOKS[book_idx].name(lang_code) if 0 <= book_idx < len(canon.BOOKS) else "?"
    vs = sorted({int(v) for v in verses if int(v) > 0})
    if not vs:
        return f"{name} {chapter}"
    groups: list[tuple[int, int]] = []
    start = prev = vs[0]
    for v in vs[1:]:
        if v == prev + 1:
            prev = v
        else:
            groups.append((start, prev))
            start = prev = v
    groups.append((start, prev))
    parts: list[str] = []
    for a, b in groups:
        if a == b:
            parts.append(str(a))
        elif b == a + 1:
            parts.append(f"{a}, {b}")
        else:
            parts.append(f"{a}–{b}")
    return f"{name} {chapter}:{', '.join(parts)}"
