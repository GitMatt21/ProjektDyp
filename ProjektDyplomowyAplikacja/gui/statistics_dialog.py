from PyQt6.QtWidgets import (  QDialog,  QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QPushButton, QFileDialog, QMessageBox )  # type: ignore

from PyQt6.QtCore import Qt  # type: ignore
from datetime import datetime
from pathlib import Path

from utils.statistics_report import (
    STATISTICS_FIELDS,
    format_statistics_value,
    export_statistics_report,
    export_statistics_csv
)


class StatisticsDialog(QDialog):

    def __init__(
        self,
        previous_statistics=None,
        latest_statistics=None,
        parent=None
    ):
        super().__init__(parent)

        self.setWindowTitle("Statystyki modelu")
        self.setMinimumSize(760, 340)
        self.setModal(True)

        # Przechowywanie statystyk
        self.previous_statistics = previous_statistics
        self.latest_statistics = latest_statistics

        # Główny layout
        layout = QVBoxLayout(self)

        # Poziomy layout statystyk
        statistics_layout = QHBoxLayout()

        # Ostatnie statystyki
        previous_panel = self.create_statistics_panel(
            "Ostatnie statystyki",
            self.previous_statistics
        )

        # Najnowsze statystyki
        latest_panel = self.create_statistics_panel(
            "Najnowsze statystyki",
            self.latest_statistics
        )

        statistics_layout.addWidget(latest_panel, 1)
        statistics_layout.addWidget(previous_panel, 1)

        layout.addLayout(statistics_layout)

        # Przyciski
        button_layout = QHBoxLayout()

        self.export_button = QPushButton("Eksportuj raport")
        self.close_button = QPushButton("Zamknij")

        self.export_button.clicked.connect(self.export_report)
        self.close_button.clicked.connect(self.accept)

        # Blokada eksportu w przypadku braku statystyk
        self.export_button.setEnabled(
            bool(
                self.previous_statistics
                or self.latest_statistics
            )
        )

        button_layout.addStretch()
        button_layout.addWidget(self.export_button)
        button_layout.addWidget(self.close_button)
        button_layout.addStretch()

        layout.addLayout(button_layout)

    # Tworzenie panelu statystyk
    def create_statistics_panel(self, title, statistics):

        panel = QGroupBox(title)
        form_layout = QFormLayout(panel)

        statistics = statistics or {}

        for label, key in STATISTICS_FIELDS:

            display_value = format_statistics_value(
                key, statistics.get(key)
            )

            value_label = QLabel(display_value)

            value_label.setTextFormat(
                Qt.TextFormat.PlainText
            )

            value_label.setWordWrap(True)

            form_layout.addRow(label, value_label)

        if not statistics:
            status_label = QLabel("Brak wyników analizy")
            form_layout.addRow(status_label)

        return panel

    # Eksport raportu statystyk
    def export_report(self):

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        default_name = f"raport_statystyk_{timestamp}"

        # Wybór lokalizacji i formatu zapisu
        dialog = QFileDialog(self)

        dialog.setWindowTitle("Zapisz raport statystyk")

        dialog.setAcceptMode(
            QFileDialog.AcceptMode.AcceptSave
        )

        dialog.setNameFilters([
            "Pliki tekstowe (*.txt)",
            "Pliki CSV (*.csv)"
        ])

        dialog.setDefaultSuffix("txt")

        # Zmiana rozszerzenia po wybraniu formatu
        dialog.filterSelected.connect(
            lambda selected_filter: dialog.setDefaultSuffix(
                "csv" if selected_filter == "Pliki CSV (*.csv)"
                else "txt"
            )
        )

        dialog.selectFile(default_name)

        if not dialog.exec():
            return

        path = dialog.selectedFiles()[0]

        extension = Path(path).suffix.lower()

        # Eksport raportu w wybranym formacie
        try:

            if extension == ".csv":
                export_statistics_csv(
                    path,
                    self.previous_statistics,
                    self.latest_statistics
                )

            elif extension == ".txt":
                export_statistics_report(
                    path,
                    self.previous_statistics,
                    self.latest_statistics
                )

            else:
                raise ValueError(
                    "Nieobsługiwany format raportu."
                )

        except (OSError, ValueError, TypeError) as e:
            QMessageBox.critical(
                self,
                "Błąd eksportu",
                f"Nie udało się zapisać raportu:\n{e}"
            )
            return

        # Potwierdzenie zapisu
        QMessageBox.information(
            self,
            "Eksport zakończony",
            f"Raport został zapisany:\n{path}"
        )
