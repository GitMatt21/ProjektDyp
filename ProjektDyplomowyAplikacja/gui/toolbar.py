from PyQt6.QtWidgets import (QToolBar, QPushButton, QLabel, QComboBox,
    QWidget, QSizePolicy)  # type: ignore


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
        self.validation_button = QPushButton(
            "Reguły walidacji"
        )

        self.addWidget(self.validation_button)

        # Ustawienia aktywnego uczenia
        self.active_learning_button = QPushButton(
            "Active Learning"
        )

        self.addWidget(
            self.active_learning_button
        )

        # Rozpoczęcie analizy
        self.start_button = QPushButton(
            "Rozpocznij"
        )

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
        self.candidates_button = QPushButton(
            "Kandydaci"
        )
        self.candidates_button.setEnabled(False)
        self.addWidget(self.candidates_button)

        # Przycisk statystyk
        self.statistics_button = QPushButton(
            "Statystyki"
        )

        self.addWidget(self.statistics_button)

        # Przycisk wyjścia
        self.exit_button = QPushButton("Wyjdź")

        self.addWidget(self.exit_button)

    # Pobieranie wybranego modelu
    def get_selected_model(self):

        return self.model_select.currentText()
