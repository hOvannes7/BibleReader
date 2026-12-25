"""Генерация открыток из стихов: дизайны, рисуемые QPainter'ом, в форматах
9:16 (история), 1:1 (пост) и 16:9 (широкая)."""
from __future__ import annotations

import html
import random
from dataclasses import dataclass
from typing import Callable, Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QAbstractTextDocumentLayout,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QRadialGradient,
    QTextDocument,
    QTextOption,
)

# Формат → (ширина, высота) в пикселях.
FORMATS: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "16:9": (1920, 1080),
}
FORMAT_IDS: tuple[str, ...] = ("9:16", "1:1", "16:9")

SERIF_FAMILIES = ["PT Serif", "Georgia", "Sylfaen", "SimSun", "Microsoft YaHei", "Segoe UI"]
SANS_FAMILIES = ["Segoe UI", "Microsoft YaHei UI", "Sylfaen", "Noto Sans", "Arial"]


@dataclass(frozen=True)
class Design:
    id: str
    name_key: str
    serif: bool
    text_color: str
    ref_color: str
    accent_color: str
    quote_color: Optional[str]
    quote_alpha: int
    ornament: bool
    bg: Callable[[QPainter, int, int, str], None]


def _font(families: list[str], px: float, bold: bool = False, letter_spacing: Optional[float] = None) -> QFont:
    f = QFont()
    f.setFamilies(families)
    f.setPixelSize(max(8, int(round(px))))
    f.setBold(bold)
    if letter_spacing is not None:
        f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, letter_spacing)
    return f


# ───────────────────────────── фоны дизайнов ─────────────────────────────

def _bg_night(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, w * 0.35, h)
    g.setColorAt(0.0, QColor("#0a0f26"))
    g.setColorAt(0.55, QColor("#141c40"))
    g.setColorAt(1.0, QColor("#241d47"))
    p.fillRect(0, 0, w, h, g)
    # мягкое свечение вверху справа
    cx, cy = w * 0.78, h * 0.15
    radius = min(w, h) * 0.52
    rg = QRadialGradient(QPointF(cx, cy), radius)
    rg.setColorAt(0.0, QColor(130, 150, 235, 95))
    rg.setColorAt(0.5, QColor(110, 120, 210, 40))
    rg.setColorAt(1.0, QColor(110, 120, 210, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rg)
    p.drawEllipse(QPointF(cx, cy), radius, radius)
    # звёзды
    rnd = random.Random(11)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(120):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h * 0.8)
        r = rnd.choice((1.1, 1.5, 1.9, 2.4))
        p.setBrush(QColor(240, 232, 205, rnd.randint(40, 170)))
        p.drawEllipse(QPointF(x, y), r, r)
    # крупные искры
    for fx, fy, s in ((0.13, 0.11, 9), (0.87, 0.33, 7), (0.19, 0.53, 6)):
        sx, sy = w * fx, h * fy
        p.setPen(QPen(QColor(245, 230, 190, 150), 2))
        p.drawLine(QPointF(sx - s, sy), QPointF(sx + s, sy))
        p.drawLine(QPointF(sx, sy - s), QPointF(sx, sy + s))


def _bg_minimal(p: QPainter, w: int, h: int, fmt: str) -> None:
    p.fillRect(0, 0, w, h, QColor("#f5efe2"))
    m = round(min(w, h) * 0.045)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#d3c7b0"), 2))
    p.drawRoundedRect(QRectF(m, m, w - 2 * m, h - 2 * m), 4, 4)
    p.setPen(QPen(QColor("#c7b898"), 1))
    p.drawRoundedRect(QRectF(m + 12, m + 12, w - 2 * m - 24, h - 2 * m - 24), 4, 4)
    # лёгкие «волокна бумаги»
    rnd = random.Random(3)
    p.setPen(QPen(QColor(120, 100, 70, 16), 1))
    for _ in range(70):
        x = rnd.uniform(m + 24, w - m - 24)
        y = rnd.uniform(m + 24, h - m - 24)
        ln = rnd.uniform(6, 22)
        p.drawLine(QPointF(x, y), QPointF(x + ln, y))


