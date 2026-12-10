from PyQt6.QtWidgets import (QToolBar, QPushButton, QLabel,
    QComboBox, QWidget, QSizePolicy)  # type: ignore

from PyQt6.QtGui import QFont  # type: ignore

from gui.theme_manager import ThemeManager


class Toolbar(QToolBar):

    def __init__(self, parent=None):
        super().__init__("Opcje", parent)

        # Przycisk wczytywania zbioru
        self.load_button = QPushButton("Wczytaj")
        self.addWidget(self.load_button)

        # Przycisk zapisywania zmodyfikowanego zbioru
        self.save_button = QPushButton("Zapisz")
        self.save_button.setEnabled(False)
        self.addWidget(self.save_button)

        self.addSeparator()
        self.addWidget(QLabel("Model:"))

        # Wybór modelu analizy
        self.model_select = QComboBox()

        self.model_select.addItems([
            "Random Forest",
            "Logistic Regression",
            "Isolation Forest"
        ])

        self.addWidget(self.model_select)
        self.addSeparator()

        # Konfiguracja reguł walidacji
        self.validation_button = QPushButton("Reguły walidacji")
        self.addWidget(self.validation_button)

        # Ustawienia aktywnego uczenia
        self.active_learning_button = QPushButton("Active Learning")
        self.addWidget(self.active_learning_button)

        # Rozpoczęcie analizy
        self.start_button = QPushButton("Rozpocznij")
        self.addWidget(self.start_button)

        self.addSeparator()

        # Element rozszerzający pasek narzędzi
        spacer = QWidget()

        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred
        )

        self.addWidget(spacer)

        # Wyświetlanie kandydatów do weryfikacji
        self.candidates_button = QPushButton("Kandydaci")
        self.candidates_button.setEnabled(False)
        self.addWidget(self.candidates_button)

        # Przycisk statystyk
        self.statistics_button = QPushButton("Statystyki")
        self.addWidget(self.statistics_button)

        # Przycisk zmiany motywu aplikacji
        self.theme_button = QPushButton()

        # Rozmiar przycisku zmiany motywu
        theme_button_width = 32
        theme_button_height = 26
        theme_icon_size = 12

        self.theme_button.setFixedSize(
            theme_button_width,
            theme_button_height
        )

        self.theme_button.setFont(
            QFont("Segoe UI Symbol", theme_icon_size)
        )

        self.theme_button.clicked.connect(self.toggle_theme)

        self.update_theme_button()
        self.addWidget(self.theme_button)

        # Przycisk wyjścia
        self.exit_button = QPushButton("Wyjdź")
        self.addWidget(self.exit_button)

    # Pobieranie wybranego modelu
    def get_selected_model(self):
        return self.model_select.currentText()

    # Aktualizacja symbolu i opisu przycisku
    def update_theme_button(self):
        dark = ThemeManager.get_theme() == "dark"

        self.theme_button.setText("☀" if dark else "☾")

        description = (
            "Przełącz na motyw jasny"
            if dark
            else "Przełącz na motyw ciemny"
        )

        self.theme_button.setToolTip(description)
        self.theme_button.setAccessibleName(description)

    # Przełączanie motywu bez zmiany stanu aplikacji
    def toggle_theme(self):
        ThemeManager.toggle_theme()
        self.update_theme_button()