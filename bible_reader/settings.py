"""Настройки приложения: загрузка, проверка и атомарное сохранение в JSON."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from . import i18n

APP_VERSION = "2.1.0"
APP_DIR_NAME = "BibleReader"


def config_dir() -> Path:
    env = os.environ.get("BIBLE_READER_CONFIG_DIR")
    if env:
        p = Path(env)
    elif sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        p = Path(base) / APP_DIR_NAME
    else:
        p = Path.home() / ".config" / "bible-reader"
    try:
        p.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return p


def settings_path() -> Path:
    return config_dir() / "settings.json"


def _default_settings() -> "Settings":
    return Settings()


@dataclass
class Settings:
    theme: str = "dark"
    font_serif: bool = True
    font_size: float = 21.0
    line_height: float = 1.75
    column_width: float = 700.0
    ui_scale: float = 1.0
    paragraph: bool = False
    show_verse_numbers: bool = True
    show_zach: bool = True
    sync_scroll: bool = False
    icon: str = "book-1"
    translation: str = "ru"
    book: int = 0
    chapter: int = 1
    sidebar_open: bool = True
    lang: str = "ru"
    parallel: bool = False
    parallel_translation: str = "en"
    window_maximized: bool = False
    window_fullscreen: bool = False
    bookmarks: list[dict[str, Any]] = field(default_factory=list)
    # Прочитанные главы: {translation_id: {book_id: [chapter, ...]}}
    read_chapters: dict[str, dict[str, list[int]]] = field(default_factory=dict)

    # ── валидация значений ──
    def clamp(self) -> None:
        from .theme import THEME_ORDER  # локальный импорт: theme импортирует settings

        if self.theme not in THEME_ORDER:
            self.theme = "dark"
        if self.lang not in i18n.ALL_LANGS:
            self.lang = "ru"
        if self.translation not in i18n.TRANSLATION_IDS:
            self.translation = "ru"
        if self.parallel_translation not in i18n.TRANSLATION_IDS:
            self.parallel_translation = "en"
        if self.icon not in i18n.ICON_VARIANTS:
            self.icon = "book-1"
        self.font_size = min(40.0, max(13.0, float(self.font_size)))
        self.line_height = min(2.6, max(1.15, float(self.line_height)))
        self.column_width = min(1100.0, max(440.0, float(self.column_width)))
        self.ui_scale = min(1.75, max(0.8, float(self.ui_scale)))
        self.book = max(0, int(self.book))
        self.chapter = max(1, int(self.chapter))
        if not isinstance(self.bookmarks, list):
            self.bookmarks = []
        if not isinstance(self.read_chapters, dict):
            self.read_chapters = {}

    # ── сериализация ──
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Settings":
        d = cls()
        valid = {f.name for f in fields(cls)}
        for key, value in (data or {}).items():
            if key not in valid:
                continue
            try:
                default = getattr(d, key)
                if isinstance(default, bool) and not isinstance(value, bool):
                    continue
                if isinstance(default, int) and not isinstance(default, bool) and not isinstance(value, (int, float)):
                    continue
                if isinstance(default, float) and not isinstance(value, (int, float)):
                    continue
                if isinstance(default, str) and not isinstance(value, str):
                    continue
                if isinstance(default, list) and not isinstance(value, list):
                    continue
                if isinstance(default, dict) and not isinstance(value, dict):
                    continue
                setattr(d, key, value)
            except Exception:
                continue
        d.clamp()
        return d


def load_settings() -> Settings:
    path = settings_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            return Settings.from_dict(raw)
    except (OSError, ValueError):
        pass
    return Settings()


def save_settings(settings: Settings) -> None:
    path = settings_path()
    try:
        tmp = path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(settings.to_dict(), f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError:
        pass
