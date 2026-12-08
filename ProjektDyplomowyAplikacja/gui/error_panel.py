from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QFileDialog, QMessageBox, QCheckBox)  # type: ignore

from PyQt6.QtCore import Qt, pyqtSignal  # type: ignore
from datetime import datetime

from gui.custom_widgets import IndicatorCheckBox

from utils.report_logger import export_errors_report

from data.error_history import (
    PENDING,
    MODIFIED,
    ACCEPTED
)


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
        self.show_accepted_checkbox = IndicatorCheckBox(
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

        # Obsługa każdej zmiany stanu checkboxa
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
            "status": PENDING
        }

        self.add_error_item(error)

    # Dodawanie zgłoszenia do listy
    def add_error_item(self, error):

        item = QListWidgetItem(
            self.get_description(error)
        )

        item.setData(
            Qt.ItemDataRole.UserRole,
            error
        )

        self.errors.addItem(item)

        # Ustawianie widoczności nowego zgłoszenia
        self.apply_item_visibility(
            item,
            self.show_accepted_checkbox.isChecked()
        )

    # Wyświetlanie kompletnej historii
    def set_errors(self, errors):

        self.errors.setUpdatesEnabled(False)

        try:

            self.errors.clear()

            for error in errors:

                self.add_error_item(error)

        finally:

            self.errors.setUpdatesEnabled(True)

        # Przywrócenie właściwej widoczności zgłoszeń
        self.update_error_visibility(
            self.show_accepted_checkbox.isChecked()
        )

    # Przygotowanie opisu zgłoszenia
    def get_description(self, error):

        description = error["error_text"]

        if error["row"] is not None:

            description += f" | Rekord: {error['row']}"

        if error["column"] is not None:

            description += f" | Kolumna: {error['column']}"

        if error["status"] != PENDING:

            description += f" | {error['status']}"

        # Oznaczanie historycznych modyfikacji
        if (
            error["status"] == MODIFIED
            and not error.get("active", True)
        ):

            description += " (historia)"

        return description

    # Ustawianie widoczności pojedynczego zgłoszenia
    def apply_item_visibility(
        self,
        item,
        show_accepted
    ):

        error = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not isinstance(error, dict):

            return

        accepted = (
            error["status"] == ACCEPTED
        )

        # Ukrywanie wyłącznie zaakceptowanych zgłoszeń
        item.setHidden(
            accepted and not show_accepted
        )

    # Aktualizacja widoczności wszystkich zgłoszeń
    def update_error_visibility(self, checked):

        self.errors.setUpdatesEnabled(False)

        try:

            for i in range(self.errors.count()):

                item = self.errors.item(i)

                self.apply_item_visibility(
                    item,
                    checked
                )

        finally:

            self.errors.setUpdatesEnabled(True)

        # Odświeżenie widoku listy
        self.errors.viewport().update()

    # Aktualizacja statusu zgłoszenia
    def update_error(
        self,
        selected_error,
        status,
        new_value=None
    ):

        selected_id = selected_error.get(
            "history_id"
        )

        for i in range(self.errors.count()):

            item = self.errors.item(i)

            error = item.data(
                Qt.ItemDataRole.UserRole
            )

            # Rozpoznawanie zgłoszenia na podstawie identyfikatora
            if selected_id is not None:

                matches = (
                    error.get("history_id") == selected_id
                )

            else:

                matches = error == selected_error

            if not matches:

                continue

            # Aktualizacja statusu zgłoszenia
            error["status"] = status

            # Zachowanie ostatniej zmodyfikowanej wartości
            if new_value is not None:

                error["new_value"] = new_value

            # Określenie możliwości dalszej edycji
            error["active"] = status in (
                PENDING,
                MODIFIED
            )

            # Zapamiętywanie decyzji użytkownika
            error["acceptance_active"] = (
                status == ACCEPTED
            )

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
            self.apply_item_visibility(
                item,
                self.show_accepted_checkbox.isChecked()
            )

            self.errors.viewport().update()

            return True

        return False

    # Przekazanie szczegółów wybranego zgłoszenia
    def error_clicked(self, item):

        error = item.data(
            Qt.ItemDataRole.UserRole
        )

        if isinstance(error, dict):

            self.error_selected.emit(error)

    # Pobieranie wszystkich zgłoszeń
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

        try:

            if not dialog.exec():

                return

            path = dialog.selectedFiles()[0]

        finally:

            dialog.deleteLater()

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
