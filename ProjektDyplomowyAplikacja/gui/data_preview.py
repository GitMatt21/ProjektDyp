from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableView,
    QComboBox, QCheckBox, QAbstractItemView )  # type: ignore

from PyQt6.QtCore import (Qt, QAbstractTableModel, QModelIndex )  # type: ignore
from gui.custom_widgets import IndicatorCheckBox

class DataFrameModel(QAbstractTableModel):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.dataframe = None
        self.target_column = None

    # Aktualizacja danych modelu
    def set_dataframe(self, dataframe):

        self.beginResetModel()

        self.dataframe = dataframe
        self.target_column = None

        self.endResetModel()

    # Ustawianie kolumny docelowej
    def set_target_column(self, column):

        self.target_column = column

        if self.columnCount() > 0:
            self.headerDataChanged.emit(
                Qt.Orientation.Horizontal,
                0,
                self.columnCount() - 1
            )

    # Liczba rekordów
    def rowCount(self, parent=QModelIndex()):

        if parent.isValid() or self.dataframe is None:
            return 0

        return self.dataframe.shape[0]

    # Liczba kolumn
    def columnCount(self, parent=QModelIndex()):

        if parent.isValid() or self.dataframe is None:
            return 0

        return self.dataframe.shape[1]

    # Pobieranie wartości komórki
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):

        if not index.isValid() or self.dataframe is None:
            return None

        if role in (
            Qt.ItemDataRole.DisplayRole,
            Qt.ItemDataRole.ToolTipRole
        ):
            value = self.dataframe.iat[
                index.row(),
                index.column()
            ]

            return str(value)

        return None

    # Wyświetlanie nagłówków tabeli
    def headerData(
        self,
        section,
        orientation,
        role=Qt.ItemDataRole.DisplayRole
    ):

        if (
            role != Qt.ItemDataRole.DisplayRole
            or self.dataframe is None
        ):
            return None

        if orientation == Qt.Orientation.Horizontal:

            column = self.dataframe.columns[section]

            if column == self.target_column:
                return f"{column} ★"

            return str(column)

        if orientation == Qt.Orientation.Vertical:
            return str(self.dataframe.index[section] + 1)

        return None


class DataPreview(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Podgląd danych"))

        # Opcje wczytywania danych
        options_layout = QHBoxLayout()

        options_layout.addWidget(QLabel("Separator:"))

        self.separator_select = QComboBox()

        self.separator_select.addItem("Przecinek (,)", ",")
        self.separator_select.addItem("Średnik (;)", ";")
        self.separator_select.addItem("Tabulator", "\t")

        options_layout.addWidget(self.separator_select)

        self.header_checkbox = IndicatorCheckBox(
            "Pierwszy wiersz to nagłówek"
        )

        self.header_checkbox.setChecked(True)

        options_layout.addWidget(self.header_checkbox)
        options_layout.addStretch()

        layout.addLayout(options_layout)

        # Wybór kolumny docelowej
        target_layout = QHBoxLayout()

        target_layout.addWidget(
            QLabel("Kolumna docelowa:")
        )

        self.target_select = QComboBox()

        self.target_select.addItem(
            "Wybierz kolumnę",
            None
        )

        self.target_select.setEnabled(False)

        target_layout.addWidget(self.target_select, 1)

        layout.addLayout(target_layout)

        # Informacje o zbiorze danych
        self.file_label = QLabel("Nie wczytano pliku")

        self.file_label.setTextFormat(
            Qt.TextFormat.PlainText
        )

        self.info_label = QLabel(
            "Liczba rekordów: 0 | Liczba kolumn: 0"
        )

        layout.addWidget(self.file_label)
        layout.addWidget(self.info_label)

        # Model danych
        self.table_model = DataFrameModel(self)

        # Tabela danych
        self.table = QTableView()
        self.table.setModel(self.table_model)

        self.table.setAlternatingRowColors(True)

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.horizontalHeader().setDefaultSectionSize(120)

        self.table.verticalHeader().setDefaultSectionSize(25)

        self.table.setSortingEnabled(False)

        layout.addWidget(self.table)

        # Obsługa zmiany kolumny docelowej
        self.target_select.currentIndexChanged.connect(
            self.target_changed
        )

    # Pobieranie ustawień wczytywania
    def get_load_options(self):

        separator = self.separator_select.currentData()
        has_header = self.header_checkbox.isChecked()

        return separator, has_header

    # Pobieranie wybranej kolumny docelowej
    def get_target_column(self):

        return self.target_select.currentData()

    # Aktualizacja oznaczenia kolumny docelowej
    def target_changed(self):

        column = self.get_target_column()

        self.table_model.set_target_column(column)

    # Aktualizacja listy dostępnych kolumn
    def update_target_columns(self, dataframe):

        self.target_select.blockSignals(True)

        try:
            self.target_select.clear()

            self.target_select.addItem(
                "Wybierz kolumnę",
                None
            )

            for column in dataframe.columns:

                self.target_select.addItem(
                    str(column),
                    column
                )

            self.target_select.setCurrentIndex(0)

            self.target_select.setEnabled(
                len(dataframe.columns) > 0
            )

        finally:
            self.target_select.blockSignals(False)

        self.target_changed()

    # Wyświetlanie zbioru danych
    def set_data(self, dataframe, filename):

        self.table_model.set_dataframe(dataframe)

        self.file_label.setText(
            f"Plik: {filename}"
        )

        self.info_label.setText(
            f"Liczba rekordów: {dataframe.shape[0]} | "
            f"Liczba kolumn: {dataframe.shape[1]}"
        )

        self.update_target_columns(dataframe)
        

        # Odświeżanie danych po modyfikacji zbioru
    def refresh_data(self, dataframe):

        # Zachowanie wybranej kolumny docelowej
        target_column = self.get_target_column()

        # Aktualizacja modelu tabeli
        self.table_model.set_dataframe(dataframe)

        # Przywrócenie oznaczenia kolumny docelowej
        self.table_model.set_target_column(
            target_column
        )

        # Aktualizacja informacji o zbiorze
        self.info_label.setText(
            f"Liczba rekordów: {dataframe.shape[0]} | "
            f"Liczba kolumn: {dataframe.shape[1]}"
        )
