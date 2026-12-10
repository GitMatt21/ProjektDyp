from PyQt6.QtCore import QSettings, Qt  # type: ignore
from PyQt6.QtWidgets import QApplication  # type: ignore


class ThemeManager:

    @staticmethod
    def get_theme():

        settings = QSettings(
            "ProjektDyp",
            "SystemWalidacjiDanych"
        )

        theme = settings.value(
            "appearance/theme",
            "light"
        )

        return theme if theme in ("light", "dark") else "light"

    @staticmethod
    def initialize():

        # Wczytanie zapamiętanego motywu
        ThemeManager.apply_theme(
            ThemeManager.get_theme()
        )

    @staticmethod
    def apply_theme(theme):

        if theme not in ("light", "dark"):
            raise ValueError("Nieznany motyw aplikacji.")

        app = QApplication.instance()

        # Zmiana motywu z zachowaniem natywnego stylu
        app.styleHints().setColorScheme(
            Qt.ColorScheme.Dark
            if theme == "dark"
            else Qt.ColorScheme.Light
        )

        # Zapamiętanie wybranego motywu
        settings = QSettings(
            "ProjektDyp",
            "SystemWalidacjiDanych"
        )

        settings.setValue(
            "appearance/theme",
            theme
        )

        settings.sync()

    @staticmethod
    def toggle_theme():

        theme = (
            "light"
            if ThemeManager.get_theme() == "dark"
            else "dark"
        )

        ThemeManager.apply_theme(theme)