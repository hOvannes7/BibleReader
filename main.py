"""Точка входа читалки Библии."""
from __future__ import annotations

import sys
from pathlib import Path


def _show_splash(app):
    """Показывает готовую заставку по центру экрана с курсором."""
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtGui import QCursor, QPixmap
    from PySide6.QtWidgets import QSplashScreen

    width, height = 480, 320
    screen = app.screenAt(QCursor.pos()) or app.primaryScreen()
    ratio = screen.devicePixelRatio()
    pix = QPixmap(str(Path(__file__).resolve().parent / "assets" / "splash.png")).scaled(
        round(width * ratio), round(height * ratio),
        Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation,
    )
    pix.setDevicePixelRatio(ratio)

    splash = QSplashScreen(screen, pix)
    splash.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)  # скруглённые углы
    splash.move(screen.geometry().center() - QRect(0, 0, width, height).center())
    splash.show()
    app.processEvents()
    return splash


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ru.bible-reader.python")
        except Exception:
            pass

    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFont, QFontDatabase
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setApplicationName("Bible Reader")
    app.setOrganizationName("bible-reader")
    app.setStyle("Fusion")

    splash = _show_splash(app)

    from bible_reader import icons

    assets = icons.ASSETS_DIR
    for name in ("pt-serif-regular.ttf", "pt-serif-bold.ttf"):
        p = assets / name
        if p.exists():
            QFontDatabase.addApplicationFont(str(p))
    # UI-шрифт Inter (OFL): лежит в assets/fonts рядом с PT Serif
    fonts_dir = assets / "fonts"
    if fonts_dir.exists():
        for p in sorted(fonts_dir.glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(p))

    font = QFont()
    font.setFamilies(
        ["Inter Variable Text", "Inter Variable", "Segoe UI", "Microsoft YaHei UI", "Sylfaen", "Noto Sans", "Arial"]
    )
    font.setPixelSize(13)
    app.setFont(font)

    from bible_reader.app import MainWindow

    win = MainWindow()
    win.show()

    QTimer.singleShot(0, lambda: splash.finish(win))
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
