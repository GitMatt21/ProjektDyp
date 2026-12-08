from PyQt6.QtWidgets import (QMainWindow, QSplitter, QMessageBox, QFileDialog)  # type: ignore
from PyQt6.QtCore import Qt, QThread, pyqtSlot  # type: ignore
from PyQt6.QtGui import QIcon  # type: ignore

from pathlib import Path
from copy import deepcopy
import csv

from gui.toolbar import Toolbar
from gui.explorer import Explorer
from gui.data_preview import DataPreview
from gui.error_panel import ErrorPanel
from gui.correction_dialog import CorrectionDialog
from gui.statistics_dialog import StatisticsDialog
from gui.validation_dialog import ValidationDialog
from gui.anomaly_review_dialog import AnomalyReviewDialog
from gui.active_learning_dialog import (ActiveLearningDialog, CandidateDialog)
from gui.analysis_worker import AnalysisWorker

from data.data_loader import load_csv
from data.data_validator import validate_data
from data.anomaly_detector import detect_anomalies
from data.data_correction import (correct_cell,remove_duplicate, remove_record, get_row_position, format_record )
from data.data_saver import save_csv
from data.error_history import (PENDING, MODIFIED, ACCEPTED, is_anomaly, effective_value, current_snapshot, merge_history)

from ml.data_preprocessor import prepare_data
from ml.data_splitter import split_data
from ml.model_manager import ModelManager
from ml.model_evaluator import evaluate_model
from ml.active_learning_session import (ActiveLearningSession, build_candidates)
from ml.label_review import LabelReviewHistory
from ml.active_learning_cycle import (run_training_cycle, pending_count as pending_candidate_count)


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

        # Przechowywanie formatu wczytanego zbioru
        self.loaded_separator = ","
        self.loaded_has_header = True

        # Przechowywanie reguł walidacji
        self.validation_rules = {}

        # Informacja o aktualności konfiguracji analizy
        self.analysis_dirty = True

        # Przechowywanie statystyk
        self.previous_statistics = None
        self.latest_statistics = None
        self.statistics_dirty = False

        # Ustawienia i stan sesji aktywnego uczenia
        self.al_settings = (False, "Self-confidence", 10)

        self.al_session = None
        self.al_batch = None
        self.al_snapshot = None

        # Historia i numeracja iteracji aktywnego uczenia
        self.al_history = LabelReviewHistory()
        self.al_iteration = 0

        # Stan wątku roboczego i oczekujących wyników
        self.analysis_thread = None
        self.analysis_worker = None
        self.analysis_result = None
        self.analysis_error = None
        self.analysis_model = None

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

        self.error_panel.error_selected.connect(
            self.open_correction_dialog
        )

        main_splitter.addWidget(self.explorer)
        main_splitter.addWidget(self.data_preview)
        main_splitter.addWidget(self.error_panel)

        main_splitter.setSizes([300, 600, 300])
        main_splitter.setChildrenCollapsible(False)

        self.setCentralWidget(main_splitter)

        # Podłączenie przycisków
        self.toolbar.load_button.clicked.connect(
            self.load_selected_file
        )

        self.toolbar.save_button.clicked.connect(
            self.save_current_dataset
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

        self.toolbar.active_learning_button.clicked.connect(
            self.open_al_settings
        )

        self.toolbar.candidates_button.clicked.connect(
            self.open_al_candidates
        )

        # Aktualizacja stanu analizy po zmianie modelu
        self.toolbar.model_select.currentIndexChanged.connect(
            self.invalidate_analysis
        )

        # Aktualizacja stanu analizy po zmianie kolumny docelowej
        self.data_preview.target_select.currentIndexChanged.connect(
            self.invalidate_analysis
        )

    # Czyszczenie historii przy wczytaniu zbioru
    def clear_analysis_results(self):

        self.al_session = None
        self.al_history = LabelReviewHistory()
        self.al_iteration = 0
        self.statistics_dirty = False

        self.clear_al_candidates()

        self.statusBar().clearMessage()

        self.error_panel.errors.clear()
        self.error_panel.setToolTip("")

        self.analysis_dirty = True

    # Oznaczanie konfiguracji analizy jako nieaktualnej
    def invalidate_analysis(self, *_):

        self.clear_al_candidates()
        self.mark_statistics_dirty()

        self.analysis_dirty = True

        self.error_panel.setToolTip(
            "Zmieniono konfigurację. "
            "Rozpocznij ponowną analizę danych."
        )

    # Otwieranie okna korekty zgłoszenia
    def open_correction_dialog(self, error):

        if self.current_data is None:

            return

        row = error["row"]
        column = error["column"]
        status = error["status"]

        # Rozpoznawanie anomalii całego rekordu
        anomaly = is_anomaly(error)

        # Rozpoznawanie zduplikowanego rekordu
        duplicate = (
            column is None
            and error["error_text"] == "Zduplikowany rekord"
        )

        # Sprawdzenie możliwości edycji zgłoszenia
        can_edit = (
            error.get("active", False)
            and status in (PENDING, MODIFIED)
            and (
                column is not None
                or anomaly
                or duplicate
            )
        )

        current_value = error["current_value"]

        # Ochrona stałego zbioru testowego
        if (
            can_edit
            and self.al_session is not None
            and row - 1 in self.al_session.test_indices
        ):

            QMessageBox.warning(
                self,
                "Zbiór testowy",
                "Ten rekord należy do stałego testu "
                "i nie może być zmieniany."
            )

            return

        # Sprawdzenie aktualności zgłoszenia
        if can_edit:

            if self.analysis_dirty:

                QMessageBox.warning(
                    self,
                    "Nieaktualna analiza",
                    "Zmieniono konfigurację analizy.\n"
                    "Najpierw przeprowadź ponowną analizę."
                )

                return

            try:

                current_value = current_snapshot(
                    self.current_data,
                    error
                )

                if current_value != effective_value(error):

                    raise ValueError(
                        "Wartości rekordu uległy zmianie."
                    )

                # Sprawdzenie aktualności duplikatu
                if duplicate:

                    position = get_row_position(
                        self.current_data,
                        row
                    )

                    duplicate_mask = (
                        self.current_data.duplicated(
                            keep="first"
                        )
                    )

                    if not duplicate_mask.iloc[position]:

                        raise ValueError(
                            "Rekord nie jest już duplikatem."
                        )

            except ValueError as exception:

                if status == PENDING:

                    self.error_panel.update_error(
                        selected_error=error,
                        status="Nieaktualne (zmieniono dane)"
                    )

                QMessageBox.warning(
                    self,
                    "Nieaktualne zgłoszenie",
                    f"{exception}\n\n"
                    "Przeprowadź ponowną analizę."
                )

                return

        # Otwieranie okna weryfikacji anomalii
        if anomaly and can_edit:

            self.open_anomaly_review_dialog(error)

            return

        # Tworzenie standardowego okna korekty
        dialog = CorrectionDialog(
            error_text=error["error_text"],
            parent=self,
            row=row,
            column=column,
            current_value=current_value
        )

        # Wyświetlanie zgłoszeń historycznych
        if not can_edit:

            dialog.editor.setReadOnly(True)
            dialog.valid_button.setEnabled(False)
            dialog.apply_button.setEnabled(False)
            dialog.cancel_button.setText("Zamknij")

            if error.get("new_value") is not None:

                dialog.editor.setText(
                    str(error["new_value"])
                )

        # Obsługa zduplikowanego rekordu
        elif duplicate:

            dialog.editor.setEnabled(False)

            dialog.editor.setPlaceholderText(
                "Zgłoszenie dotyczy całego rekordu"
            )

            dialog.valid_button.setEnabled(True)
            dialog.apply_button.setEnabled(True)
            dialog.apply_button.setText("Usuń rekord")

        try:

            if not dialog.exec() or not can_edit:

                return

            # Akceptacja zgłoszenia
            if dialog.action == "valid":

                self.error_panel.update_error(
                    selected_error=error,
                    status=ACCEPTED,
                    new_value=error.get("new_value")
                )

            # Modyfikacja wartości lub usunięcie rekordu
            elif dialog.action == "correct":

                if duplicate:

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

        # Unieważnianie wyników po zmianie danych
        self.clear_al_candidates()
        self.mark_statistics_dirty()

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
                and other_error["status"] == PENDING
            ):

                self.error_panel.update_error(
                    selected_error=other_error,
                    status="Nieaktualne (rekord usunięto)"
                )

    # Otwieranie okna weryfikacji anomalii
    def open_anomaly_review_dialog(self, error):

        row = error["row"]

        if self.analysis_dirty:

            QMessageBox.warning(
                self,
                "Nieaktualna analiza",
                "Najpierw ponownie rozpocznij analizę."
            )

            return

        # Pobieranie aktualnej pozycji rekordu
        try:

            row_index = get_row_position(
                self.current_data,
                row
            )

            current_record = format_record(
                self.current_data,
                row
            )

            expected_record = effective_value(error)

            if current_record != expected_record:

                raise ValueError(
                    "Wartości rekordu uległy zmianie. "
                    "Przeprowadź ponowną analizę."
                )

        except ValueError as exception:

            QMessageBox.warning(
                self,
                "Błąd rekordu",
                str(exception)
            )

            return

        # Sprawdzenie nowszych zgłoszeń tego samego rekordu
        if error["status"] == MODIFIED:

            for other_error in self.error_panel.get_errors():

                if (
                    other_error["row"] == row
                    and is_anomaly(other_error)
                    and other_error["status"] == PENDING
                ):

                    QMessageBox.warning(
                        self,
                        "Nowsze zgłoszenie",
                        "Otwórz aktualne zgłoszenie tego rekordu."
                    )

                    return

        # Pobieranie aktualnych wartości rekordu
        record = self.current_data.iloc[
            row_index
        ].copy()

        target_column = (
            self.data_preview.get_target_column()
        )

        # Wybór cech dostępnych do modyfikacji
        editable_columns = [
            column
            for column, rule in self.validation_rules.items()
            if column != target_column
            and rule["type"] in ("integer", "number")
        ]

        dialog = AnomalyReviewDialog(
            error_text=error["error_text"],
            row=row,
            record=record,
            editable_columns=editable_columns,
            parent=self
        )

        dialog.valid_button.setText("Zaakceptuj")
        dialog.apply_button.setText("Zastosuj zmianę")

        try:

            if not dialog.exec():

                return

            # Akceptacja nietypowego rekordu
            if dialog.action == "valid":

                self.error_panel.update_error(
                    selected_error=error,
                    status=ACCEPTED,
                    new_value=error.get("new_value")
                )

            # Modyfikacja wybranej komórki
            elif dialog.action == "correct":

                self.apply_anomaly_correction(
                    error,
                    dialog.selected_column,
                    dialog.new_value
                )

            # Usuwanie całego rekordu
            elif dialog.action == "delete":

                self.delete_anomaly_record(error)

        finally:

            dialog.deleteLater()

    # Modyfikacja pojedynczej komórki
    def apply_data_correction(self, error, new_value):

        row = error["row"]
        column = error["column"]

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
                f"Nie można zastosować zmiany:\n{exception}"
            )

            return

        # Unieważnianie wyników po zmianie danych
        self.clear_al_candidates()
        self.mark_statistics_dirty()

        # Odświeżenie zmodyfikowanej komórki
        table_model = self.data_preview.table_model

        index = table_model.index(
            row_index,
            column_index
        )

        table_model.dataChanged.emit(
            index,
            index,
            []
        )

        # Aktualizacja informacji o zgłoszeniu
        self.error_panel.update_error(
            selected_error=error,
            status=MODIFIED,
            new_value=new_value
        )

    # Modyfikacja komórki w podejrzanym rekordzie
    def apply_anomaly_correction(
        self,
        error,
        column,
        new_value
    ):

        row = error["row"]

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
                f"Nie można zastosować zmiany:\n{exception}"
            )

            return

        # Unieważnianie wyników po zmianie danych
        self.clear_al_candidates()
        self.mark_statistics_dirty()

        # Odświeżenie zmodyfikowanej komórki
        table_model = self.data_preview.table_model

        index = table_model.index(
            row_index,
            column_index
        )

        table_model.dataChanged.emit(
            index,
            index,
            []
        )

        # Pobieranie wartości całego rekordu po modyfikacji
        modified_record = format_record(
            self.current_data,
            row
        )

        self.error_panel.update_error(
            selected_error=error,
            status=MODIFIED,
            new_value=modified_record
        )

        QMessageBox.information(
            self,
            "Modyfikacja zakończona",
            "Wartość została zmodyfikowana.\n\n"
            "Ponowna analiza pozwoli sprawdzić, "
            "czy rekord nadal jest wykrywany jako anomalia."
        )

    # Usuwanie podejrzanego rekordu
    def delete_anomaly_record(self, error):

        row = error["row"]

        reply = QMessageBox.question(
            self,
            "Usuwanie rekordu",
            f"Czy na pewno usunąć rekord {row}?\n\n"
            "Anomalia nie musi oznaczać błędu danych.\n"
            "Rekord zostanie usunięty ze zbioru roboczego.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:

            return

        try:

            self.current_data = remove_record(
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

        # Unieważnianie wyników po zmianie danych
        self.clear_al_candidates()
        self.mark_statistics_dirty()

        # Odświeżenie tabeli
        self.data_preview.refresh_data(
            self.current_data
        )

        self.error_panel.update_error(
            selected_error=error,
            status="Usunięto",
            new_value=error.get("new_value")
        )

        # Aktualizacja pozostałych zgłoszeń rekordu
        for other_error in self.error_panel.get_errors():

            if (
                other_error["row"] == row
                and other_error["status"] == PENDING
            ):

                self.error_panel.update_error(
                    selected_error=other_error,
                    status="Nieaktualne (rekord usunięto)"
                )

    # Oznaczanie statystyk jako nieaktualnych
    def mark_statistics_dirty(self):

        if self.latest_statistics is not None:

            self.statistics_dirty = True

            self.statusBar().showMessage(
                "Statystyki dotyczą ostatniego treningu. "
                "Rozpocznij ponowną analizę."
            )

    # Otwieranie okna statystyk
    def open_statistics_dialog(self):

        dialog = StatisticsDialog(
            previous_statistics=self.previous_statistics,
            latest_statistics=self.latest_statistics,
            parent=self
        )

        try:

            if self.statistics_dirty:

                dialog.setWindowTitle(
                    "Statystyki modelu — wyniki przed zmianami"
                )

            dialog.exec()

        finally:

            dialog.deleteLater()

    # Aktualizacja statystyk
    def update_statistics(self, statistics):

        self.previous_statistics = self.latest_statistics
        self.latest_statistics = statistics.copy()

        self.statistics_dirty = False

        self.statusBar().showMessage(
            "Zakończono trening i ocenę modelu."
        )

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

        self.current_data = dataframe.copy(
            deep=True
        )

        self.loaded_separator = separator
        self.loaded_has_header = has_header

        # Wyświetlanie danych
        self.data_preview.set_data(
            self.current_data,
            self.current_path.name
        )

        # Resetowanie historii i ustawień poprzedniego zbioru
        self.clear_analysis_results()

        self.validation_rules = {}
        self.previous_statistics = None
        self.latest_statistics = None

        self.toolbar.save_button.setEnabled(True)

    # Zapisywanie zmodyfikowanego zbioru danych
    def save_current_dataset(self):

        if self.current_data is None:

            QMessageBox.warning(
                self,
                "Brak danych",
                "Najpierw wczytaj zbiór danych."
            )

            return

        if self.current_data.empty:

            QMessageBox.warning(
                self,
                "Pusty zbiór",
                "Zbiór nie zawiera rekordów do zapisania."
            )

            return

        # Przygotowanie domyślnej nazwy pliku
        default_name = (
            f"{self.current_path.stem}_zmodyfikowany.csv"
        )

        default_path = (
            self.current_path.parent / default_name
        )

        # Konfiguracja okna zapisu
        dialog = QFileDialog(self)

        dialog.setWindowTitle(
            "Zapisz zmodyfikowany zbiór danych"
        )

        dialog.setAcceptMode(
            QFileDialog.AcceptMode.AcceptSave
        )

        dialog.setNameFilter(
            "Pliki CSV (*.csv)"
        )

        dialog.setDefaultSuffix("csv")

        dialog.setOption(
            QFileDialog.Option.DontConfirmOverwrite,
            True
        )

        dialog.setDirectory(
            str(default_path.parent)
        )

        dialog.selectFile(default_name)

        try:

            if not dialog.exec():

                return

            path = Path(
                dialog.selectedFiles()[0]
            )

        finally:

            dialog.deleteLater()

        # Zapisywanie aktualnego zbioru roboczego
        try:

            save_csv(
                dataframe=self.current_data,
                path=path,
                separator=self.loaded_separator,
                has_header=self.loaded_has_header,
                source_path=self.current_path
            )

        except FileExistsError:

            QMessageBox.warning(
                self,
                "Plik już istnieje",
                "Wybrany plik już istnieje.\n"
                "Wybierz inną nazwę pliku."
            )

            return

        except (OSError, ValueError, csv.Error) as error:

            QMessageBox.critical(
                self,
                "Błąd zapisu",
                f"Nie udało się zapisać zbioru:\n{error}"
            )

            return

        QMessageBox.information(
            self,
            "Zapis zakończony",
            "Zmodyfikowany zbiór został zapisany.\n\n"
            f"Liczba rekordów: {len(self.current_data)}\n"
            f"Liczba kolumn: {len(self.current_data.columns)}\n\n"
            f"Lokalizacja:\n{path}\n\n"
            "Oryginalny plik pozostaje niezmieniony."
        )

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

        try:

            if dialog.exec():

                if self.validation_rules != dialog.rules:

                    self.validation_rules = dialog.rules
                    self.invalidate_analysis()

        finally:

            dialog.deleteLater()

    # Czyszczenie nieaktualnych wyników aktywnego uczenia
    def clear_al_candidates(self):

        self.al_batch = None
        self.al_snapshot = None

        self.toolbar.candidates_button.setEnabled(False)

    # Otwieranie ustawień aktywnego uczenia
    def open_al_settings(self):

        dialog = ActiveLearningDialog(
            self.al_settings,
            self.al_history,
            self.current_data,
            self.data_preview.get_target_column(),
            parent=self
        )

        try:

            if dialog.exec():

                settings = dialog.get_settings()

                if settings != self.al_settings:

                    self.al_settings = settings
                    self.invalidate_analysis()

        finally:

            dialog.deleteLater()

    # Wyświetlanie wybranych kandydatów
    def open_al_candidates(self):

        if (
            self.al_batch is None
            or self.al_session is None
        ):

            return

        # Sprawdzenie aktualności wyników
        if (
            self.current_data is None
            or not self.current_data.equals(
                self.al_snapshot
            )
        ):

            self.clear_al_candidates()

            QMessageBox.warning(
                self,
                "Nieaktualne wyniki",
                "Przeprowadź ponowną analizę."
            )

            return

        # Otwieranie kandydatów bieżącej iteracji
        dialog = CandidateDialog(
            self.al_batch,
            self.current_data,
            self.al_session.classes,
            self.al_history,
            self.review_al_candidate,
            parent=self
        )

        dialog.setWindowTitle(
            "Kandydaci do weryfikacji — "
            f"iteracja {self.al_iteration}"
        )

        try:

            dialog.exec()

        finally:

            dialog.deleteLater()

    # Weryfikacja etykiety bez zmiany rankingu bieżącej grupy
    def review_al_candidate(self, index, new_label):

        if (
            self.al_session is None
            or self.al_batch is None
        ):

            raise ValueError(
                "Brak aktualnej grupy kandydatów."
            )

        # Zapis decyzji i ewentualna korekta etykiety
        entry = self.al_history.review(
            self.current_data,
            self.al_session,
            self.al_batch,
            index,
            new_label,
            self.validation_rules,
            self.al_snapshot
        )

        # Aktualizacja danych po korekcie
        if entry.decision == "Zmodyfikowano":

            self.mark_statistics_dirty()

            target = entry.target_column

            # Uwzględnianie kontrolowanej zmiany w bieżącej grupie
            self.al_snapshot.at[index, target] = (
                self.current_data.at[index, target]
            )

            # Odświeżenie zmodyfikowanej komórki
            model = self.data_preview.table_model

            position = get_row_position(
                self.current_data,
                int(index) + 1
            )

            column = self.current_data.columns.get_loc(
                target
            )

            cell = model.index(
                position,
                column
            )

            model.dataChanged.emit(
                cell,
                cell,
                []
            )

            # Unieważnianie powiązanych zgłoszeń regułowych
            for error in self.error_panel.get_errors():

                if (
                    error["row"] == int(index) + 1
                    and error["status"] == PENDING
                    and error["column"] in (None, target)
                ):

                    self.error_panel.update_error(
                        selected_error=error,
                        status="Nieaktualne (zmieniono dane)"
                    )

        return entry

    # Rozpoczynanie analizy danych
    def start_analysis(self):

        # Ochrona przed równoległym uruchomieniem analizy
        if self.analysis_thread is not None:

            return

        if self.current_data is None:

            QMessageBox.warning(
                self,
                "Brak danych",
                "Najpierw wczytaj zbiór danych."
            )

            return

        # Potwierdzenie porzucenia niedokończonej grupy
        if (
            self.al_batch is not None
            and self.current_data.equals(
                self.al_snapshot
            )
        ):

            pending = pending_candidate_count(
                self.al_batch,
                self.al_history,
                self.current_data
            )

            if pending:

                reply = QMessageBox.question(
                    self,
                    "Niedokończona iteracja",
                    f"Pozostało {pending} kandydatów "
                    "bez decyzji.\n"
                    "Czy rozpocząć nową analizę?\n\n"
                    "Dotychczasowe decyzje "
                    "zostaną zachowane.",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )

                if reply != QMessageBox.StandardButton.Yes:

                    return

        # Przygotowanie niezależnej kopii danych i konfiguracji
        selected_model = (
            self.toolbar.get_selected_model()
        )

        target_column = (
            self.data_preview.get_target_column()
        )

        try:

            worker = AnalysisWorker(
                dataframe=self.current_data.copy(
                    deep=True
                ),
                rules=deepcopy(
                    self.validation_rules
                ),
                model_name=selected_model,
                target_column=target_column,
                dataset_name=self.current_path.name,
                al_settings=self.al_settings,
                al_session=deepcopy(
                    self.al_session
                ),
                al_history=deepcopy(
                    self.al_history
                ),
                previous_errors=deepcopy(
                    self.error_panel.get_errors()
                ),
                al_iteration=self.al_iteration
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "Błąd przygotowania analizy",
                str(error)
            )

            return

        # Przygotowanie wątku i połączeń sygnałów
        thread = QThread(self)

        worker.moveToThread(thread)

        thread.started.connect(
            worker.run
        )

        worker.progress.connect(
            self.show_analysis_progress
        )

        worker.completed.connect(
            self.receive_analysis_result
        )

        thread.finished.connect(
            worker.deleteLater
        )

        thread.finished.connect(
            self.finish_analysis
        )

        thread.finished.connect(
            thread.deleteLater
        )

        # Zachowanie referencji do wątku i obiektu roboczego
        self.analysis_thread = thread
        self.analysis_worker = worker

        self.analysis_result = None
        self.analysis_error = None
        self.analysis_model = selected_model

        # Zabezpieczenie danych i interfejsu przed równoległą zmianą
        self.clear_al_candidates()

        self.toolbar.setEnabled(False)
        self.centralWidget().setEnabled(False)

        self.statusBar().showMessage(
            "Rozpoczynanie analizy..."
        )

        # Uruchomienie wątku roboczego
        thread.start()

    # Wyświetlanie komunikatów wyłącznie w głównym wątku
    @pyqtSlot(str)
    def show_analysis_progress(self, message):

        if self.analysis_thread is not None:

            self.statusBar().showMessage(
                message
            )

    # Odebranie wyniku przed zakończeniem pętli wątku
    @pyqtSlot(object, object)
    def receive_analysis_result(self, result, error):

        self.analysis_result = result
        self.analysis_error = error

        self.analysis_thread.quit()

    # Przywrócenie interfejsu po zakończeniu wątku
    @pyqtSlot()
    def finish_analysis(self):

        result = self.analysis_result
        error = self.analysis_error
        selected_model = self.analysis_model

        # Czyszczenie stanu zakończonej analizy
        self.analysis_thread = None
        self.analysis_worker = None

        self.analysis_result = None
        self.analysis_error = None
        self.analysis_model = None

        # Przywrócenie dostępności interfejsu
        self.toolbar.setEnabled(True)
        self.centralWidget().setEnabled(True)

        # Obsługa nieoczekiwanego błędu bez utraty historii i statystyk
        if error is not None or result is None:

            self.invalidate_analysis()

            self.statusBar().showMessage(
                "Analiza nie powiodła się."
            )

            QMessageBox.critical(
                self,
                "Błąd analizy",
                error or "Nie otrzymano wyniku analizy."
            )

            return

        # Aktualizacja historii i stanu sesji
        self.error_panel.set_errors(
            result.history
        )

        self.al_session = result.session
        self.al_iteration = result.iteration

        self.analysis_dirty = False

        self.error_panel.setToolTip("")

        # Aktualizacja statystyk klasyfikatora
        if result.statistics is not None:

            self.update_statistics(
                result.statistics
            )

        # Przywrócenie dostępu do nowych kandydatów
        if result.batch is not None:

            self.al_batch = result.batch

            self.al_snapshot = (
                self.current_data.copy(deep=True)
            )

            self.toolbar.candidates_button.setEnabled(
                True
            )

        # Aktualizacja komunikatu na pasku stanu
        if result.status_message is not None:

            self.statusBar().showMessage(
                result.status_message
            )

        elif self.statistics_dirty:

            self.mark_statistics_dirty()

        elif result.statistics is None:

            self.statusBar().showMessage(
                "Analiza zakończona."
            )

        # Podsumowanie analizy w głównym wątku
        QMessageBox.information(
            self,
            "Analiza zakończona",
            f"Wybrany model: {selected_model}\n\n"
            f"Błędy regułowe: {result.validation_count}\n"
            f"Podejrzenia anomalii: {result.anomaly_count}\n\n"
            f"Nowe zgłoszenia: {result.new_count}\n"
            f"Wcześniej zaakceptowane: {result.accepted_count}\n"
            f"Oczekujące na weryfikację: {result.pending_count}\n"
            f"Wszystkie zgłoszenia w historii: {len(result.history)}\n\n"
            f"{result.message}"
        )

    # Ochrona przed zamknięciem aplikacji podczas pracy wątku
    def closeEvent(self, event):

        if self.analysis_thread is not None:

            event.ignore()

            self.statusBar().showMessage(
                "Nie można zamknąć aplikacji podczas analizy."
            )

            return

        super().closeEvent(event)
