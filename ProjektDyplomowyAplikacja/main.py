import sys
import ctypes
from pathlib import Path

from PyQt6.QtWidgets import QApplication  # type: ignore
from PyQt6.QtGui import QIcon  # type: ignore

from gui.main_window import MainWindow  # type: ignore
from gui.theme_manager import ThemeManager


def main():

    # Ustawienie identyfikatora aplikacji w systemie Windows
    if sys.platform == "win32":

        set_app_id = (
            ctypes.windll.shell32
            .SetCurrentProcessExplicitAppUserModelID
        )

        set_app_id.argtypes = [ctypes.c_wchar_p]
        set_app_id.restype = ctypes.c_long

        result = set_app_id(
            "ProjektDyp.SystemWalidacjiDanych"
        )

    app = QApplication(sys.argv)

    # Ustawienie nazwy aplikacji
    app.setApplicationName("System Walidacji Danych")
    app.setApplicationDisplayName("System Walidacji Danych")
    app.setOrganizationName("ProjektDyp")

    # Wczytanie istniejącej ikony
    icon_path = Path(__file__).resolve().parent / "assets" / "icon.ico"

    icon = QIcon(str(icon_path))

    app.setWindowIcon(icon)

    # Wczytanie zapamiętanego motywu przed utworzeniem okna
    ThemeManager.initialize()

    # Inicjalizacja głównego okna
    window = MainWindow()

    window.setWindowIcon(icon)

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()