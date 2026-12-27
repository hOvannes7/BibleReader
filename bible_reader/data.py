"""Доступ к локальному хранилищу переводов (data/translations/...).

Формат открытый: JSON-файлы глав и манифесты. Чтение устойчиво к старым
данным: пометка зачала может лежать как в поле «zach», так и в начале текста.
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from . import canon
from . import i18n

# Порядок переводов в интерфейсе.
_TRANSLATION_ORDER = ("ru", "am", "el", "en", "zh", "ar")

# Имена переводов на случай, если манифеста нет.
_BUILTIN_NAMES = {
    "ru": "Русский (Синодальный)",
    "am": "Армянский (Arm)",
    "el": "Греческий (LXX, Rahlfs / NT Byz)",
    "en": "Английский (NKJV / WEBU, второканон)",
    "zh": "Китайский (和合本)",
    "ar": "Арабский (GNADC 25)",
}

_REF_PREFIX_RE = re.compile(r"^\d{1,3}:\d{1,3}\s*")
_INVISIBLE = "\u00ad\u200b\u2060\ufeff"


@dataclass(slots=True)
class Verse:
    n: int
    t: str
    zach: Optional[str] = None


@dataclass(slots=True)
class Chapter:
    verses: list[Verse] = field(default_factory=list)


@dataclass(slots=True)
class Translation:
    id: str
    name: str
    language: str
    count_chapters: Callable[[], int]
    chapters_expected: int
    source: str = ""
    direction: str = "ltr"

    @property
    def chapters_downloaded(self) -> int:
        """Считается при первом обращении, чтобы не обходить все переводы на старте."""
        return self.count_chapters()


class ChapterError(Exception):
    """Ошибка чтения главы. `key` — ключ строки в i18n, `detail` — подстановка {e}."""

    def __init__(self, key: str, detail: str = ""):
        super().__init__(detail)
        self.key = key
        self.detail = detail


# ───────────────────────────── чистка текста ─────────────────────────────

def split_zach(text: str) -> tuple[Optional[str], str]:
    """Отделяет пометку зачала от текста стиха.

    На azbyka зачало стоит в начале стиха: «[Зач. 1.] В начале было Слово…».
    Возвращает (номер зачала, чистый текст).
    """
    trimmed = text.lstrip()
    if not (trimmed.startswith("[Зач") or trimmed.startswith("[Зaч")):
        return None, text
    close = trimmed.find("]")
    if close < 0:
        return None, text
    inner = trimmed[:close]
    num = "".join(ch for ch in inner if "0" <= ch <= "9")
    rest = trimmed[close + 1:].lstrip()
    if num:
        return num, rest
    return None, rest


def sanitize_text(text: str, lang: str) -> str:
    """Убирает артефакты источника, не относящиеся к тексту Писания:
    мягкие переносы и невидимые символы; в китайских псалмах — ведущую
    справочную пометку вида «18:1»."""
    cleaned = "".join(ch for ch in text if ch not in _INVISIBLE)
    if lang in ("zh", "chn"):
        cleaned = _REF_PREFIX_RE.sub("", cleaned, count=1)
    return cleaned.strip()


# ───────────────────────────── поиск корня данных ─────────────────────────────

def find_data_root() -> Path:
    """Ищем папку данных с подпапкой translations: env → рядом с проектом →
    рядом с exe → текущая папка."""
    candidates: list[Path] = []

    for env_name in ("BIBLE_READER_DATA", "BIBLE_DATA"):
        val = os.environ.get(env_name)
        if val:
            candidates.append(Path(val))

    # рядом с пакетом: <проект>/data
    candidates.append(Path(__file__).resolve().parent.parent / "data")

    # рядом с исполняемым файлом (или скриптом), до четырёх уровней вверх
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(sys.argv[0]).resolve().parent if sys.argv and sys.argv[0] else Path.cwd()
    d = base
    for _ in range(4):
        candidates.append(d / "data")
        if d.parent == d:
            break
        d = d.parent

    candidates.append(Path.cwd() / "data")

    for c in candidates:
        try:
            if (c / "translations").is_dir():
                return c
        except OSError:
            continue
    return candidates[1]


# ───────────────────────────── библиотека ─────────────────────────────

class Library:
    def __init__(self, data_root: Optional[Path] = None):
        self.data_root: Path = Path(data_root) if data_root else find_data_root()
        self.translations: list[Translation] = []
        self._avail: dict[tuple[str, str], list[int]] = {}
        self._chapter_cache: OrderedDict[tuple[str, str, int], Chapter] = OrderedDict()
        self._chapter_errors: dict[tuple[str, str, int], ChapterError] = {}
        self._totals: dict[str, int] = {}
        self.reload()

    # ── служебное ──
    def reload(self) -> None:
        self._avail.clear()
        self._chapter_cache.clear()
        self._chapter_errors.clear()
        self._totals.clear()
        self.translations = self._load_translations()

    @property
    def translations_dir(self) -> Path:
        return self.data_root / "translations"

    def _load_translations(self) -> list[Translation]:
        ids: list[str] = []
        tdir = self.translations_dir
        if tdir.is_dir():
            for p in sorted(tdir.iterdir()):
                if p.is_dir() and (p / "manifest.json").exists():
                    ids.append(p.name)
        for tid in _BUILTIN_NAMES:
            if tid not in ids and (tdir / tid / "manifest.json").exists():
                ids.append(tid)
        if not ids and not tdir.is_dir():
            # данных нет вовсе — показываем встроенный список, чтобы интерфейс не падал
            ids = list(_BUILTIN_NAMES)

        out: list[Translation] = []
        for tid in ids:
            manifest = self._read_manifest(tid)
            name = manifest.get("name") or _BUILTIN_NAMES.get(tid, tid)
            language = manifest.get("language") or _BUILTIN_NAMES_LANG.get(tid, tid)
            source = manifest.get("source") or ""
            direction = manifest.get("direction") or "ltr"
            out.append(
                Translation(
                    id=tid,
                    name=name,
                    language=language,
                    count_chapters=lambda tid=tid: self.total_chapters(tid),
                    chapters_expected=canon.TOTAL_CANON_CHAPTERS,
                    source=source,
                    direction=direction,
                )
            )
        out.sort(key=lambda t: _TRANSLATION_ORDER.index(t.id) if t.id in _TRANSLATION_ORDER else 99)
        return out

    def _read_manifest(self, tid: str) -> dict:
        path = self.translations_dir / tid / "manifest.json"
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    # ── переводы ──
    def translation(self, tid: str) -> Optional[Translation]:
        for t in self.translations:
            if t.id == tid:
                return t
        return None

    def language(self, tid: str) -> str:
        t = self.translation(tid)
        return t.language if t else "ru"

    def tlang(self, tid: str) -> str:
        """Язык интерфейса/канона для текста перевода (ru, am, el, en, zh)."""
        return i18n.from_code(self.language(tid)) or "ru"

    def translation_name_ui(self, lang: str, tid: str) -> str:
        return i18n.translation_name(lang, tid)

    # ── доступность глав ──
    def available(self, tid: str, book_id: str) -> list[int]:
        key = (tid, book_id)
        if key in self._avail:
            return self._avail[key]
        d = self.translations_dir / tid / "books" / book_id
        out: list[int] = []
        try:
            # os.scandir заметно быстрее Path.iterdir + is_file/suffix/stem:
            # при старте сканируется ~460 каталогов книг по всем переводам.
            with os.scandir(d) as entries:
                for entry in entries:
                    name = entry.name
                    if name.endswith(".json"):
                        stem = name[:-5]
                        if stem.isdigit() and entry.is_file():
                            out.append(int(stem))
            out.sort()
        except OSError:
            out = []
        self._avail[key] = out
        return out

    def has_book(self, tid: str, book_id: str) -> bool:
        return bool(self.available(tid, book_id))

    def total_chapters(self, tid: str) -> int:
        if tid not in self._totals:
            self._totals[tid] = sum(len(self.available(tid, b.id)) for b in canon.BOOKS)
        return self._totals[tid]

    def chapter_total(self, tid: str, book_idx: int) -> int:
        """Сколько глав у книги в переводе.

        Обычно совпадает с каноном, но если в переводе глав больше (у арабского
        Иоиля их 4 против 3 в каноне) — берём максимум из загруженного."""
        if not (0 <= book_idx < len(canon.BOOKS)):
            return 0
        b = canon.BOOKS[book_idx]
        avail = self.available(tid, b.id)
        return max(b.chapters, avail[-1] if avail else 0)

    def chapter_path(self, tid: str, book_id: str, chapter_no: int) -> Path:
        return self.translations_dir / tid / "books" / book_id / f"{chapter_no}.json"

    # ── чтение глав ──
    def chapter(self, tid: str, book_id: str, chapter_no: int) -> Chapter:
        key = (tid, book_id, chapter_no)
        cached = self._chapter_cache.get(key)
        if cached is not None:
            self._chapter_cache.move_to_end(key)
            return cached
        err = self._chapter_errors.get(key)
        if err is not None:
            raise err
        try:
            ch = self._read_chapter_file(tid, book_id, chapter_no)
        except ChapterError as e:
            self._chapter_errors[key] = e
            raise
        self._chapter_cache[key] = ch
        if len(self._chapter_cache) > 24:
            self._chapter_cache.popitem(last=False)
        return ch

    def _read_chapter_file(self, tid: str, book_id: str, chapter_no: int) -> Chapter:
        path = self.chapter_path(tid, book_id, chapter_no)
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except FileNotFoundError:
            raise ChapterError("chapter_not_downloaded")
        except json.JSONDecodeError as e:
            raise ChapterError("chapter_bad_json", str(e))
        except OSError as e:
            raise ChapterError("chapter_read_error", str(e))

        lang = self.language(tid)
        verses: list[Verse] = []
        items = raw.get("verses") if isinstance(raw, dict) else None
        if isinstance(items, list):
            for item in items:
                if not isinstance(item, dict):
                    continue
                n = item.get("n", 0)
                try:
                    n = int(n)
                except (TypeError, ValueError):
                    n = 0
                raw_text = item.get("t") or ""
                if not isinstance(raw_text, str):
                    raw_text = str(raw_text)
                field_zach = item.get("zach")
                if not isinstance(field_zach, str) or not field_zach:
                    field_zach = None
                text_zach, clean = split_zach(raw_text)
                clean = sanitize_text(clean, lang)
                verses.append(Verse(n=n, t=clean, zach=field_zach or text_zach))
        return Chapter(verses=verses)

    # ── навигация ──
    def next_chapter(self, tid: str, book_idx: int, chapter_no: int) -> Optional[tuple[int, int]]:
        books = canon.BOOKS
        if not (0 <= book_idx < len(books)):
            return None
        if chapter_no < self.chapter_total(tid, book_idx):
            return (book_idx, chapter_no + 1)
        for i in range(book_idx + 1, len(books)):
            b = books[i]
            if b.chapters > 0:
                return (i, 1)
        return None

    def prev_chapter(self, tid: str, book_idx: int, chapter_no: int) -> Optional[tuple[int, int]]:
        books = canon.BOOKS
        if not (0 <= book_idx < len(books)):
            return None
        if chapter_no > 1:
            return (book_idx, chapter_no - 1)
        if book_idx > 0:
            return (book_idx - 1, max(1, self.chapter_total(tid, book_idx - 1)))
        return None

    def chapter_absent_reason(self, tid: str, book_idx: int) -> bool:
        """True, если книги вообще нет в переводе (для серых строк сайдбара)."""
        if not (0 <= book_idx < len(canon.BOOKS)):
            return True
        return not self.has_book(tid, canon.BOOKS[book_idx].id)


_BUILTIN_NAMES_LANG = {"ru": "ru", "am": "hy", "el": "el", "en": "en", "zh": "zh", "ar": "ar"}


def book_title(book_idx: int, lang_code: str) -> str:
    if 0 <= book_idx < len(canon.BOOKS):
        return canon.BOOKS[book_idx].name(lang_code)
    return "?"
