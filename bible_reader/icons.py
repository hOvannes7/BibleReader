"""Векторные иконки интерфейса (SVG → QIcon/QPixmap) и иконки приложения."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ASSETS_DIR: Path = Path(__file__).resolve().parent.parent / "assets"

# Тела SVG-иконок в системе координат 24×24. Токен {c} — цвет обводки/заливки.
_ICON_BODIES: dict[str, str] = {
    "sidebar": '<rect x="3" y="4" width="18" height="16" rx="3"/><line x1="9" y1="4" x2="9" y2="20"/>',
    "chevron-left": '<polyline points="15 5 8 12 15 19"/>',
    "chevron-right": '<polyline points="9 5 16 12 9 19"/>',
    "chevron-down": '<polyline points="6 9 12 15 18 9"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><line x1="16" y1="16" x2="20.5" y2="20.5"/>',
    "settings": (
        '<line x1="3" y1="6" x2="21" y2="6"/><circle cx="9" cy="6" r="2.5" fill="{c}" stroke="none"/>'
        '<line x1="3" y1="12" x2="21" y2="12"/><circle cx="15" cy="12" r="2.5" fill="{c}" stroke="none"/>'
        '<line x1="3" y1="18" x2="21" y2="18"/><circle cx="7" cy="18" r="2.5" fill="{c}" stroke="none"/>'
    ),
    "bookmark": '<path d="M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1z"/>',
    "bookmark-filled": '<path d="M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1z" fill="{c}" stroke="none"/>',
    "contrast": (
        '<circle cx="12" cy="12" r="8.5"/>'
        '<path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="{c}" stroke="none"/>'
    ),
    "columns": (
        '<rect x="3" y="5" width="7.5" height="14" rx="2"/>'
        '<rect x="13.5" y="5" width="7.5" height="14" rx="2"/>'
    ),
    "trash": (
        '<line x1="4" y1="7" x2="20" y2="7"/>'
        '<path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>'
        '<path d="M6.5 7l1 12a2 2 0 0 0 2 1.8h5a2 2 0 0 0 2-1.8l1-12"/>'
        '<line x1="10" y1="11" x2="10" y2="16"/><line x1="14" y1="11" x2="14" y2="16"/>'
    ),
    "close": '<line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/>',
    "copy": (
        '<rect x="9" y="9" width="11" height="11" rx="2"/>'
        '<path d="M5 15V6a2 2 0 0 1 2-2h9"/>'
    ),
    "check": '<polyline points="5 12.5 10 17.5 19 7"/>',
    "info": (
        '<circle cx="12" cy="12" r="8.5"/><line x1="12" y1="11" x2="12" y2="16"/>'
        '<circle cx="12" cy="8" r="1.1" fill="{c}" stroke="none"/>'
    ),
    "refresh": (
        '<path d="M3 12a9 9 0 0 1 15.5-6.2"/><polyline points="21 3 21 9 15 9"/>'
        '<path d="M21 12a9 9 0 0 1-15.5 6.2"/><polyline points="3 21 3 15 9 15"/>'
    ),
    "book": (
        '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/>'
        '<path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5A2.5 2.5 0 0 1 4 20.5z"/>'
    ),
    "star": (
        '<path d="M12 3.6l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 17l-5.2 2.7 1-5.8L3.5 9.8l5.9-.9z"/>'
    ),
    "postcard": (
        '<rect x="3" y="5" width="18" height="14" rx="2"/>'
        '<circle cx="8.3" cy="10" r="1.5"/>'
        '<polyline points="21 15 15.5 10.5 6 19.5"/>'
    ),
    "win-min": '<line x1="5" y1="12" x2="19" y2="12"/>',
    "win-max": '<rect x="6" y="6" width="12" height="12" rx="1.5"/>',
    "win-restore": (
        '<rect x="5.5" y="8.5" width="10" height="10" rx="1.5"/>'
        '<path d="M8.5 5.5h8.5a1.5 1.5 0 0 1 1.5 1.5v8.5"/>'
    ),
    "win-close": '<line x1="6.5" y1="6.5" x2="17.5" y2="17.5"/><line x1="17.5" y1="6.5" x2="6.5" y2="17.5"/>',
}

_CACHE: dict[tuple[str, str, int], QIcon] = {}
_PIX_CACHE: dict[tuple[str, str, int, float], QPixmap] = {}


def svg_bytes(name: str, color: str, stroke_width: float = 1.8) -> bytes:
    body = _ICON_BODIES[name].replace("{c}", color)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    return svg.encode("utf-8")


def render_pixmap(name: str, color: str, size: int, dpr: float = 2.0) -> QPixmap:
    key = (name, color, size, dpr)
    pm = _PIX_CACHE.get(key)
    if pm is not None:
        return pm
    renderer = QSvgRenderer(QByteArray(svg_bytes(name, color)))
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, size * dpr, size * dpr))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    _PIX_CACHE[key] = pm
    return pm


def icon(name: str, color: str, size: int = 18) -> QIcon:
    key = (name, color, size)
    ic = _CACHE.get(key)
    if ic is None:
        ic = QIcon(render_pixmap(name, color, size, 2.0))
        _CACHE[key] = ic
    return ic


def app_icon_path(icon_id: str) -> Path:
    p = ASSETS_DIR / f"icon-{icon_id}.ico"
    if p.exists():
        return p
    return ASSETS_DIR / "icon-book-1.ico"


def app_icon(icon_id: str = "book-1") -> QIcon:
    return QIcon(str(app_icon_path(icon_id)))


def app_pixmap(icon_id: str, size: int = 24) -> QPixmap:
    ic = app_icon(icon_id)
    return ic.pixmap(size, size)


def clear_cache() -> None:
    _CACHE.clear()
    _PIX_CACHE.clear()
