from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QTableWidget,
    QTableWidgetItem, QComboBox, QLineEdit, QPushButton, QHeaderView, QAbstractItemView )  # type: ignore

from PyQt6.QtCore import Qt  # type: ignore


class AnomalyReviewDialog(QDialog):

    def __init__(
        self,
        error_text,
        row,
        record,
        editable_columns,
        parent=None
    ):
        super().__init__(parent)

        self.setWindowTitle("Weryfikacja anomalii")
        self.resize(800, 450)
        self.setModal(True)

        self.action = None
        self.selected_column = None
        self.new_value = None

        self.record = record

        # Główny layout
        layout = QVBoxLayout(self)

        # Informacje o wykrytej anomalii
        error_label = QLabel(error_text)
        error_label.setTextFormat(Qt.TextFormat.PlainText)
        error_label.setWordWrap(True)

        layout.addWidget(error_label)
        layout.addWidget(QLabel(f"Rekord: {row}"))

        # Tabela wartości całego rekordu
        self.table = QTableWidget(
            len(record), 2
        )

        self.table.setHorizontalHeaderLabels([
            "Kolumna",
            "Obecna wartość"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        # Wyświetlanie wszystkich wartości rekordu
        for position, (column, value) in enumerate(
            record.items()
        ):

            self.table.setItem(
                position,
                0,
                QTableWidgetItem(str(column))
            )

            self.table.setItem(
                position,
                1,
                QTableWidgetItem(str(value))
            )

        layout.addWidget(self.table)

        # Formularz korekty wybranej komórki
        form_layout = QFormLayout()

        self.column_select = QComboBox()

        self.column_select.addItem(
            "Wybierz kolumnę",
            None
        )

        for column in editable_columns:

            self.column_select.addItem(
                str(column),
                column
            )

        form_layout.addRow(
            "Kolumna do poprawy:",
            self.column_select
        )

        self.editor = QLineEdit()

        self.editor.setPlaceholderText(
            "Wprowadź poprawną wartość"
        )

        self.editor.setEnabled(False)

        form_layout.addRow(
            "Nowa wartość:",
            self.editor
        )

        layout.addLayout(form_layout)

        # Przyciski
        button_layout = QHBoxLayout()

        self.cancel_button = QPushButton("Anuluj")

        self.valid_button = QPushButton(
            "Oznacz jako poprawny"
        )

        self.delete_button = QPushButton(
            "Usuń rekord"
        )

        self.apply_button = QPushButton(
            "Zastosuj poprawkę"
        )

        self.apply_button.setEnabled(False)

        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.valid_button)
        button_layout.addWidget(self.delete_button)
        button_layout.addWidget(self.apply_button)

        layout.addLayout(button_layout)

        # Podłączenie przycisków
        self.cancel_button.clicked.connect(
            self.reject
        )

        self.valid_button.clicked.connect(
            self.mark_as_valid
        )

        self.delete_button.clicked.connect(
            self.delete_record
        )

        self.apply_button.clicked.connect(
            self.apply_correction
        )

        self.column_select.currentIndexChanged.connect(
            self.column_changed
        )

    # Obsługa wyboru kolumny
    def column_changed(self):

        column = self.column_select.currentData()

        self.editor.clear()

        enabled = column is not None

        self.editor.setEnabled(enabled)
        self.apply_button.setEnabled(enabled)

        if enabled:

            self.editor.setPlaceholderText(
                f"Obecna wartość: {self.record[column]}"
            )

        else:

            self.editor.setPlaceholderText(
                "Wprowadź poprawną wartość"
            )

    # Oznaczanie rekordu jako poprawnego
    def mark_as_valid(self):

        self.action = "valid"
        self.accept()

    # Usuwanie rekordu
    def delete_record(self):

        self.action = "delete"
        self.accept()

    # Zatwierdzanie korekty
    def apply_correction(self):

        self.selected_column = (
            self.column_select.currentData()
        )

        if self.selected_column is None:
            return

        self.new_value = self.editor.text()
        self.action = "correct"

        self.accept()
