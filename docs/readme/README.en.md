<h1 align="center">Bible Reader</h1>

<p align="center">
  <a href="https://github.com/hOvannes7/BibleReader/releases"><img src="https://img.shields.io/github/v/release/hOvannes7/BibleReader?style=flat-square&cacheSeconds=3600" alt="Release"></a>
  <a href="../../LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License: MIT"></a>
  <a href="#download"><img src="https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-0078D6?style=flat-square" alt="Platform"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"></a>
  <a href="https://doc.qt.io/qtforpython-6/"><img src="https://img.shields.io/badge/Qt-PySide6-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PySide6"></a>
</p>

<p align="center">
  <a href="../../README.md">Русский</a> · <b>English</b> · <a href="README.el.md">Ελληνικά</a> · <a href="README.am.md">Հայերեն</a> · <a href="README.zh.md">中文</a> · <a href="README.ar.md">العربية</a>
</p>

<p align="center">
  A desktop Bible reader for Windows: six translations, eight themes, thoughtful
  typography, full-text search, bookmarks, verse postcards and parallel reading.
  Built with Python + <a href="https://doc.qt.io/qtforpython-6/">PySide6</a> (Qt):
  a single exe, with no installation or browser required.
</p>

<h6 align="center">
  <sub><em>An expanded, prettier and slightly more resource-hungry version of
  <strong>Bible Reader</strong>, originally written in Rust.<br>
  The previous version —
  <a href="https://github.com/hOvannes7/Bible-Reader">hOvannes7/Bible-Reader</a> —
  is lighter and designed for low-end computers.</em></sub>
</h6>

![Bible Reader — desktop Bible reader](../hero.jpg)

<a id="download"></a>
## Download

