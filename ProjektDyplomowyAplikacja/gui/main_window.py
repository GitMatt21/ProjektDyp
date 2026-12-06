from PyQt6.QtWidgets import QMainWindow, QSplitter, QMessageBox  # type: ignore

from PyQt6.QtCore import Qt  # type: ignore
from PyQt6.QtGui import QIcon  # type: ignore

from pathlib import Path
import csv

from gui.toolbar import Toolbar
from gui.explorer import Explorer
from gui.data_preview import DataPreview
from gui.error_panel import ErrorPanel
from gui.correction_dialog import CorrectionDialog
from gui.statistics_dialog import StatisticsDialog
from gui.validation_dialog import ValidationDialog

from data.data_loader import load_csv
from data.data_validator import validate_data
from data.anomaly_detector import detect_anomalies
from data.data_correction import correct_cell, remove_duplicate


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("System Walidacji Danych")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.resize(1200, 800)

        # Pasek narzędzi
        self.toolbar = Toolbar(self)
        self.addToolBar(self.toolbar)

        # Przechowywanie zbioru danych
        self.current_path = None
        self.original_data = None
        self.current_data = None

        # Przechowywanie reguł walidacji
        self.validation_rules = {}

        # Przechowywanie statystyk
        self.previous_statistics = None
        self.latest_statistics = None

        # Inicjalizacja interfejsu
        self.init_ui()

    def init_ui(self):

        # Główny splitter poziomy
        main_splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        # Inicjalizacja paneli
        self.explorer = Explorer()
        self.data_preview = DataPreview()
        self.error_panel = ErrorPanel()

        # Podłączenie okna korekty
        self.error_panel.error_selected.connect(
            self.open_correction_dialog
        )

        # Dodanie paneli do głównego okna
        main_splitter.addWidget(self.explorer)
        main_splitter.addWidget(self.data_preview)
        main_splitter.addWidget(self.error_panel)

        # Początkowe proporcje paneli
        main_splitter.setSizes([300, 600, 300])

        # Zabezpieczenie przed zwinięciem paneli
        main_splitter.setChildrenCollapsible(False)

        # Ustawienie centralnego widgetu
        self.setCentralWidget(main_splitter)

        # Podłączenie przycisków
        self.toolbar.load_button.clicked.connect(
            self.load_selected_file
        )

        self.toolbar.start_button.clicked.connect(
            self.start_analysis
        )

        self.toolbar.statistics_button.clicked.connect(
            self.open_statistics_dialog
        )

        self.toolbar.validation_button.clicked.connect(
            self.open_validation_dialog
        )

        self.toolbar.exit_button.clicked.connect(
            self.close
        )

        # Czyszczenie wyników po zmianie modelu
        self.toolbar.model_select.currentIndexChanged.connect(
            self.clear_analysis_results
        )

        # Czyszczenie wyników po zmianie kolumny docelowej
        self.data_preview.target_select.currentIndexChanged.connect(
            self.clear_analysis_results
        )

    # Czyszczenie wyników poprzedniej analizy
    def clear_analysis_results(self):
        self.error_panel.errors.clear()


    # Otwieranie okna korekty błędu
    def open_correction_dialog(self, error):

        if self.current_data is None:
            return

        row = error.get("row")
        column = error.get("column")
        status = error.get("status")

        # Rozpoznawanie zduplikowanego rekordu
        is_duplicate = (
            column is None
            and error.get("error_text") == "Zduplikowany rekord"
        )

        dialog = CorrectionDialog(
            error_text=error.get("error_text"),
            parent=self,
            row=row,
            column=column,
            current_value=error.get("current_value")
        )

        # Blokowanie ponownej korekty
        if status != "Oczekuje na weryfikację":

            dialog.editor.setReadOnly(True)
            dialog.valid_button.setEnabled(False)
            dialog.apply_button.setEnabled(False)
            dialog.cancel_button.setText("Zamknij")

            if error.get("new_value") is not None:

                dialog.editor.setText(
                    str(error["new_value"])
                )

        # Obsługa zduplikowanego rekordu
        elif is_duplicate:

            dialog.editor.setEnabled(False)

            dialog.editor.setPlaceholderText(
                "Zgłoszenie dotyczy całego rekordu"
            )

            dialog.valid_button.setEnabled(True)
            dialog.apply_button.setEnabled(True)

            dialog.apply_button.setText(
                "Usuń rekord"
            )

        # Blokowanie pozostałych błędów całego rekordu
        elif column is None:

            dialog.editor.setEnabled(False)
            dialog.valid_button.setEnabled(False)
            dialog.apply_button.setEnabled(False)

            dialog.cancel_button.setText("Zamknij")

            dialog.editor.setPlaceholderText(
                "Zgłoszenie dotyczy całego rekordu"
            )

        try:

            if dialog.exec():

                if status != "Oczekuje na weryfikację":
                    return

                if column is None and not is_duplicate:
                    return

                # Oznaczanie zgłoszenia jako poprawnego
                if dialog.action == "valid":

                    self.error_panel.update_error(
                        selected_error=error,
                        status="Uznano za poprawne"
                    )

                # Usuwanie lub poprawianie danych
                elif dialog.action == "correct":

                    if is_duplicate:

                        self.delete_duplicate_record(error)

                    elif column is not None:

                        self.apply_data_correction(
                            error,
                            dialog.new_value
                        )

        finally:
            dialog.deleteLater()

        # Usuwanie zduplikowanego rekordu
    def delete_duplicate_record(self, error):

        row = error["row"]

        # Potwierdzenie usunięcia rekordu
        reply = QMessageBox.question(
            self,
            "Usuwanie rekordu",
            f"Czy na pewno usunąć rekord {row}?\n\n"
            "Rekord zostanie usunięty ze zbioru roboczego.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        # Usuwanie rekordu ze zbioru roboczego
        try:

            self.current_data = remove_duplicate(
                self.current_data,
                row
            )

        except ValueError as exception:

            QMessageBox.warning(
                self,
                "Błąd usuwania",
                str(exception)
            )

            return

        # Odświeżenie tabeli danych
        self.data_preview.refresh_data(
            self.current_data
        )

        # Aktualizacja statusu duplikatu
        self.error_panel.update_error(
            selected_error=error,
            status="Usunięto"
        )

        # Aktualizacja pozostałych zgłoszeń usuniętego rekordu
        for other_error in self.error_panel.get_errors():

            if (
                other_error["row"] == row
                and other_error["status"]
                == "Oczekuje na weryfikację"
            ):

                self.error_panel.update_error(
                    selected_error=other_error,
                    status="Nieaktualne (rekord usunięto)"
                )


    # Wprowadzanie poprawki do zbioru danych
    def apply_data_correction(self, error, new_value):

        row = error["row"]
        column = error["column"]

        # Sprawdzenie i zapis nowej wartości
        try:

            row_index, column_index = correct_cell(
                dataframe=self.current_data,
                row=row,
                column=column,
                new_value=new_value,
                rules=self.validation_rules
            )

        except ValueError as exception:

            QMessageBox.warning(
                self,
                "Niepoprawna wartość",
                f"Nie można zastosować poprawki:\n{exception}"
            )

            return

        # Pobranie modelu tabeli
        table_model = self.data_preview.table_model

        # Pobranie indeksu poprawionej komórki
        index = table_model.index(
            row_index,
            column_index
        )

        # Odświeżenie poprawionej komórki
        table_model.dataChanged.emit(
            index,
            index,
            []
        )

        # Aktualizacja informacji o błędzie
        self.error_panel.update_error(
            selected_error=error,
            status="Poprawiono",
            new_value=new_value
        )

    # Otwieranie okna statystyk
    def open_statistics_dialog(self):

        dialog = StatisticsDialog(
            previous_statistics=self.previous_statistics,
            latest_statistics=self.latest_statistics,
            parent=self
        )

        dialog.exec()
        dialog.deleteLater()

    # Aktualizacja statystyk
    def update_statistics(self, statistics):

        self.previous_statistics = self.latest_statistics
        self.latest_statistics = statistics.copy()

    # Wczytywanie zbioru danych
    def load_selected_file(self):

        path = self.explorer.get_selected_path()

        if not path or not Path(path).is_file():

            QMessageBox.warning(
                self,
                "Brak pliku",
                "Proszę zaznaczyć plik do wczytania."
            )

            return

        # Pobieranie ustawień wczytywania
        separator, has_header = (
            self.data_preview.get_load_options()
        )

        try:

            dataframe = load_csv(
                path,
                separator=separator,
                has_header=has_header
            )

        except (OSError, ValueError, csv.Error) as error:

            QMessageBox.critical(
                self,
                "Błąd wczytywania",
                f"Nie udało się wczytać pliku:\n{error}"
            )

            return

        # Przechowywanie oryginału i kopii roboczej
        self.current_path = Path(path)
        self.original_data = dataframe
        self.current_data = dataframe.copy(deep=True)

        # Wyświetlanie danych
        self.data_preview.set_data(
            self.current_data,
            self.current_path.name
        )

        # Czyszczenie wyników poprzedniego zbioru
        self.clear_analysis_results()

        # Resetowanie statystyk
        self.previous_statistics = None
        self.latest_statistics = None

        # Resetowanie reguł poprzedniego zbioru
        self.validation_rules = {}

    # Otwieranie okna reguł walidacji
    def open_validation_dialog(self):

        if self.current_data is None:

            QMessageBox.warning(
                self,
                "Brak danych",
                "Najpierw wczytaj zbiór danych."
            )

            return

        dialog = ValidationDialog(
            columns=self.current_data.columns,
            rules=self.validation_rules,
            parent=self
        )

        if dialog.exec():

            if self.validation_rules != dialog.rules:

                self.validation_rules = dialog.rules
                self.clear_analysis_results()

        dialog.deleteLater()

    # Rozpoczynanie analizy danych
    def start_analysis(self):

        # Sprawdzenie dostępności zbioru danych
        if self.current_data is None:

            QMessageBox.warning(
                self,
                "Brak danych",
                "Najpierw wczytaj zbiór danych."
            )

            return

        # Pobieranie modelu z paska narzędzi
        selected_model = self.toolbar.get_selected_model()

        # Walidacja regułowa
        errors = validate_data(
            self.current_data,
            self.validation_rules
        )

        validation_count = len(errors)
        anomaly_count = 0

        # Uruchamianie Isolation Forest
        if selected_model == "Isolation Forest":

            target_column = (
                self.data_preview.get_target_column()
            )

            try:

                anomalies, analyzed_rows = detect_anomalies(
                    self.current_data,
                    self.validation_rules,
                    target_column,
                    errors
                )

                anomaly_count = len(anomalies)
                errors.extend(anomalies)

                analysis_message = (
                    f"Rekordy analizowane przez "
                    f"Isolation Forest: {analyzed_rows}"
                )

            except (ValueError, OverflowError) as error:

                analysis_message = (
                    f"Wykrywanie anomalii pominięto:\n{error}"
                )

        else:

            # Modele klasyfikacyjne zostaną podłączone w V0.5
            analysis_message = (
                "Wykonano wyłącznie walidację regułową.\n"
                "Trenowanie modeli klasyfikacyjnych "
                "nie jest jeszcze dostępne."
            )

        # Sortowanie błędów według numeru rekordu
        errors.sort(
            key=lambda error: error["row"]
        )

        # Czyszczenie wyników poprzedniej analizy
        self.clear_analysis_results()

        # Wyświetlanie wykrytych błędów
        for error in errors:

            row = error["row"]
            column = error["column"]
            current_value = error["current_value"]

            # Pobieranie wartości całego rekordu
            if column is None and row is not None:

                record = self.current_data.iloc[row - 1]

                current_value = " | ".join(
                    f"{name}: {value!r}"
                    for name, value in record.items()
                )

            # Pobieranie pierwotnego numeru rekordu
            if row is not None:

                row = int(
                    self.current_data.index[row - 1]
                ) + 1

            # Dodawanie błędu do panelu
            self.error_panel.add_error(
                error_text=error["error_text"],
                row=row,
                column=column,
                current_value=current_value
            )


        # Podsumowanie analizy
        QMessageBox.information(
            self,
            "Analiza zakończona",
            f"Wybrany model: {selected_model}\n\n"
            f"Błędy regułowe: {validation_count}\n"
            f"Podejrzenia anomalii: {anomaly_count}\n"
            f"Liczba wszystkich zgłoszeń: {len(errors)}\n\n"
            f"{analysis_message}"
        )