def _bg_dark(p: QPainter, w: int, h: int, fmt: str) -> None:
    p.fillRect(0, 0, w, h, QColor("#14161c"))
    rg = QRadialGradient(QPointF(w * 0.75, h * 0.1), max(w, h) * 0.75)
    rg.setColorAt(0.0, QColor(46, 52, 70, 140))
    rg.setColorAt(1.0, QColor(20, 22, 28, 0))
    p.fillRect(0, 0, w, h, rg)
    m = round(min(w, h) * 0.035)
    p.setPen(QPen(QColor(216, 166, 87, 70), 2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(m, m, w - 2 * m, h - 2 * m), 8, 8)


def _sunrise_band(h: int, fmt: str) -> int:
    if fmt == "9:16":
        return int(h * 0.40)
    if fmt == "1:1":
        return int(h * 0.38)
    return int(h * 0.34)


def _bg_sunrise(p: QPainter, w: int, h: int, fmt: str) -> None:
    p.fillRect(0, 0, w, h, QColor("#fbf4e6"))
    band = _sunrise_band(h, fmt)
    p.save()
    p.setClipRect(QRectF(0, 0, w, band))
    g = QLinearGradient(0, 0, 0, band)
    g.setColorAt(0.0, QColor("#1c2752"))
    g.setColorAt(0.45, QColor("#6a4f8f"))
    g.setColorAt(0.78, QColor("#d97a63"))
    g.setColorAt(1.0, QColor("#f6bf85"))
    p.fillRect(0, 0, w, band, g)
    # звёзды в верхней части неба
    rnd = random.Random(23)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(26):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, band * 0.45)
        r = rnd.choice((1.2, 1.6, 2.0))
        p.setBrush(QColor(255, 245, 225, rnd.randint(50, 150)))
        p.drawEllipse(QPointF(x, y), r, r)
    # солнце у нижнего края полосы
    sx, sy = w * 0.5, band * 0.9
    r = min(w, band) * 0.24
    rg = QRadialGradient(QPointF(sx, sy), r * 2.6)
    rg.setColorAt(0.0, QColor(255, 236, 190, 235))
    rg.setColorAt(0.35, QColor(255, 205, 140, 150))
    rg.setColorAt(1.0, QColor(255, 180, 120, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rg)
    p.drawEllipse(QPointF(sx, sy), r * 2.6, r * 2.6)
    p.setBrush(QColor("#ffe9b8"))
    p.drawEllipse(QPointF(sx, sy), r, r)
    # горы — два слоя силуэтов
    for layer, color, height_k, seed, base_k in (
        (0, QColor("#3a2a55"), 0.46, 5, 0.10),
        (1, QColor("#231a3a"), 0.30, 9, 0.04),
    ):
        rnd = random.Random(seed)
        base = band - h * base_k
        path = QPainterPath()
        path.moveTo(0, h * 0.5)
        path.lineTo(0, base)
        x = 0.0
        while x < w:
            step = w / rnd.uniform(3.2, 5.2)
            nx = min(float(w), x + step)
            peak = base - rnd.uniform(0.55, 1.0) * bank_h(height_k, h)
            path.quadTo((x + nx) / 2.0, peak, nx, base + rnd.uniform(-h * 0.012, h * 0.02))
            x = nx
        path.lineTo(w, h * 0.5)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPath(path)
    p.restore()
    # тонкая линия на стыке полосы и бумаги
    p.setPen(QPen(QColor("#d9955c"), 3))
    p.drawLine(QPointF(0, band), QPointF(w, band))


def bank_h(k: float, h: int) -> float:
    """Высота пика горы относительно высоты открытки (с поправкой на формат)."""
    return h * k * 0.42


def _bg_emerald(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0.0, QColor("#0b3833"))
    g.setColorAt(0.55, QColor("#11544c"))
    g.setColorAt(1.0, QColor("#0d4038"))
    p.fillRect(0, 0, w, h, g)
    r = min(w, h)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for cx, cy, rad, alpha, width in (
        (w * 0.94, h * 0.06, r * 0.34, 75, 3),
        (w * 0.94, h * 0.06, r * 0.47, 36, 2),
        (w * 0.06, h * 0.95, r * 0.40, 65, 3),
        (w * 0.06, h * 0.95, r * 0.56, 30, 2),
    ):
        p.setPen(QPen(QColor(121, 209, 195, alpha), width))
        p.drawEllipse(QPointF(cx, cy), rad, rad)
    rg = QRadialGradient(QPointF(w * 0.9, h * 0.08), r * 0.55)
    rg.setColorAt(0.0, QColor(121, 209, 195, 46))
    rg.setColorAt(1.0, QColor(121, 209, 195, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rg)
    p.drawEllipse(QPointF(w * 0.9, h * 0.08), r * 0.55, r * 0.55)


def _bg_sky(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0.0, QColor("#9ec9ff"))
    g.setColorAt(0.55, QColor("#cfe0ff"))
    g.setColorAt(1.0, QColor("#ffe6d3"))
    p.fillRect(0, 0, w, h, g)

    def cloud(cx: float, cy: float, s: float, alpha: int) -> None:
        p.setBrush(QColor(255, 255, 255, alpha))
        p.drawEllipse(QPointF(cx, cy), s, s * 0.62)
        p.drawEllipse(QPointF(cx - s * 0.85, cy + s * 0.14), s * 0.62, s * 0.44)
        p.drawEllipse(QPointF(cx + s * 0.9, cy + s * 0.1), s * 0.7, s * 0.5)
        p.drawEllipse(QPointF(cx + s * 0.25, cy - s * 0.28), s * 0.56, s * 0.46)

    p.setPen(Qt.PenStyle.NoPen)
    r = min(w, h)
    for fx, fy, sc, al in (
        (0.16, 0.12, 0.11, 140),
        (0.86, 0.20, 0.14, 110),
        (0.72, 0.82, 0.16, 90),
        (0.20, 0.88, 0.12, 100),
    ):
        cloud(w * fx, h * fy, r * sc, al)


def _bg_sunset(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0.0, QColor("#150a2e"))
    g.setColorAt(0.42, QColor("#3b1450"))
    g.setColorAt(0.68, QColor("#6b2358"))
    g.setColorAt(0.84, QColor("#8a2e55"))
    g.setColorAt(0.93, QColor("#c9584a"))
    g.setColorAt(1.0, QColor("#f0955a"))
    p.fillRect(0, 0, w, h, g)
    r = min(w, h)
    # звёзды в верхней части неба
    rnd = random.Random(31)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(40):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h * 0.35)
        rad = rnd.choice((1.0, 1.4, 1.8))
        p.setBrush(QColor(255, 240, 220, rnd.randint(40, 130)))
        p.drawEllipse(QPointF(x, y), rad, rad)
    # солнце над горизонтом
    sx, sy = w * 0.5, h * 0.9
    rad = r * 0.17
    rg = QRadialGradient(QPointF(sx, sy), rad * 2.8)
    rg.setColorAt(0.0, QColor(255, 214, 150, 235))
    rg.setColorAt(0.35, QColor(255, 150, 110, 130))
    rg.setColorAt(1.0, QColor(255, 120, 100, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rg)
    p.drawEllipse(QPointF(sx, sy), rad * 2.8, rad * 2.8)
    p.setBrush(QColor("#ffe2ae"))
    p.drawEllipse(QPointF(sx, sy), rad, rad)
    # тёмные холмы у нижнего края
    for layer, color, seed, amp in (
        (0, QColor("#2a1038"), 5, 0.04),
        (1, QColor("#190a26"), 9, 0.028),
    ):
        rnd = random.Random(seed)
        base = h * (0.93 + layer * 0.03)
        path = QPainterPath()
        path.moveTo(0, h)
        path.lineTo(0, base)
        x = 0.0
        while x < w:
            step = w / rnd.uniform(3.0, 4.5)
            nx = min(float(w), x + step)
            path.quadTo(
                (x + nx) / 2,
                base - h * amp * rnd.uniform(0.4, 1.2),
                nx,
                base + rnd.uniform(-h * 0.005, h * 0.005),
            )
            x = nx
        path.lineTo(w, h)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPath(path)


def _bg_mountains(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, 0, h * 0.8)
    g.setColorAt(0.0, QColor("#a9d3f5"))
    g.setColorAt(0.55, QColor("#d7eafc"))
    g.setColorAt(1.0, QColor("#f6f2e8"))
    p.fillRect(0, 0, w, h, g)
    r = min(w, h)
    # солнце и свечение
    sx, sy = w * 0.78, h * 0.16
    rg = QRadialGradient(QPointF(sx, sy), r * 0.45)
    rg.setColorAt(0.0, QColor(255, 244, 214, 220))
    rg.setColorAt(0.4, QColor(255, 236, 190, 90))
    rg.setColorAt(1.0, QColor(255, 236, 190, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rg)
    p.drawEllipse(QPointF(sx, sy), r * 0.45, r * 0.45)
    p.setBrush(QColor("#fff3d4"))
    p.drawEllipse(QPointF(sx, sy), r * 0.055, r * 0.055)

    # облака
    def cloud(cx: float, cy: float, s: float, a: int) -> None:
        p.setBrush(QColor(255, 255, 255, a))
        p.drawEllipse(QPointF(cx, cy), s, s * 0.55)
        p.drawEllipse(QPointF(cx - s * 0.8, cy + s * 0.12), s * 0.58, s * 0.4)
        p.drawEllipse(QPointF(cx + s * 0.85, cy + s * 0.1), s * 0.65, s * 0.42)

    cloud(w * 0.2, h * 0.22, r * 0.085, 130)
    cloud(w * 0.86, h * 0.34, r * 0.07, 105)

    # горы: три слоя силуэтов (пониже в центре, повыше у краёв)
    for layer, color, seed, amp, base_k in (
        (0, QColor("#9bbdd9"), 5, 0.16, 0.86),
        (1, QColor("#6f99bf"), 11, 0.12, 0.88),
        (2, QColor("#3f6c98"), 17, 0.085, 0.90),
    ):
        rnd = random.Random(seed)
        base = h * base_k
        path = QPainterPath()
        path.moveTo(0, h)
        path.lineTo(0, base)
        x = 0.0
        while x < w:
            step = w / rnd.uniform(4.0, 6.5)
            nx = min(float(w), x + step)
            edge = abs(((x + step / 2) / w) - 0.5) * 2.0
            peak = base - h * amp * (0.3 + 1.0 * edge) * rnd.uniform(0.65, 1.0)
            path.quadTo((x + nx) / 2, peak, nx, base + rnd.uniform(-h * 0.008, h * 0.008))
            x = nx
        path.lineTo(w, h)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPath(path)


def _bg_forest(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0.0, QColor("#eef7f0"))
    g.setColorAt(0.55, QColor("#dcefe1"))
    g.setColorAt(0.8, QColor("#c2e0cb"))
    g.setColorAt(1.0, QColor("#a5cdb3"))
    p.fillRect(0, 0, w, h, g)
    r = min(w, h)
    # солнце сквозь туман
    sx, sy = w * 0.22, h * 0.16
    rg = QRadialGradient(QPointF(sx, sy), r * 0.4)
    rg.setColorAt(0.0, QColor(255, 250, 220, 170))
    rg.setColorAt(1.0, QColor(255, 250, 220, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(rg)
    p.drawEllipse(QPointF(sx, sy), r * 0.4, r * 0.4)
    # полосы тумана
    for fy, a, hk in ((0.68, 44, 0.05), (0.76, 58, 0.06), (0.84, 50, 0.07)):
        p.setBrush(QColor(255, 255, 255, a))
        p.drawRoundedRect(QRectF(-w * 0.1, h * fy, w * 1.2, h * hk), h * 0.03, h * 0.03)

    def fir(cx: float, base_y: float, height: float, half_w: float, color: QColor) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        top = base_y - height
        tiers = 4
        for i in range(tiers):
            t0 = i / tiers
            t1 = min(1.0, (i + 1) / tiers + 0.08)
            y_top = top + height * t0 * 0.9
            y_bot = top + height * t1 * 0.9
            w0 = half_w * (0.16 + 0.84 * (i / tiers) ** 0.9)
            w1 = half_w * (0.32 + 0.68 * ((i + 1) / tiers) ** 0.9)
            path = QPainterPath()
            path.moveTo(cx, y_top)
            path.lineTo(cx + w1, y_bot)
            path.lineTo(cx - w1, y_bot)
            path.closeSubpath()
            p.drawPath(path)
        p.fillRect(
            QRectF(cx - half_w * 0.08, base_y - height * 0.09, half_w * 0.16, height * 0.1),
            color,
        )

    # три ряда елей: дальние светлее, ближние темнее
    rnd = random.Random(41)
    for color, n, hmin, hmax, base_f, seed in (
        (QColor("#8fb7a1"), 16, 0.10, 0.16, 0.86, 1),
        (QColor("#5d8f78"), 13, 0.13, 0.19, 0.90, 2),
        (QColor("#2f6350"), 10, 0.16, 0.24, 0.97, 3),
    ):
        rnd = random.Random(seed)
        for i in range(n):
            cx = (i + rnd.uniform(0.15, 0.85)) / n * w
            hh = h * rnd.uniform(hmin, hmax)
            edge = abs(cx / w - 0.5) * 2.0
            hh *= 0.55 + 0.55 * edge
            fir(cx, h * base_f, hh, hh * rnd.uniform(0.22, 0.3), color)


def _bg_wave(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, w * 0.3, h)
    g.setColorAt(0.0, QColor("#0a2a55"))
    g.setColorAt(0.5, QColor("#124a86"))
    g.setColorAt(1.0, QColor("#1f6fa8"))
    p.fillRect(0, 0, w, h, g)
    r = min(w, h)
    rnd = random.Random(57)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(14):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h * 0.55)
        rad = rnd.uniform(r * 0.004, r * 0.014)
        p.setBrush(QColor(190, 232, 255, rnd.randint(18, 50)))
        p.drawEllipse(QPointF(x, y), rad, rad)
    # слои волн
    for base_k, color, alpha, amp, seed in (
        (0.75, "#3f97cc", 46, 0.04, 3),
        (0.82, "#2a7ab2", 120, 0.045, 7),
        (0.89, "#174f85", 255, 0.055, 11),
        (0.96, "#0d355f", 255, 0.045, 15),
    ):
        rnd = random.Random(seed)
        base = h * base_k
        path = QPainterPath()
        path.moveTo(0, h)
        path.lineTo(0, base)
        x = 0.0
        while x < w:
            step = w / rnd.uniform(2.2, 3.4)
            nx = min(float(w), x + step)
            path.quadTo((x + nx) / 2, base - h * amp * rnd.uniform(0.3, 1.0), nx, base)
            x = nx
        path.lineTo(w, h)
        path.closeSubpath()
        c = QColor(color)
        c.setAlpha(alpha)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawPath(path)


def _bg_kraft(p: QPainter, w: int, h: int, fmt: str) -> None:
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0.0, QColor("#cfae82"))
    g.setColorAt(1.0, QColor("#b98f5f"))
    p.fillRect(0, 0, w, h, g)
    rnd = random.Random(61)
    # волокна и крапинки крафтовой бумаги
    for _ in range(150):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        ln = rnd.uniform(8, 30)
        p.setPen(QPen(QColor(80, 50, 20, rnd.randint(10, 26)), 1))
        p.drawLine(QPointF(x, y), QPointF(x + ln, y + rnd.uniform(-1.5, 1.5)))
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(130):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        p.setBrush(QColor(70, 45, 20, rnd.randint(12, 34)))
        rad = rnd.uniform(1.0, 2.2)
        p.drawEllipse(QPointF(x, y), rad, rad)
    # рамка-строчка
    m = round(min(w, h) * 0.05)
    pen = QPen(QColor(94, 62, 30, 150), 2, Qt.PenStyle.DashLine)
    pen.setDashPattern([6, 4])
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(m, m, w - 2 * m, h - 2 * m), 10, 10)
    p.setPen(QPen(QColor(94, 62, 30, 60), 1))
    p.drawRoundedRect(QRectF(m + 10, m + 10, w - 2 * m - 20, h - 2 * m - 20), 8, 8)


def _bg_pastel(p: QPainter, w: int, h: int, fmt: str) -> None:
    p.fillRect(0, 0, w, h, QColor("#fdf7f4"))
    r = min(w, h)
    for fx, fy, color, rad_k in (
        (0.12, 0.12, "#ffd3e0", 0.55),
        (0.9, 0.1, "#d9d6ff", 0.6),
        (0.88, 0.9, "#c9eedd", 0.6),
        (0.1, 0.9, "#ffe1bf", 0.58),
        (0.5, 0.52, "#f3e2ff", 0.42),
    ):
        cx, cy = w * fx, h * fy
        rad = r * rad_k
        base = QColor(color)
        rg = QRadialGradient(QPointF(cx, cy), rad)
        c0 = QColor(base)
        c0.setAlpha(220)
        c1 = QColor(base)
        c1.setAlpha(110)
        c2 = QColor(base)
        c2.setAlpha(0)
        rg.setColorAt(0.0, c0)
        rg.setColorAt(0.7, c1)
        rg.setColorAt(1.0, c2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(rg)
        p.drawEllipse(QPointF(cx, cy), rad, rad)


# ───────────────────────────── дизайны ─────────────────────────────

DESIGNS: tuple[Design, ...] = (
    Design("night", "d_night", True, "#f2ead9", "#d9c79c", "#e7c46f", None, 0, True, _bg_night),
    Design("minimal", "d_minimal", True, "#262a2e", "#8a7d68", "#9c5a2e", "#d9c9a8", 210, False, _bg_minimal),
    Design("dark", "d_dark", True, "#eef0f4", "#b9a37c", "#d8a657", "#d8a657", 78, False, _bg_dark),
    Design("sunrise", "d_sunrise", True, "#2e2a33", "#8a7462", "#c46a3a", None, 0, False, _bg_sunrise),
    Design("emerald", "d_emerald", False, "#f1f5ea", "#a8d8c8", "#79d1c3", None, 0, True, _bg_emerald),
    Design("sky", "d_sky", False, "#1d2b4f", "#46598a", "#3b6fd8", "#3b6fd8", 70, False, _bg_sky),
    Design("sunset", "d_sunset", True, "#ffeede", "#f6d3a2", "#f2b872", None, 0, True, _bg_sunset),
    Design("mountains", "d_mountains", True, "#1e2f44", "#3f5f7e", "#3b7bb5", None, 0, True, _bg_mountains),
    Design("forest", "d_forest", True, "#1f3a2f", "#3f6a58", "#2f7a5f", None, 0, True, _bg_forest),
    Design("wave", "d_wave", False, "#f4faff", "#cfeaff", "#9fdcff", None, 0, True, _bg_wave),
    Design("kraft", "d_kraft", True, "#2c2014", "#5a4023", "#7a4a21", "#7a4a21", 95, False, _bg_kraft),
    Design("pastel", "d_pastel", False, "#3a2a44", "#7a6a8a", "#c06a9a", "#c06a9a", 80, False, _bg_pastel),
)
DESIGN_BY_ID: dict[str, Design] = {d.id: d for d in DESIGNS}


# ───────────────────────────── геометрия ─────────────────────────────

def _metrics(design_id: str, w: int, h: int, fmt: str) -> dict:
    if design_id in ("mountains", "forest"):
        # пейзаж внизу: подпись держим над горами/лесом
        if fmt == "9:16":
            return {
                "text": QRectF(140, 350, w - 280, 1130),
                "ref": QRectF(110, 1502, w - 220, 56),
                "ornament": QPointF(w / 2, 284),
                "quote_rect": None,
                "max_font": 84, "min_font": 26, "ref_font": 32, "line_height": 150,
            }
        if fmt == "1:1":
            return {
                "text": QRectF(128, 195, w - 256, 565),
                "ref": QRectF(96, 780, w - 192, 50),
                "ornament": QPointF(w / 2, 118),
                "quote_rect": None,
                "max_font": 70, "min_font": 24, "ref_font": 29, "line_height": 148,
            }
        return {
            "text": QRectF(250, 180, w - 500, 540),
            "ref": QRectF(180, 742, w - 360, 50),
            "ornament": QPointF(w / 2, 112),
            "quote_rect": None,
            "max_font": 62, "min_font": 22, "ref_font": 28, "line_height": 146,
        }

    if design_id == "sunset":
        # солнце внизу по центру: подпись держим выше него, на тёмном небе
        if fmt == "9:16":
            return {
                "text": QRectF(140, 360, w - 280, 985),
                "ref": QRectF(110, 1372, w - 220, 60),
                "ornament": QPointF(w / 2, 278),
                "quote_rect": None,
                "max_font": 82, "min_font": 26, "ref_font": 33, "line_height": 150,
            }
        if fmt == "1:1":
            return {
                "text": QRectF(128, 190, w - 256, 520),
                "ref": QRectF(96, 724, w - 192, 56),
                "ornament": QPointF(w / 2, 106),
                "quote_rect": None,
                "max_font": 70, "min_font": 24, "ref_font": 30, "line_height": 148,
            }
        return {
            "text": QRectF(250, 176, w - 500, 515),
            "ref": QRectF(180, 704, w - 360, 54),
            "ornament": QPointF(w / 2, 104),
            "quote_rect": None,
            "max_font": 62, "min_font": 22, "ref_font": 29, "line_height": 146,
        }

    if design_id == "sunrise":
        band = _sunrise_band(h, fmt)
        if fmt == "9:16":
            return {
                "text": QRectF(140, band + 78, w - 280, h - band - 78 - 165),
                "ref": QRectF(110, h - 138, w - 220, 58),
                "ornament": None,
                "quote_rect": None,
                "max_font": 78, "min_font": 24, "ref_font": 32, "line_height": 148,
            }
        if fmt == "1:1":
            return {
                "text": QRectF(128, band + 56, w - 256, h - band - 56 - 140),
                "ref": QRectF(96, h - 110, w - 192, 52),
                "ornament": None,
                "quote_rect": None,
                "max_font": 64, "min_font": 22, "ref_font": 29, "line_height": 146,
            }
        return {
            "text": QRectF(280, band + 58, w - 560, h - band - 58 - 130),
            "ref": QRectF(180, h - 106, w - 360, 50),
            "ornament": None,
            "quote_rect": None,
            "max_font": 58, "min_font": 22, "ref_font": 28, "line_height": 145,
        }

    if fmt == "9:16":
        return {
            "text": QRectF(140, 360, w - 280, 1150),
            "ref": QRectF(110, h - 310, w - 220, 60),
            "ornament": QPointF(w / 2, 278),
            "quote_rect": QRectF(64, 226, w - 128, 120),
            "quote_font": 126,
            "max_font": 86, "min_font": 26, "ref_font": 33, "line_height": 150,
        }
    if fmt == "1:1":
        return {
            "text": QRectF(128, 190, w - 256, 640),
            "ref": QRectF(96, h - 170, w - 192, 56),
            "ornament": QPointF(w / 2, 106),
            "quote_rect": QRectF(52, 58, w - 104, 110),
            "quote_font": 110,
            "max_font": 72, "min_font": 24, "ref_font": 30, "line_height": 148,
        }
    return {
        "text": QRectF(250, 176, w - 500, 600),
        "ref": QRectF(180, h - 166, w - 360, 54),
        "ornament": QPointF(w / 2, 104),
        "quote_rect": QRectF(96, 60, w - 192, 100),
        "quote_font": 96,
        "max_font": 64, "min_font": 22, "ref_font": 29, "line_height": 146,
    }


# ───────────────────────────── отрисовка текста ─────────────────────────────

def _build_doc(text: str, width: float, families: list[str], px: int, line_height: int) -> QTextDocument:
    doc = QTextDocument()
    doc.setDocumentMargin(0)
    doc.setDefaultFont(_font(families, px))
    opt = QTextOption(Qt.AlignmentFlag.AlignHCenter)
    opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    doc.setDefaultTextOption(opt)
    body = html.escape(text, quote=False)
    doc.setHtml(
        f'<div align="center" style="text-align:center; line-height:{line_height}%;">{body}</div>'
    )
    doc.setTextWidth(width)
    return doc


def _fit_text(
    text: str,
    rect: QRectF,
    families: list[str],
    max_px: int,
    min_px: int,
    line_height: int,
) -> tuple[QTextDocument, int, bool]:
    px = max_px
    doc = _build_doc(text, rect.width(), families, px, line_height)
    while px > min_px and doc.size().height() > rect.height():
        px = max(min_px, px - 2)
        doc = _build_doc(text, rect.width(), families, px, line_height)
    if doc.size().height() <= rect.height():
        return doc, px, False
    # даже минимальный размер не влез — обрезаем по словам
    words = text.split()
    if not words:
        return doc, px, False
    best_text = words[0]
    best_doc = _build_doc(best_text + " …", rect.width(), families, px, line_height)
    lo, hi = 1, len(words)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        candidate = " ".join(words[:mid]).rstrip(" ,.;:—-") + " …"
        d = _build_doc(candidate, rect.width(), families, px, line_height)
        if d.size().height() <= rect.height():
            lo = mid
            best_text = candidate
            best_doc = d
        else:
            hi = mid - 1
    return best_doc, px, True


def _draw_doc(p: QPainter, doc: QTextDocument, rect: QRectF, color: str) -> None:
    p.save()
    doc_h = doc.size().height()
    y = rect.top() + max(0.0, (rect.height() - doc_h) / 2.0)
    p.translate(rect.left(), y)
    p.setClipRect(QRectF(-2, -4, rect.width() + 4, rect.height() + 12))
    ctx = QAbstractTextDocumentLayout.PaintContext()
    ctx.palette.setColor(QPalette.ColorRole.Text, QColor(color))
    doc.documentLayout().draw(p, ctx)
    p.restore()


def _draw_ref(p: QPainter, text: str, rect: QRectF, families: list[str], px: int, color: str) -> None:
    size = px
    f = _font(families, size, letter_spacing=108)
    fm = QFontMetricsF(f)
    while size > 13 and fm.horizontalAdvance(text) > rect.width():
        size -= 1
        f = _font(families, size, letter_spacing=108)
        fm = QFontMetricsF(f)
    p.save()
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(rect, int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), text)
    p.restore()


def _draw_ornament(p: QPainter, cx: float, cy: float, color: str, scale: float) -> None:
    half = 64.0 * scale
    gap = 15.0 * scale
    p.save()
    p.setPen(QPen(QColor(color), max(2, round(2 * scale))))
    p.drawLine(QPointF(cx - half, cy), QPointF(cx - gap, cy))
    p.drawLine(QPointF(cx + gap, cy), QPointF(cx + half, cy))
    r = 6.0 * scale
    path = QPainterPath()
    path.moveTo(cx, cy - r)
    path.lineTo(cx + r, cy)
    path.lineTo(cx, cy + r)
    path.lineTo(cx - r, cy)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawPath(path)
    p.restore()


def _draw_quote(p: QPainter, rect: QRectF, families: list[str], color: str, alpha: int, px: int) -> None:
    p.save()
    p.setFont(_font(families, px, bold=True))
    c = QColor(color)
    c.setAlpha(alpha)
    p.setPen(c)
    p.drawText(rect, int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), "“")
    p.restore()


# ───────────────────────────── публичное API ─────────────────────────────

def render_postcard(design_id: str, fmt: str, text: str, reference: str) -> tuple[QImage, bool]:
    """Рисует открытку. Возвращает (изображение, был_ли_текст_сокращён)."""
    design = DESIGN_BY_ID.get(design_id) or DESIGNS[0]
    w, h = FORMATS.get(fmt, FORMATS["9:16"])
    image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor("#000000"))
    p = QPainter(image)
    try:
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        design.bg(p, w, h, fmt)
        m = _metrics(design.id, w, h, fmt)
        families = SERIF_FAMILIES if design.serif else SANS_FAMILIES
        scale = max(0.8, min(1.35, min(w, h) / 1080.0))
        if design.ornament and m["ornament"] is not None:
            _draw_ornament(p, m["ornament"].x(), m["ornament"].y(), design.accent_color, scale)
        if design.quote_color and m["quote_rect"] is not None:
            _draw_quote(
                p,
                m["quote_rect"],
                families,
                design.quote_color,
                design.quote_alpha,
                int(m.get("quote_font", 110)),
            )
        doc, _px, truncated = _fit_text(
            text,
            m["text"],
            families,
            m["max_font"],
            m["min_font"],
            m["line_height"],
        )
        _draw_doc(p, doc, m["text"], design.text_color)
        if reference:
            _draw_ref(p, reference, m["ref"], families, m["ref_font"], design.ref_color)
    finally:
        p.end()
    return image, truncated


def reference_range(verses: list[int]) -> str:
    """«16–18», «16, 18», «16» — компактная запись номеров стихов."""
    vs = sorted({int(v) for v in verses if int(v) > 0})
    if not vs:
        return ""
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
    return ", ".join(parts)
