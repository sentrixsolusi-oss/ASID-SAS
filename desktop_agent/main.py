import sys

from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
    QSystemTrayIcon
)

from config import (
    APP_NAME,
    DEVICE_TOKEN
)

from tray_app import SecurityAgent


def main():

    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)

    app.setQuitOnLastWindowClosed(False)

    if not DEVICE_TOKEN:

        QMessageBox.critical(
            None,
            "SAS Configuration Error",
            "SAS_DEVICE_TOKEN is not configured."
        )

        return 1

    if not QSystemTrayIcon.isSystemTrayAvailable():

        QMessageBox.critical(
            None,
            "SAS System Error",
            "Windows System Tray is not available."
        )

        return 1

    window = SecurityAgent()

    if "--show" in sys.argv:

        window.show()

    else:

        window.hide()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())