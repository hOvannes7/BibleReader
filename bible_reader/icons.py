"""Векторные иконки интерфейса (Phosphor, MIT) и иконки приложения.

Каждая иконка — отдельный SVG в assets/icons/<name>.svg с заливкой currentColor;
при отрисовке currentColor заменяется на цвет текущей темы.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ASSETS_DIR: Path = Path(__file__).resolve().parent.parent / "assets"
ICONS_DIR: Path = ASSETS_DIR / "icons"

_CACHE: dict[tuple[str, str, int], QIcon] = {}
_PIX_CACHE: dict[tuple[str, str, int, float], QPixmap] = {}


def svg_bytes(name: str, color: str, stroke_width: float = 1.8) -> bytes:
    """SVG-иконка из assets/icons с подставленным цветом.

    stroke_width оставлен для совместимости со старым API.
    """
    path = ICONS_DIR / f"{name}.svg"
    if not path.exists():
        path = ICONS_DIR / "info.svg"
    svg = path.read_text(encoding="utf-8").replace("currentColor", color)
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
