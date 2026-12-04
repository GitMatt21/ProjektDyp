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

        dialog = CorrectionDialog(
            error_text=error.get("error_text"),
            parent=self,
            row=error.get("row"),
            column=error.get("column"),
            current_value=error.get("current_value")
        )

        dialog.exec()
        dialog.deleteLater()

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

            # Dodawanie błędu wraz z jego wartościami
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
