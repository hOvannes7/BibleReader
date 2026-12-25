"""Точка входа читалки Библии."""
from __future__ import annotations

import sys


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ru.bible-reader.python")
        except Exception:
            pass

    from PySide6.QtGui import QFont, QFontDatabase
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setApplicationName("Bible Reader")
    app.setOrganizationName("bible-reader")
    app.setStyle("Fusion")

    from bible_reader import icons

    assets = icons.ASSETS_DIR
    for name in ("pt-serif-regular.ttf", "pt-serif-bold.ttf"):
        p = assets / name
        if p.exists():
            QFontDatabase.addApplicationFont(str(p))

    font = QFont()
    font.setFamilies(["Segoe UI", "Microsoft YaHei UI", "Sylfaen", "Noto Sans", "Arial"])
    font.setPixelSize(13)
    app.setFont(font)

    from bible_reader.app import MainWindow

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
