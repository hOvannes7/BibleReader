"""Загрузка второканонических книг и арабского перевода с bible.com (YouVersion).

Страница главы на bible.com — это Next.js-страница, в RSC-потоке которой лежит
готовый HTML главы: `<span class="verse vN" data-usfm="TOB.1.1">…
<span class="content">текст</span>…</span>`. Скрипт запрашивает поток с заголовком
`RSC: 1` (он в разы легче полной HTML-страницы), вырезает стихи и сохраняет
главы в формате хранилища читалки: data/translations/<id>/books/<BookId>/<n>.json.

Запуск:
    python tools/biblecom_fetch.py ru      # докачать недостающие книги в ru
    python tools/biblecom_fetch.py all     # ru + el + am + zh + ar (арабский целиком)

Использованные версии bible.com:
    167  — Синодальный перевод (Synodal Orthodox Version 1994) — недостающие книги в ru
    2503 — Brenton Greek Septuagint (LXX) — недостающие книги в el
    2860 — New Etchmiadzin Bible (Նոր Էջմիածին Աստվածաշունչ) — недостающие книги в am
    1889 — 次經全書 (The Apocrypha / Deuterocanon, Traditional) — недостающие книги в zh
    1665 — 2025 الترجمة العربية المشتركة (Good News Arabic 2025, GNADC 25) — перевод ar
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys
import threading
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "translations"

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "RSC": "1",
}

# Наши коды книг → коды USFM на bible.com.
USFM: dict[str, str] = {
    "Gen": "GEN", "Ex": "EXO", "Lev": "LEV", "Num": "NUM", "Deut": "DEU",
    "Nav": "JOS", "Judg": "JDG", "Rth": "RUT", "1Sam": "1SA", "2Sam": "2SA",
    "1King": "1KI", "2King": "2KI", "1Chron": "1CH", "2Chron": "2CH", "Ezr": "EZR",
    "Nehem": "NEH", "Est": "EST", "Job": "JOB", "Ps": "PSA", "Prov": "PRO",
    "Eccl": "ECC", "Song": "SNG", "Is": "ISA", "Jer": "JER", "Lam": "LAM",
    "Ezek": "EZK", "Dan": "DAN", "Hos": "HOS", "Joel": "JOL", "Am": "AMO",
    "Avd": "OBA", "Jona": "JON", "Mic": "MIC", "Naum": "NAM", "Habak": "HAB",
    "Sofon": "ZEP", "Hag": "HAG", "Zah": "ZEC", "Mal": "MAL",
    "Mt": "MAT", "Mk": "MRK", "Lk": "LUK", "Jn": "JHN", "Act": "ACT",
    "Jac": "JAS", "1Pet": "1PE", "2Pet": "2PE", "1Jn": "1JN", "2Jn": "2JN",
    "3Jn": "3JN", "Juda": "JUD", "Rom": "ROM", "1Cor": "1CO", "2Cor": "2CO",
    "Gal": "GAL", "Eph": "EPH", "Phil": "PHP", "Col": "COL", "1Thes": "1TH",
    "2Thes": "2TH", "1Tim": "1TI", "2Tim": "2TI", "Tit": "TIT", "Phlm": "PHM",
    "Hebr": "HEB", "Apok": "REV",
    # второканонические
    "2Ezr": "1ES", "Tov": "TOB", "Judf": "JDT", "1Mac": "1MA", "2Mac": "2MA",
    "3Mac": "3MA", "3Ezr": "2ES", "Solom": "WIS", "Sir": "SIR", "Bar": "BAR",
    "pJer": "LJE",
}

# (версия bible.com, книги). Для существующих переводов — только недостающие
# книги; для арабского — весь канон (66 книг + 8 второканонических, которые есть
# в GNADC 25).
CANONICAL_BOOKS: tuple[str, ...] = (
    "Gen", "Ex", "Lev", "Num", "Deut", "Nav", "Judg", "Rth", "1Sam", "2Sam",
    "1King", "2King", "1Chron", "2Chron", "Ezr", "Nehem", "Est", "Job", "Ps",
    "Prov", "Eccl", "Song", "Is", "Jer", "Lam", "Ezek", "Dan", "Hos", "Joel",
    "Am", "Avd", "Jona", "Mic", "Naum", "Habak", "Sofon", "Hag", "Zah", "Mal",
    "Mt", "Mk", "Lk", "Jn", "Act", "Jac", "1Pet", "2Pet", "1Jn", "2Jn", "3Jn",
    "Juda", "Rom", "1Cor", "2Cor", "Gal", "Eph", "Phil", "Col", "1Thes", "2Thes",
    "1Tim", "2Tim", "Tit", "Phlm", "Hebr", "Apok",
)

PLANS: dict[str, dict] = {
    "ru": {
        "version": 167,
        "books": {
            "2Ezr": 9, "Tov": 14, "Judf": 16, "1Mac": 16, "2Mac": 15, "3Mac": 7,
            "3Ezr": 16, "Solom": 19, "Sir": 51, "Bar": 5, "pJer": 1,
        },
    },
    "el": {
        "version": 2503,
        "books": {
            "2Ezr": 9, "Tov": 14, "Judf": 16, "Solom": 19, "Sir": 51, "Bar": 5,
            "pJer": 1,
        },
    },
    "am": {
        "version": 2860,
        "books": {
            "2Ezr": 9, "Tov": 14, "Judf": 16, "1Mac": 16, "2Mac": 15, "3Mac": 7,
            "Solom": 19, "Bar": 5,
        },
    },
    "zh": {
        "version": 1889,
        "books": {
            "2Ezr": 9, "Tov": 14, "Judf": 16, "1Mac": 16, "2Mac": 15, "3Ezr": 16,
            "Solom": 19, "Sir": 51, "Bar": 5, "pJer": 1,
        },
    },
    "ar": {
        "version": 1665,
        # весь канон + 8 второканонических книг GNADC 25
        "books": {
            **{b: None for b in CANONICAL_BOOKS},
            "Tov": 14, "Judf": 16, "1Mac": 16, "2Mac": 15, "Solom": 19, "Sir": 51,
            "Bar": 5, "pJer": 1,
        },
        # особенности нумерации GNADC 25: у Иоиля 4 главы, у Малахии 3 (в каноне 3 и 4)
        "overrides": {"Joel": 4, "Mal": 3},
        "special": {
            # Псалмы на bible.com: PSA.1_1 … PSA.150_1
            "Ps": lambda ch: f"PSA.{ch}_1",
            # Филимону: PHM.1_1
            "Phlm": lambda ch: "PHM.1_1",
            # Сирах: 1_1 — пролог (глава 0), глава 1 — это SIR.1_2
            "Sir": lambda ch: "SIR.1_2" if ch == 1 else f"SIR.{ch}",
        },
    },
}

# Книги канона: сколько глав (совпадает с bible_reader.canon; для арабского
# Иоиль задан override выше).
CANON_CHAPTERS: dict[str, int] = {
    "Gen": 50, "Ex": 40, "Lev": 27, "Num": 36, "Deut": 34, "Nav": 24, "Judg": 21,
    "Rth": 4, "1Sam": 31, "2Sam": 24, "1King": 22, "2King": 25, "1Chron": 29,
    "2Chron": 36, "Ezr": 10, "Nehem": 13, "Est": 10, "Job": 42, "Ps": 150,
    "Prov": 31, "Eccl": 12, "Song": 8, "Is": 66, "Jer": 52, "Lam": 5, "Ezek": 48,
    "Dan": 12, "Hos": 14, "Joel": 3, "Am": 9, "Avd": 1, "Jona": 4, "Mic": 7,
    "Naum": 3, "Habak": 3, "Sofon": 3, "Hag": 2, "Zah": 14, "Mal": 4, "Mt": 28,
    "Mk": 16, "Lk": 24, "Jn": 21, "Act": 28, "Jac": 5, "1Pet": 5, "2Pet": 3,
    "1Jn": 5, "2Jn": 1, "3Jn": 1, "Juda": 1, "Rom": 16, "1Cor": 16, "2Cor": 13,
    "Gal": 6, "Eph": 6, "Phil": 4, "Col": 4, "1Thes": 5, "2Thes": 3, "1Tim": 6,
    "2Tim": 4, "Tit": 3, "Phlm": 1, "Hebr": 13, "Apok": 22,
}


COOKIES: list[dict] | None = None  # cookies от Playwright, если bible.com включил JS-проверку
_TLS = threading.local()


def _session():
    """requests.Session на поток (с cookies от браузера); None — работаем через urllib."""
    if COOKIES is None:
        return None
    import requests  # локальный импорт: без cookies библиотека не нужна

    s = getattr(_TLS, "session", None)
    if s is None:
        s = requests.Session()
        s.headers.update({
            "User-Agent": UA["User-Agent"],
            "Accept-Language": UA["Accept-Language"],
            "Accept-Encoding": gzip_header(),
            "RSC": "1",
        })
        for c in COOKIES:
            s.cookies.set(c["name"], c["value"], domain=c.get("domain", ""), path=c.get("path", "/"))
        _TLS.session = s
    return s


def gzip_header() -> str:
    return "gzip, deflate"


def load_cookies(path: str) -> None:
    """Загружает cookies в формате Playwright (список объектов name/value/domain/path)."""
    global COOKIES
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"{path}: ожидался JSON-список cookies из Playwright")
    COOKIES = data


def fetch_text(url: str, retries: int = 3) -> str:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            sess = _session()
            if sess is not None:
                resp = sess.get(url, timeout=60)
                resp.raise_for_status()
                text = resp.text
                if "Client Challenge" in text:
                    raise RuntimeError("bible.com вернул JS-проверку — обновите cookies (--cookies)")
                return text
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                enc = resp.headers.get("Content-Encoding")
                if enc == "gzip":
                    data = gzip.decompress(data)
                elif enc == "deflate":
                    try:
                        data = zlib.decompress(data)
                    except zlib.error:
                        data = zlib.decompress(data, -zlib.MAX_WBITS)
                text = data.decode("utf-8", "replace")
                if "Client Challenge" in text:
                    raise RuntimeError("bible.com вернул JS-проверку — обновите cookies (--cookies)")
                return text
        except Exception as e:  # noqa: BLE001 — сеть бывает капризной
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"fetch failed: {url}: {last}")


def text_chunks(raw: str) -> list[str]:
    """Текстовые T-чанки React-потока: `<hex>:T<hexlen>,<текст>`."""
    out: list[str] = []
    for m in re.finditer(r"(?m)^[0-9a-f]+:T([0-9a-f]+),", raw):
        blen = int(m.group(1), 16)
        b = raw[m.end():].encode("utf-8")
        out.append(b[:blen].decode("utf-8", "replace"))
    return out


class _VerseParser(HTMLParser):
    VOID = {"br", "img", "hr", "meta", "link", "input", "wbr", "source"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, str]] = []
        self.fragments: list[tuple[int, str]] = []
        self.cur_n: int | None = None
        self.cur_chunks: list[str] | None = None
        self.note_depth = 0
        self.label_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            if tag == "br" and self.cur_chunks is not None and self.note_depth == 0 and self.label_depth == 0:
                self.cur_chunks.append(" ")
            return
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        kind = ""
        n: int | None = None
        if "verse" in classes:
            for c in classes:
                m = re.match(r"^v(\d+)", c)
                if m:
                    n = int(m.group(1))
                    break
            usfm = attrs.get("data-usfm") or ""
            if n is None and "." in usfm:
                tail = usfm.rsplit(".", 1)[-1]
                if tail.isdigit():
                    n = int(tail)
            if n is not None:
                kind = "verse"
        elif any(c == "note" or c.startswith("note") for c in classes):
            kind = "note"
        elif "label" in classes:
            kind = "label"
        self.stack.append((tag, kind))
        if kind == "verse":
            self.cur_n = n
            self.cur_chunks = []
            self.note_depth = 0
            self.label_depth = 0
        elif kind == "note":
            self.note_depth += 1
        elif kind == "label":
            self.label_depth += 1

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and self.cur_chunks is not None and self.note_depth == 0 and self.label_depth == 0:
            self.cur_chunks.append(" ")

    def handle_endtag(self, tag):
        idx = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                idx = i
                break
        if idx is None:
            return
        popped = self.stack[idx:]
        del self.stack[idx:]
        for _t, kind in reversed(popped):
            if kind == "verse":
                if self.cur_chunks is not None:
                    text = "".join(self.cur_chunks)
                    if text.strip():
                        self.fragments.append((self.cur_n, text))  # type: ignore[arg-type]
                self.cur_n = None
                self.cur_chunks = None
                self.note_depth = 0
                self.label_depth = 0
            elif kind == "note":
                self.note_depth = max(0, self.note_depth - 1)
            elif kind == "label":
                self.label_depth = max(0, self.label_depth - 1)

    def handle_data(self, data):
        if self.cur_chunks is not None and self.note_depth == 0 and self.label_depth == 0:
            self.cur_chunks.append(data)


def parse_verses(body: str) -> list[tuple[int, str]]:
    p = _VerseParser()
    p.feed(body)
    p.close()
    merged: list[list] = []
    for n, text in p.fragments:
        if merged and merged[-1][0] == n:
            merged[-1][1].append(text)
        else:
            merged.append([n, [text]])
    out: list[tuple[int, str]] = []
    for n, chunks in merged:
        # фрагменты одного стиха (строки поэзии) склеиваем через пробел
        text = re.sub(r"\s+", " ", " ".join(chunks).replace("\u00a0", " ")).strip()
        if text:
            out.append((n, text))
    return out


def fetch_chapter(version: int, usfm: str) -> list[tuple[int, str]]:
    raw = fetch_text(f"https://www.bible.com/bible/{version}/{usfm}")
    body = None
    for txt in text_chunks(raw):
        if f'class="version vid{version}' in txt:
            body = txt
            break
    if body is None:
        raise RuntimeError(f"chapter body not found: {version} {usfm}")
    return parse_verses(body)


def save_chapter(tid: str, book_id: str, chapter_no: int, verses: list[tuple[int, str]]) -> Path:
    folder = DATA_DIR / tid / "books" / book_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{chapter_no}.json"
    payload = {
        "book": book_id,
        "chapter": chapter_no,
        "verses": [{"n": n, "t": t} for n, t in verses],
    }
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)
    return path


def build_jobs(target: str) -> list[tuple[str, int, str, str, int]]:
    plan = PLANS[target]
    version = plan["version"]
    overrides = plan.get("overrides", {})
    special = plan.get("special", {})
    jobs: list[tuple[str, int, str, str, int]] = []
    for book_id, chapters in plan["books"].items():
        total = chapters if chapters is not None else overrides.get(book_id, CANON_CHAPTERS[book_id])
        code = USFM[book_id]
        for ch in range(1, total + 1):
            if book_id in special:
                usfm = special[book_id](ch)
            else:
                usfm = f"{code}.{ch}"
            jobs.append((book_id, ch, usfm, target, version))
    return jobs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("targets", nargs="+", help="ru | el | am | zh | ar | all")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--force", action="store_true", help="перекачать уже существующие главы")
    ap.add_argument(
        "--cookies",
        help="JSON с cookies из Playwright (если bible.com отвечает JS-проверкой Client Challenge)",
    )
    args = ap.parse_args()
    if args.cookies:
        load_cookies(args.cookies)
        print(f"cookies загружены: {len(COOKIES or [])} шт.", flush=True)

    targets: list[str] = []
    for t in args.targets:
        if t == "all":
            targets.extend(["ru", "el", "am", "zh", "ar"])
        elif t in PLANS:
            targets.append(t)
        else:
            print(f"неизвестная цель: {t}", file=sys.stderr)
            return 2

    jobs: list[tuple[str, int, str, str, int]] = []
    for t in targets:
        jobs.extend(build_jobs(t))
    if not args.force:
        jobs = [
            j
            for j in jobs
            if not (DATA_DIR / j[3] / "books" / j[0] / f"{j[1]}.json").exists()
        ]
    print(f"глав к загрузке: {len(jobs)}", flush=True)
    if not jobs:
        return 0

    done = 0
    failed: list[tuple[str, int, str, str]] = []
    started = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {
            pool.submit(fetch_chapter, version, usfm): (book_id, ch, usfm, target)
            for book_id, ch, usfm, target, version in jobs
        }
        for fut in as_completed(futs):
            book_id, ch, usfm, target = futs[fut]
            try:
                verses = fut.result()
                if not verses:
                    raise RuntimeError("no verses parsed")
                save_chapter(target, book_id, ch, verses)
                done += 1
            except Exception as e:  # noqa: BLE001
                failed.append((target, ch, usfm, str(e)))
                print(f"FAIL {target} {book_id} {ch} ({usfm}): {e}", flush=True)
            if done % 25 == 0 and done:
                speed = done / max(0.1, time.time() - started)
                print(f"  {done}/{len(jobs)} ({speed:.1f} гл/с)", flush=True)
    print(f"готово: {done}, ошибок: {len(failed)}, время {time.time() - started:.0f} с")
    for f in failed[:30]:
        print("  FAIL", f)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
