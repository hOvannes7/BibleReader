#!/usr/bin/env python3
"""Загрузчик второканонических книг WEBU (eBible.org) в английский перевод en.

Скачивает engwebu_usfm.zip (общественное достояние), разбирает USFM и кладёт
только 11 второканонических книг (169 глав) в data/translations/en/books/<BookId>/<chapter>.json.
Канонические 66 книг en (NKJV) не затрагиваются — в названии перевода указано,
что второканон взят из WEBU.

В WEBU Послание Иеремии — 6-я глава Варуха, поэтому BAR 1–5 уходит в Bar,
а BAR 6 — в pJer/1.json.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bible_reader import canon  # noqa: E402

TRANSLATION_ID = "en"
SOURCE_URL = "https://ebible.org/Scriptures/engwebu_usfm.zip"
USER_AGENT = "BibleReaderWEBUFetcher/1.0 (public-domain deuterocanon import)"

# USFM ID в архиве engwebu → внутренний код книги проекта (только второканон).
USFM_TO_LOCAL: dict[str, str] = {
    "1ES": "2Ezr", "TOB": "Tov", "JDT": "Judf", "1MA": "1Mac", "2MA": "2Mac",
    "3MA": "3Mac", "2ES": "3Ezr", "WIS": "Solom", "SIR": "Sir", "BAR": "Bar",
}

DEUTERO_LOCAL: tuple[str, ...] = (
    "2Ezr", "Tov", "Judf", "1Mac", "2Mac", "3Mac", "3Ezr", "Solom", "Sir", "Bar", "pJer",
)

EXPECTED_CHAPTERS: dict[str, int] = {
    b.id: b.chapters for b in canon.BOOKS if b.id in DEUTERO_LOCAL
}


def download_zip(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            if response.status != 200:
                raise RuntimeError(f"Download failed: HTTP {response.status}")
            data = response.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(
            "Не удалось скачать архив. Проверьте интернет или укажите локальный файл "
            f"через --archive. URL: {url}\nПодробности: {exc}"
        ) from exc
    if not data.startswith(b"PK\x03\x04"):
        raise RuntimeError("По URL пришёл не ZIP-архив.")
    return data


def remove_usfm_notes(text: str) -> str:
    """Сноски, параллельные места и подписи к рисункам — не текст стиха."""
    for marker in ("f", "x", "fe", "fig"):
        text = re.sub(rf"\\{marker}\b.*?\\{marker}\*", " ", text, flags=re.DOTALL)
    return text


def clean_verse_text(raw: str) -> str:
    text = remove_usfm_notes(raw)

    # Заголовки разделов между стихами не входят в текст стиха.
    text = re.sub(r"\\s[1-4]?\s+.*$", " ", text, flags=re.DOTALL)

    # \w слово|strong="..."\w* (и вложенные \+w ... \+w*) — оставляем слово.
    def unwrap_word(match: re.Match[str]) -> str:
        return match.group(1).split("|", 1)[0]

    text = re.sub(r"\\\+?w\s+(.*?)\\\+?w\*", unwrap_word, text, flags=re.DOTALL)

    # Альтернативные номера глав/стихов — метаданные.
    text = re.sub(
        r"\\(?:ca|cp|va|vp)\s+.*?\\(?:ca|cp|va|vp)\*",
        " ",
        text,
        flags=re.DOTALL,
    )
    text = re.sub(r'\|(?:[A-Za-z0-9_-]+)="[^"]*"', "", text)
    text = re.sub(r"\\\+?[A-Za-z0-9]+\*?", " ", text)
    text = text.replace("\\*", " ")
    text = text.replace("~", " ")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


VERSE_MARK_RE = re.compile(r"\\v\s+(\d+[a-z]?)(?:-(\d+[a-z]?))?\b", re.IGNORECASE)


def parse_usfm_book(raw: str, usfm_id: str) -> Dict[int, List[dict]]:
    chapter_marks = list(re.finditer(r"\\c\s+(\d+)\b", raw))
    if not chapter_marks:
        raise ValueError(f"{usfm_id}: не найдены маркеры глав (\\c)")

    chapters: Dict[int, List[dict]] = {}
    for index, mark in enumerate(chapter_marks):
        chapter_no = int(mark.group(1))
        if chapter_no == 0:
            continue
        body = raw[mark.end(): chapter_marks[index + 1].start() if index + 1 < len(chapter_marks) else len(raw)]

        verse_marks = list(VERSE_MARK_RE.finditer(body))
        if not verse_marks:
            raise ValueError(f"{usfm_id} {chapter_no}: не найдены маркеры стихов (\\v)")

        verses: List[dict] = []
        by_number: Dict[int, dict] = {}
        for verse_index, verse_mark in enumerate(verse_marks):
            start_token = verse_mark.group(1)
            verse_no = int(re.match(r"\d+", start_token).group(0))
            verse_end = verse_marks[verse_index + 1].start() if verse_index + 1 < len(verse_marks) else len(body)
            verse_text = clean_verse_text(body[verse_mark.end():verse_end])
            if not verse_text:
                # Пропущенные стихи (например, SIR 11:15–16 «omitted by the best
                # authorities») держат в USFM только сноску — их честно пропускаем.
                continue

            if verse_no in by_number:
                # Редкие метки a/b склеиваются в один номер стиха.
                by_number[verse_no]["t"] += " " + verse_text
            else:
                item = {"n": verse_no, "t": verse_text}
                by_number[verse_no] = item
                verses.append(item)

        verses.sort(key=lambda item: item["n"])
        if not verses:
            raise ValueError(f"{usfm_id} {chapter_no}: все стихи пустые")
        if chapter_no in chapters:
            raise ValueError(f"{usfm_id}: глава {chapter_no} встречается дважды")
        chapters[chapter_no] = verses

    return chapters


def read_books(archive_bytes: bytes) -> Dict[str, Dict[int, List[dict]]]:
    found: Dict[str, Dict[int, List[dict]]] = {}
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        for name in archive.namelist():
            if not name.lower().endswith((".usfm", ".sfm")):
                continue
            raw = archive.read(name).decode("utf-8-sig", errors="replace")
            id_match = re.search(r"(?m)^\\id\s+([A-Z0-9]{3})\b", raw)
            if not id_match:
                continue
            usfm_id = id_match.group(1).upper()
            if usfm_id not in USFM_TO_LOCAL:
                continue
            if usfm_id in found:
                raise RuntimeError(f"В архиве дважды встречается {usfm_id}")
            found[usfm_id] = parse_usfm_book(raw, usfm_id)

    missing = sorted(set(USFM_TO_LOCAL) - set(found))
    if missing:
        raise RuntimeError("В архиве не хватает книг: " + ", ".join(missing))
    return found


def build_output(books: Dict[str, Dict[int, List[dict]]]) -> Dict[Tuple[str, int], dict]:
    output: Dict[Tuple[str, int], dict] = {}

    for usfm_id, local_id in USFM_TO_LOCAL.items():
        chapters = books[usfm_id]
        want = set(range(1, EXPECTED_CHAPTERS[local_id] + 1))
        if usfm_id == "BAR":
            want = set(range(1, 7))  # 1–5 → Bar, 6 → pJer
        got = set(chapters)
        if got != want:
            raise RuntimeError(
                f"{usfm_id} ({local_id}): не совпало число глав; "
                f"нет={sorted(want - got)}, лишние={sorted(got - want)}"
            )

        for chapter_no, verses in chapters.items():
            if usfm_id == "BAR" and chapter_no == 6:
                continue
            output[(local_id, chapter_no)] = {
                "book": local_id,
                "chapter": chapter_no,
                "verses": verses,
            }

    baruch = books["BAR"]
    if 6 not in baruch:
        raise RuntimeError("BAR 6 (Послание Иеремии) не найден в архиве")
    output[("pJer", 1)] = {"book": "pJer", "chapter": 1, "verses": baruch[6]}

    # Полная сверка: ровно 11 второканонических книг и каноническое число глав.
    by_book: Dict[str, List[int]] = {}
    for book_id, chapter_no in output:
        by_book.setdefault(book_id, []).append(chapter_no)
    for book_id in DEUTERO_LOCAL:
        got = sorted(by_book.get(book_id, []))
        if got != list(range(1, EXPECTED_CHAPTERS[book_id] + 1)):
            raise RuntimeError(f"После сборки у книги {book_id} не тот набор глав: {got}")
    return output


def validate_output(output: Dict[Tuple[str, int], dict]) -> None:
    problems: list[str] = []
    for (book_id, chapter_no), payload in output.items():
        verses = payload["verses"]
        prev = 0
        for v in verses:
            n, t = v["n"], v["t"]
            if n <= prev:
                problems.append(f"{book_id} {chapter_no}: номера стихов не по порядку ({prev} → {n})")
            prev = n
            if not t:
                problems.append(f"{book_id} {chapter_no}:{n}: пустой текст")
            if "\\" in t or "|strong" in t or "\\f" in t:
                problems.append(f"{book_id} {chapter_no}:{n}: осталась USFM-разметка: {t[:80]!r}")
            if "  " in t or "\n" in t:
                problems.append(f"{book_id} {chapter_no}:{n}: лишние пробелы/переводы строк")
    if problems:
        raise RuntimeError("Проблемы в результате:\n" + "\n".join(problems[:30]))


def manifest_dict() -> dict:
    return {
        "schema": 1,
        "id": TRANSLATION_ID,
        "name": "Английский (NKJV / WEBU, второканон)",
        "language": "en",
        "site_code": "a",
        "direction": "ltr",
        "source": "https://azbyka.ru/biblia/?a",
        "ot_code": "a",
        "nt_code": "a",
        "extra": {
            "deuterocanon_source": "https://ebible.org/engwebu/",
            "deuterocanon_books": 11,
            "deuterocanon_edition": "World English Bible Updated with Deuterocanon (WEBU)",
            "deuterocanon_license": "Public Domain",
            "deuterocanon_archive": SOURCE_URL,
            "note": "66 канонических книг — NKJV; второканон (169 глав) — WEBU, Bar 6 → pJer.",
        },
    }


def update_manifest(root: Path) -> None:
    tdir = root / "data" / "translations" / TRANSLATION_ID
    path = tdir / "manifest.json"
    manifest: dict = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                manifest = loaded
        except (OSError, ValueError):
            manifest = {}
    base = manifest_dict()
    for key, value in base.items():
        if key != "extra":
            manifest.setdefault(key, value)
    extra = manifest.get("extra")
    if not isinstance(extra, dict):
        extra = {}
        manifest["extra"] = extra
    extra.update(base["extra"])
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def update_index(root: Path) -> None:
    idx_path = root / "data" / "translations" / "index.json"
    if not idx_path.exists():
        return
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    en_books = root / "data" / "translations" / TRANSLATION_ID / "books"

    total = 0
    for b in idx.get("books", []):
        bid = b.get("id")
        if not bid:
            continue
        d = en_books / bid
        chs: list[int] = []
        if d.is_dir():
            chs = sorted(int(p.stem) for p in d.iterdir() if p.is_file() and p.suffix == ".json" and p.stem.isdigit())
        avail = b.setdefault("available", {})
        if chs:
            avail[TRANSLATION_ID] = chs
            total += len(chs)
        else:
            avail.pop(TRANSLATION_ID, None)

    for t in idx.get("translations", []):
        if t.get("id") == TRANSLATION_ID:
            t["chapters_downloaded"] = total
            t["has_text"] = total > 0

    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Скачать второканон WEBU с eBible.org и добавить его в data/translations/en."
    )
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="корень проекта с data/ (по умолчанию — корень репозитория)")
    parser.add_argument("--archive", type=Path, help="уже скачанный engwebu_usfm.zip")
    parser.add_argument("--overwrite", action="store_true", help="перезаписать существующие главы второканона")
    parser.add_argument("--no-index", action="store_true", help="не трогать data/translations/index.json")
    args = parser.parse_args()

    root = args.root.resolve()
    try:
        if args.archive:
            archive_bytes = args.archive.read_bytes()
            if not archive_bytes.startswith(b"PK\x03\x04"):
                raise RuntimeError(f"Это не ZIP-архив: {args.archive}")
        else:
            print(f"Скачиваю WEBU USFM с {SOURCE_URL}")
            archive_bytes = download_zip(SOURCE_URL)

        books = read_books(archive_bytes)
        output = build_output(books)
        validate_output(output)

        books_dir = root / "data" / "translations" / TRANSLATION_ID / "books"
        written = skipped = 0
        for (book_id, chapter_no), payload in sorted(output.items()):
            if book_id not in DEUTERO_LOCAL:
                raise RuntimeError(f"Неожиданная книга {book_id}: канон NKJV не трогаем")
            target = books_dir / book_id / f"{chapter_no}.json"
            if target.exists() and not args.overwrite:
                skipped += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
            written += 1

        update_manifest(root)
        if not args.no_index:
            update_index(root)

        total_verses = sum(len(p["verses"]) for p in output.values())
        print("Готово.")
        print(f"Второканон en: книг {len(DEUTERO_LOCAL)}, глав {len(output)}, стихов {total_verses}")
        print(f"Записано файлов: {written}, пропущено существующих: {skipped}")
        print(f"Каталог: {books_dir}")
        print("Источник: World English Bible Updated with Deuterocanon (WEBU), public domain.")
        print("Канонические 66 книг en (NKJV) не изменялись.")
        return 0
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