The ready-to-use Windows 10/11 x64 build is available under
[**Releases**](https://github.com/hOvannes7/BibleReader/releases).

A video tutorial for anyone who has never downloaded anything from GitHub (1:16):

https://github.com/user-attachments/assets/79ec8776-d48f-4e51-9a9f-85eceeee6cc2

The same steps in text:

1. On the repository page, find [**Releases**](https://github.com/hOvannes7/BibleReader/releases)
   on the right and open it.
2. Under **Assets**, download `BibleReader-2.2.0-windows-x64.zip`.
3. Extract the archive completely: right-click the ZIP → “Extract All…” → “Extract”.
4. Move the extracted folder wherever you like, for example to Documents. Keep
   `_internal` and `data` inside it — the app will not start without them.
5. Double-click `BibleReader.exe` to run it. If the blue SmartScreen window
   (“Windows protected your PC”) appears, click “More info” → “Run anyway”.
6. To create a desktop shortcut: right-click `BibleReader.exe` → “Send to” →
   “Desktop (create shortcut)”.

Python and PySide6 are already bundled, and the translation texts are in `data`.
Settings, bookmarks and reading progress are stored in
`%APPDATA%\BibleReader\settings.json` (on other systems —
`~/.config/bible-reader/settings.json`).

## Features

- **Six offline translations** — Russian Synodal, Armenian (Arm), Greek
  (Septuagint + Byzantine text), English (NKJV / WEBU, Deuterocanon), Chinese
  和合本 and Arabic (GNADC 25); Russian and English include all 11
  deuterocanonical books (see “Translations” for details).
- **Typography and reading**: eight themes, two modes (verse by verse and
  paragraph), built-in PT Serif (serif) and Inter (sans-serif), adjustable font
  size, line spacing and column width; Zachalo markers are shown separately and
  can be turned off.
- **Search and navigation**: full-text search with a background index, jumping
  by references such as `John 3:16` or `Gen 1:1`, a sidebar with the book tree
  and chapter grid, and a book and chapter picker.
- **Selection and copying**: click selects a verse, `Ctrl+click` adds or removes
  one, `Shift+click` selects a range; no need to aim at letters — clicking
  anywhere on a verse line works. Copy a verse, a verse with its reference or a
  whole chapter from the context menu or with hotkeys.
- **Bookmarks and progress**: verse bookmarks, read-chapter marks in the grid
  and a “Read N of M chapters” counter.
- **Parallel reading**: two translations side by side, each with its own chapter
  heading; includes synchronized scrolling with a single visible scrollbar.
- **Verse postcards**: 12 designs and 3 formats, saved as PNG/JPEG or copied to
  the clipboard — see “Postcards”.
- **Interface**: six languages (Russian, Armenian, Greek, English, Chinese,
  Arabic) switched on the fly; right-to-left Arabic layout, including text,
  search (with diacritics and digits) and postcards. Version 2.2.0 brings a
  redesigned interface: new palettes for all eight themes, the Inter font,
  Phosphor SVG icons, rounded menus and lists.
- **Nice details**: custom window and dialog frames, floating tooltips, five
  icon variants and one-click reset of settings or reading statistics.

## Running from source

You need Python 3.10+ and PySide6:

```powershell
pip install -r requirements.txt
python main.py
```

Or double-click `run.bat`. The translation texts (`data/`) are not included in
the repository: take the `data` folder from the release build and put it in the
project root (or set the `BIBLE_READER_DATA` environment variable). The app looks
for data in this order: `BIBLE_READER_DATA` (or `BIBLE_DATA`) → `data` next to
the project → `data` next to the exe → `data` in the current folder.

## Hotkeys

| Keys | Action |
|------|--------|
| `←` / `→` | previous / next chapter |
| `Space` / `PgDn` | scroll the text |
| `Ctrl+F` | full-text search |
| `Ctrl+O` | book and chapter picker / jump by reference |
| `Ctrl+B` | sidebar |
| `Ctrl+,` | settings |
| `Ctrl+D` | add / remove bookmark on the selected verse |
| `Ctrl+Shift+C` | copy the selected verse with its reference |
| `Ctrl+C` | copy selected text (with nothing selected — the selected verse) |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | larger / smaller / reset font size |
| `F11` | fullscreen |
| `Esc` | close the search / settings panel |

## Postcards

![Verse postcard](../postcard-example.png)

![Postcard window: 12 designs and 3 formats](../postcard-dialog.png)

Select one or more verses and choose “Make postcard…” from the context menu.

- **Formats**: 9:16 (1080×1920 — stories), 1:1 (1080×1080 — post),
  16:9 (1920×1080 — wide cover).
- **Designs (12)**: “Night”, “Minimal”, “Ink”, “Sunrise”, “Emerald”, “Sky”,
  “Sunset”, “Mountains”, “Pines”, “Wave”, “Kraft”, “Pastel” — all backgrounds
  are drawn in code, with no internet access or bitmap templates.
- **Text and caption**: font size is chosen automatically, and overly long text
  is shortened neatly; the caption contains only the book and verses, for
  example “John 3:16–18”.
- **Save PNG…** (or JPEG — by extension) and **Copy** — to the clipboard.

## Translations

| id | Translation | Chapters | Deuterocanonical books |
|----|-------------|----------|------------------------|
| `ru` | Russian (Synodal) | 1358 | 11 of 11 |
| `am` | Armenian (Arm) | 1290 | 8 of 11 |
| `el` | Greek (LXX, Rahlfs / NT Byz) | 1341 | 10 of 11 |
| `en` | English (NKJV / WEBU, Deuterocanon) | 1358 | 11 of 11 |
| `zh` | Chinese (和合本) | 1345 | 9 of 11 |
| `ar` | Arabic (GNADC 25) | 1326 | 8 of 11 |

![Arabic interface and translation](../screenshot-ar.png)

The data format is open JSON, described in
[`docs/DATA_FORMAT.md`](../DATA_FORMAT.md). To add your own translation, create
`data/translations/<id>` with a `manifest.json`, put the chapters in
`books/<BookId>/<chapter>.json`, then choose “Settings → Library → Refresh”.
Chapter numbering differs in several places (Greek Psalter, Malachi, Arabic
Joel) — see [`docs/versification.md`](../versification.md) for details.

### Deuterocanonical books

The 11 deuterocanonical books of the Old Testament (2 Esdras, Tobit, Judith,
1–3 Maccabees, 3 Esdras, Wisdom of Solomon, Sirach, Baruch, Letter of Jeremiah)
were downloaded from bible.com using [`tools/biblecom_fetch.py`](../../tools/biblecom_fetch.py),
and for English from WEBU using [`tools/webu_fetch.py`](../../tools/webu_fetch.py):

- **ru** — all 11 books from the Synodal Translation (Synodal Orthodox Version
  1994, bible.com id `167`).
- **en** — 66 canonical books from NKJV (azbyka.ru), 11 deuterocanonical books
  (169 chapters) from the World English Bible Updated with Deuterocanon
  ([eBible.org](https://ebible.org/engwebu/), public domain). In WEBU, the Letter
  of Jeremiah is chapter 6 of Baruch, so it is stored separately as
  `pJer/1.json`; verses of Sirach missing in WEBU (11:15–16, 16:15–16,
  19:18–19, 22:9–10, 26:19–27) are absent. “World English Bible” is a trademark
  of the publisher; the text has not been modified.
- **el** — 10 books: 7 from the Brenton Greek Septuagint (`2503`) — 2 Esdras,
  Tobit, Judith, Wisdom, Sirach, Baruch, Letter of Jeremiah — and 1–3 Maccabees
  from Rahlfs LXX
  ([`eliranwong/LXX-Rahlfs-1935`](https://github.com/eliranwong/LXX-Rahlfs-1935));
  3 Esdras does not exist in the Greek tradition.
- **am** — 8 books from the New Etchmiadzin Bible (`2860`): 2 Esdras, Tobit,
  Judith, 1–3 Maccabees, Wisdom, Baruch. Sirach in NEB has different chapter
  numbering (1–42); the Letter of Jeremiah and 3 Esdras are absent.
- **zh** — 9 books from 次經全書 (`1889`, Traditional Chinese): 2 Esdras, Tobit,
  Judith, 1–2 Maccabees, 3 Esdras, Wisdom, Sirach, Baruch. 3 Maccabees and the
  Letter of Jeremiah are absent; for 2 Esdras only chapters 1 and 3–5 contain
  text (the rest are references to the book of Ezra without verses).
- **ar** (GNADC 25) — 8 books: Tobit, Judith, 1–2 Maccabees, Wisdom, Sirach,
  Baruch, Letter of Jeremiah; 2/3 Esdras and 3 Maccabees are absent.

The sidebar and navigator (`Ctrl+O`) show all 77 books: the Deuterocanon appears
as a separate section at the end of the Old Testament; books missing from the
selected translation are shown in grey.

## Project structure

```text
main.py                  entry point
bible_reader/            application source code (PySide6)
  canon.py, data.py      77-book canon and translation storage
  i18n.py, theme.py      six interface languages and eight themes
  search.py, render.py   search and chapter rendering
  postcard.py            postcard designs and rendering
  app.py, widgets/       main window and widgets
assets/                  PT Serif and Inter fonts (OFL), Phosphor SVG icons (MIT), app icons
tools/                   bible.com and WEBU downloaders
docs/                    data format, versification.md, screenshots
```

## License

<div align="center">

Code — MIT (<a href="../../LICENSE">LICENSE</a>).
PT Serif and Inter fonts — OFL (<a href="../../assets/OFL.txt">assets/OFL.txt</a>,
<a href="../../assets/OFL-Inter.txt">assets/OFL-Inter.txt</a>).
Phosphor icons — MIT (bundled in <a href="../../assets/icons/">assets/icons/</a>).<br>
Scripture texts belong to azbyka.ru, bible.com
and their respective rights holders.

</div>
