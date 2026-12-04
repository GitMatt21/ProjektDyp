from PyQt6.QtWidgets import (QWidget,  QVBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QFileDialog, QMessageBox )  # type: ignore

from PyQt6.QtCore import Qt, pyqtSignal  # type: ignore
from datetime import datetime

from utils.report_logger import export_errors_report


class ErrorPanel(QWidget):

    error_selected = pyqtSignal(dict)

    def __init__(self):
        super().__init__()

        # Inicjalizacja panelu
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Znalezione błędy"))

        # Lista znalezionych błędów
        self.errors = QListWidget()

        self.errors.itemDoubleClicked.connect(
            self.error_clicked
        )

        layout.addWidget(self.errors)

        # Przycisk eksportowania raportu
        self.export_button = QPushButton(
            "Eksportuj raport błędów"
        )

        self.export_button.clicked.connect(
            self.export_report
        )

        layout.addWidget(self.export_button)

    # Dodawanie znalezionego błędu
    def add_error(
        self,
        error_text,
        row=None,
        column=None,
        current_value=None
    ):

        error = {
            "error_text": error_text,
            "row": row,
            "column": column,
            "current_value": current_value,
            "new_value": None,
            "status": "Oczekuje na weryfikację"
        }

        # Przygotowanie opisu błędu
        description = error_text

        if row is not None:
            description += f" | Rekord: {row}"

        if column is not None:
            description += f" | Kolumna: {column}"

        item = QListWidgetItem(description)

        # Przechowywanie szczegółów błędu
        item.setData(
            Qt.ItemDataRole.UserRole,
            error
        )

        self.errors.addItem(item)

    # Przekazanie szczegółów wybranego błędu
    def error_clicked(self, item):
        error = item.data(Qt.ItemDataRole.UserRole)

        if isinstance(error, dict):
            self.error_selected.emit(error)

    # Pobieranie informacji o wszystkich błędach
    def get_errors(self):
        return [
            self.errors.item(i).data(
                Qt.ItemDataRole.UserRole
            )
            for i in range(self.errors.count())
        ]

    # Eksport raportu błędów
    def export_report(self):

        errors = self.get_errors()

        if not errors:
            QMessageBox.information(
                self,
                "Brak błędów",
                "Brak błędów na liście do eksportu."
            )
            return

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        default_name = f"raport_bledow_{timestamp}.csv"

        # Wybór lokalizacji zapisu
        dialog = QFileDialog(self)

        dialog.setWindowTitle("Zapisz raport błędów")

        dialog.setAcceptMode(
            QFileDialog.AcceptMode.AcceptSave
        )

        dialog.setNameFilter("Pliki CSV (*.csv)")
        dialog.setDefaultSuffix("csv")
        dialog.selectFile(default_name)

        if not dialog.exec():
            return

        path = dialog.selectedFiles()[0]

        # Generowanie raportu
        try:
            export_errors_report(path, errors)

        except (OSError, ValueError) as e:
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
            f"Raport błędów został zapisany:\n{path}"
        )
