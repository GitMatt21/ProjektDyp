from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel  # type: ignore


class Visualization(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()

        layout.addWidget(QLabel("Panel wizualizacji / statystyk modelu"))

        layout.addWidget(QLabel(
            """
Przykładowe informacje:

Dokładność modelu: 82%
Liczba wykrytych błędów: 3
Najbardziej niepewna próbka: linia 34
"""
        ))

        self.setLayout(layout)