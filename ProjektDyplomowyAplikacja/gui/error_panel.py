from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QFileDialog, QMessageBox, QCheckBox )  # type: ignore

from PyQt6.QtCore import Qt, pyqtSignal  # type: ignore
from datetime import datetime

from utils.report_logger import export_errors_report


class ErrorPanel(QWidget):

    error_selected = pyqtSignal(dict)

    def __init__(self):
        super().__init__()

        # Inicjalizacja panelu
        layout = QVBoxLayout(self)

        layout.addWidget(
            QLabel("Znalezione błędy")
        )

        # Wyświetlanie zaakceptowanych zgłoszeń
        self.show_accepted_checkbox = QCheckBox(
            "Pokaż zaakceptowane zgłoszenia"
        )

        self.show_accepted_checkbox.setChecked(False)

        layout.addWidget(
            self.show_accepted_checkbox
        )

        # Lista znalezionych błędów
        self.errors = QListWidget()

        self.errors.itemDoubleClicked.connect(
            self.error_clicked
        )

        layout.addWidget(self.errors)

        # Obsługa widoczności zaakceptowanych zgłoszeń
        self.show_accepted_checkbox.toggled.connect(
            self.update_error_visibility
        )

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

        self.add_error_item(error)

    # Dodawanie zgłoszenia do listy
    def add_error_item(self, error):

        item = QListWidgetItem(
            self.get_description(error)
        )

        # Przechowywanie szczegółów zgłoszenia
        item.setData(
            Qt.ItemDataRole.UserRole,
            error
        )

        self.errors.addItem(item)

        # Ustawienie widoczności zgłoszenia
        item.setHidden(
            error["status"] == "Uznano za poprawne"
            and not self.show_accepted_checkbox.isChecked()
        )

    # Wyświetlanie kompletnej listy zgłoszeń
    def set_errors(self, errors):

        self.errors.setUpdatesEnabled(False)

        try:

            self.errors.clear()

            for error in errors:

                self.add_error_item(error)

        finally:

            self.errors.setUpdatesEnabled(True)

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

    # Aktualizacja widoczności zaakceptowanych zgłoszeń
    def update_error_visibility(self):

        show_accepted = (
            self.show_accepted_checkbox.isChecked()
        )

        for i in range(self.errors.count()):

            item = self.errors.item(i)

            error = item.data(
                Qt.ItemDataRole.UserRole
            )

            accepted = (
                error["status"] == "Uznano za poprawne"
            )

            item.setHidden(
                accepted and not show_accepted
            )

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

                # Aktualizacja statusu i nowej wartości
                error["status"] = status
                error["new_value"] = new_value

                # Aktualizacja zapisanych informacji
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    error
                )

                # Aktualizacja opisu zgłoszenia
                item.setText(
                    self.get_description(error)
                )

                # Aktualizacja widoczności zgłoszenia
                item.setHidden(
                    status == "Uznano za poprawne"
                    and not self.show_accepted_checkbox.isChecked()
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

    # Pobieranie informacji o wszystkich zgłoszeniach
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

        dialog.setWindowTitle(
            "Zapisz raport błędów"
        )

        dialog.setAcceptMode(
            QFileDialog.AcceptMode.AcceptSave
        )

        dialog.setNameFilter(
            "Pliki CSV (*.csv)"
        )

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