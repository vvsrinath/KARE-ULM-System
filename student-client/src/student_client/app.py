from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from student_client.branding import FULL_NAME, LOGO_PATH, SHORT_NAME


def run_app(config_file: Path | None = None, *, kiosk: bool = False) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(SHORT_NAME)
    app.setApplicationDisplayName(FULL_NAME)
    app.setOrganizationName("KARE ULM")
    if LOGO_PATH.exists():
        app.setWindowIcon(QIcon(str(LOGO_PATH)))

    from student_client.ui.main_window import MainWindow

    window = MainWindow(config_file)
    if kiosk:
        window.showFullScreen()
    else:
        window.show()
    return app.exec()
