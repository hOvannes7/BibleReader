"""Диалог «Открытка»: выбор дизайна и формата, живой предпросмотр,
сохранение в PNG/JPEG и копирование изображения в буфер обмена."""
from __future__ import annotations

import os
from typing import Optional

from PySide6.QtCore import QRectF, QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import i18n, icons, postcard, theme
from ..theme import Palette
from .common import SegmentedControl, ThemedDialog, set_button_icon


class DesignTile(QPushButton):
    """Плитка дизайна: миниатюра открытки + название, с рамкой у выбранной."""

    def __init__(self, design_id: str, name: str, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("DesignTile")
        self.setCheckable(True)
        self.setFixedSize(100, 100)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.design_id = design_id
        self._name = name
        self._palette = palette
        self._thumb: Optional[QImage] = None

    def set_thumbnail(self, img: QImage) -> None:
        self._thumb = img
        self.update()

    def enterEvent(self, event):  # noqa: N802
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):  # noqa: N802
        pal = self._palette
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = self.rect()
        if self.isChecked():
            p.setPen(QPen(QColor(pal.accent), 2))
            p.setBrush(QColor(pal.accent_soft))
            p.drawRoundedRect(QRectF(1.5, 1.5, r.width() - 3, r.height() - 3), 12, 12)
        elif self.underMouse():
            p.setPen(QPen(QColor(pal.border), 1.5))
            p.setBrush(QColor(pal.card))
            p.drawRoundedRect(QRectF(1.5, 1.5, r.width() - 3, r.height() - 3), 12, 12)
        box = QRectF(8, 7, r.width() - 16, 61)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal.card_hover))
        p.drawRoundedRect(box, 8, 8)
        if self._thumb is not None and not self._thumb.isNull():
            ratio = min(box.width() / self._thumb.width(), box.height() / self._thumb.height())
            tw = self._thumb.width() * ratio
            th = self._thumb.height() * ratio
            tx = box.x() + (box.width() - tw) / 2.0
            ty = box.y() + (box.height() - th) / 2.0
            target = QRectF(tx, ty, tw, th)
            path = QPainterPath()
            path.addRoundedRect(target, 5, 5)
            p.save()
            p.setClipPath(path)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(target, self._thumb)
            p.restore()
            p.setPen(QPen(QColor(255, 255, 255, 30), 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(target, 5, 5)
        f = QFont(self.font())
        f.setPixelSize(12)
        f.setBold(self.isChecked())
        p.setFont(f)
        p.setPen(QColor(pal.text if self.isChecked() else pal.text_dim))
        p.drawText(
            QRectF(0, 71, r.width(), 25),
            int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
            self._name,
        )
        p.end()


class PostcardPreview(QWidget):
    """Предпросмотр открытки: изображение вписывается по центру с лёгкой тенью."""

    def __init__(self, palette: Palette, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._image: Optional[QImage] = None
        self._palette = palette
        self.setMinimumSize(380, 380)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_image(self, image: Optional[QImage]) -> None:
        self._image = image
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        img = self._image
        if img is None or img.isNull():
            p.end()
            return
        r = self.rect().adjusted(14, 10, -14, -10)
        ratio = min(r.width() / img.width(), r.height() / img.height())
        tw = img.width() * ratio
        th = img.height() * ratio
        x = r.x() + (r.width() - tw) / 2.0
        y = r.y() + (r.height() - th) / 2.0
        target = QRectF(x, y, tw, th)
        # мягкая тень
        shadow = target.adjusted(-6, -2, 6, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 70 if self._palette.is_dark else 30))
        p.drawRoundedRect(shadow, 16, 16)
        path = QPainterPath()
        path.addRoundedRect(target, 12, 12)
        p.save()
        p.setClipPath(path)
        p.drawImage(target, img)
        p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 36 if self._palette.is_dark else 110), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(target, 12, 12)
        p.end()


class PostcardDialog(ThemedDialog):
    def __init__(
        self,
        text: str,
        reference: str,
        lang: str,
        palette: Palette,
        icon_id: str,
        file_slug: str,
        parent: Optional[QWidget] = None,
    ):
        self._text = text
        self._reference = reference
        self._lang = lang
        self._palette = palette
        self._slug = file_slug
        self._fmt = postcard.FORMAT_IDS[0]
        self._design_id = postcard.DESIGNS[0].id
        self._images: dict[str, QImage] = {}
        self._truncated: dict[str, bool] = {}
        self._tiles: dict[str, DesignTile] = {}
        self._last_dir: str = ""

        s = i18n.s(lang)
        super().__init__(palette, parent)
        self.setObjectName("PostcardDialog")
        self.setWindowTitle(s.postcard_title)
        self.setWindowIcon(icons.app_icon(icon_id))
        self.setModal(True)
        self.resize(1180 + 28, 830 + 28)
        self.setMinimumSize(940 + 28, 640 + 28)
        self.root_layout.addWidget(self.make_header(s.postcard_title))

        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.timeout.connect(lambda: self.feedback.setText(""))

        root = QHBoxLayout()
        root.setContentsMargins(20, 6, 20, 18)
        root.setSpacing(18)

        self.preview = PostcardPreview(palette, self.surface)
        root.addWidget(self.preview, 1)

        side_w = QWidget(self.surface)
        side_w.setFixedWidth(344)
        side = QVBoxLayout(side_w)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(10)

        self.ref_label = QLabel(reference, side_w)
        self.ref_label.setObjectName("Muted")
        self.ref_label.setWordWrap(True)
        side.addWidget(self.ref_label)

        side.addSpacing(4)
        fmt_lbl = QLabel(s.postcard_format, side_w)
        fmt_lbl.setObjectName("SectionLabel")
        side.addWidget(fmt_lbl)
        self.fmt_seg = SegmentedControl(list(postcard.FORMAT_IDS), side_w)
        self.fmt_seg.set_index(0)
        self.fmt_seg.changed.connect(self._on_fmt_changed)
        side.addWidget(self.fmt_seg)

        side.addSpacing(4)
        design_lbl = QLabel(s.postcard_design, side_w)
        design_lbl.setObjectName("SectionLabel")
        side.addWidget(design_lbl)
        grid = QGridLayout()
        grid.setSpacing(6)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        for i, design in enumerate(postcard.DESIGNS):
            tile = DesignTile(design.id, getattr(s, design.name_key), palette, side_w)
            tile.clicked.connect(lambda _=False, did=design.id: self._select_design(did))
            self._group.addButton(tile)
            grid.addWidget(tile, i // 3, i % 3)
            self._tiles[design.id] = tile
        side.addLayout(grid)

        self.note = QLabel(s.postcard_note_truncated, side_w)
        self.note.setObjectName("SearchHint")
        self.note.setWordWrap(True)
        self.note.setVisible(False)
        side.addWidget(self.note)

        side.addStretch(1)

        self.feedback = QLabel("", side_w)
        self.feedback.setObjectName("Muted")
        self.feedback.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.feedback.setWordWrap(True)
        side.addWidget(self.feedback)

        self.btn_copy = QPushButton(s.postcard_copy, side_w)
        self.btn_copy.setObjectName("PillBtn")
        self.btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        set_button_icon(self.btn_copy, "copy", palette.text, 16)
        self.btn_copy.clicked.connect(self._copy)
        side.addWidget(self.btn_copy)

        self.btn_save = QPushButton(s.postcard_save, side_w)
        self.btn_save.setObjectName("AccentBtn")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self._save)
        side.addWidget(self.btn_save)

        root.addWidget(side_w, 0)
        self.root_layout.addLayout(root, 1)

        self._render_all()
        self._select_design(self._design_id, initial=True)

    # ── рендер ──
    def _render_all(self) -> None:
        thumb_size = QSize(200, 200)
        for design in postcard.DESIGNS:
            img, truncated = postcard.render_postcard(
                design.id, self._fmt, self._text, self._reference
            )
            self._images[design.id] = img
            self._truncated[design.id] = truncated
            tile = self._tiles.get(design.id)
            if tile is not None:
                tile.set_thumbnail(
                    img.scaled(
                        thumb_size,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )

    def _select_design(self, design_id: str, initial: bool = False) -> None:
        if design_id not in self._images:
            return
        self._design_id = design_id
        tile = self._tiles.get(design_id)
        if tile is not None and not tile.isChecked():
            tile.setChecked(True)
        self.preview.set_image(self._images.get(design_id))
        self.note.setVisible(bool(self._truncated.get(design_id, False)))
        if not initial:
            self.feedback.setText("")

    def _on_fmt_changed(self, idx: int) -> None:
        if idx < 0 or idx >= len(postcard.FORMAT_IDS):
            return
        fmt = postcard.FORMAT_IDS[idx]
        if fmt == self._fmt:
            return
        self._fmt = fmt
        self._render_all()
        self._select_design(self._design_id, initial=True)

    # ── действия ──
    def _current_image(self) -> Optional[QImage]:
        return self._images.get(self._design_id)

    def _flash(self, text: str) -> None:
        self.feedback.setText(text)
        self._feedback_timer.start(3500)

    def _copy(self) -> None:
        img = self._current_image()
        if img is None:
            return
        QApplication.clipboard().setImage(img)
        self._flash(i18n.s(self._lang).postcard_copied)

    def _save(self) -> None:
        s = i18n.s(self._lang)
        img = self._current_image()
        if img is None:
            return
        if not self._last_dir:
            pics = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
            self._last_dir = pics or os.path.expanduser("~")
        default_name = f"{s.postcard_file}-{self._slug}-{self._fmt.replace(':', 'x')}.png"
        path, _ = QFileDialog.getSaveFileName(
            self,
            s.postcard_save_title,
            os.path.join(self._last_dir, default_name),
            "PNG (*.png);;JPEG (*.jpg *.jpeg)",
        )
        if not path:
            return
        lower = path.lower()
        if not lower.endswith((".png", ".jpg", ".jpeg")):
            path += ".png"
            lower = path.lower()
        is_jpeg = lower.endswith((".jpg", ".jpeg"))
        try:
            ok = img.save(path, "JPEG" if is_jpeg else "PNG", 94) if is_jpeg else img.save(path, "PNG")
        except Exception:
            ok = False
        if ok:
            self._last_dir = os.path.dirname(path)
            self._flash(i18n.fill(s.postcard_saved, name=os.path.basename(path)))
        else:
            self._flash(i18n.fill(s.postcard_save_error, e=os.path.basename(path)))
