from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QListWidget,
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

        item = QListWidgetItem(
            self.get_description(error)
        )

        # Przechowywanie szczegółów błędu
        item.setData(
            Qt.ItemDataRole.UserRole,
            error
        )

        self.errors.addItem(item)

    # Przygotowanie opisu zgłoszenia
    def get_description(self, error):

        description = error["error_text"]

        if error["row"] is not None:
            description += f" | Rekord: {error['row']}"

        if error["column"] is not None:
            description += f" | Kolumna: {error['column']}"

        if error["status"] != "Oczekuje na weryfikację":
            description += f" | {error['status']}"

        return description

    # Aktualizacja statusu zgłoszenia
    def update_error(
        self,
        selected_error,
        status,
        new_value=None
    ):

        for i in range(self.errors.count()):

            item = self.errors.item(i)

            error = item.data(
                Qt.ItemDataRole.UserRole
            )

            if error == selected_error:

                error["status"] = status
                error["new_value"] = new_value

                # Aktualizacja zapisanych informacji
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    error
                )

                # Aktualizacja opisu na liście
                item.setText(
                    self.get_description(error)
                )

                return True

        return False

    # Przekazanie szczegółów wybranego błędu
    def error_clicked(self, item):

        error = item.data(
            Qt.ItemDataRole.UserRole
        )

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

        except (OSError, ValueError) as error:

            QMessageBox.critical(
                self,
                "Błąd eksportu",
                f"Nie udało się zapisać raportu:\n{error}"
            )

            return

        # Potwierdzenie zapisu
        QMessageBox.information(
            self,
            "Eksport zakończony",
            f"Raport błędów został zapisany:\n{path}"
        )
