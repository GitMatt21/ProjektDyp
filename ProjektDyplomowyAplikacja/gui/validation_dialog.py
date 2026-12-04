from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QComboBox, QLineEdit, QPushButton, QHeaderView, QMessageBox )  # type: ignore

from PyQt6.QtCore import Qt  # type: ignore

from data.data_validator import parse_number


class ValidationDialog(QDialog):

    def __init__(
        self,
        columns,
        rules=None,
        parent=None
    ):
        super().__init__(parent)

        self.setWindowTitle("Reguły walidacji")
        self.resize(800, 450)
        self.setModal(True)

        self.rules = rules or {}
        self.rule_widgets = []

        layout = QVBoxLayout(self)

        layout.addWidget(
            QLabel("Określ oczekiwane typy i zakresy wartości.")
        )

        # Tabela reguł walidacji
        self.table = QTableWidget(len(columns), 4)

        self.table.setHorizontalHeaderLabels([
            "Kolumna",
            "Typ danych",
            "Minimum",
            "Maksimum"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.setAlternatingRowColors(True)

        # Tworzenie ustawień dla każdej kolumny
        for row, column in enumerate(columns):

            rule = self.rules.get(column, {})

            column_item = QTableWidgetItem(str(column))

            column_item.setFlags(
                column_item.flags()
                & ~Qt.ItemFlag.ItemIsEditable
            )

            self.table.setItem(row, 0, column_item)

            # Wybór typu danych
            type_select = QComboBox()

            type_select.addItem("Bez reguły", "none")
            type_select.addItem("Liczba całkowita", "integer")
            type_select.addItem("Liczba rzeczywista", "number")

            type_index = type_select.findData(
                rule.get("type", "none")
            )

            type_select.setCurrentIndex(
                max(0, type_index)
            )

            self.table.setCellWidget(
                row, 1, type_select
            )

            # Dolna granica zakresu
            minimum_edit = QLineEdit()
            minimum_edit.setPlaceholderText("Opcjonalnie")

            minimum = rule.get("min")

            if minimum is not None:
                minimum_edit.setText(str(minimum))

            self.table.setCellWidget(
                row, 2, minimum_edit
            )

            # Górna granica zakresu
            maximum_edit = QLineEdit()
            maximum_edit.setPlaceholderText("Opcjonalnie")

            maximum = rule.get("max")

            if maximum is not None:
                maximum_edit.setText(str(maximum))

            self.table.setCellWidget(
                row, 3, maximum_edit
            )

            # Obsługa dostępności pól zakresu
            type_select.currentIndexChanged.connect(
                lambda _,
                selector=type_select,
                lower=minimum_edit,
                upper=maximum_edit:
                self.update_limit_fields(
                    selector, lower, upper
                )
            )

            self.update_limit_fields(
                type_select,
                minimum_edit,
                maximum_edit
            )

            self.rule_widgets.append((
                column,
                type_select,
                minimum_edit,
                maximum_edit
            ))

        layout.addWidget(self.table)

        # Przyciski
        button_layout = QHBoxLayout()

        save_button = QPushButton("Zapisz reguły")
        cancel_button = QPushButton("Anuluj")

        save_button.clicked.connect(self.save_rules)
        cancel_button.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)

        layout.addLayout(button_layout)

    # Aktualizacja dostępności pól zakresu
    def update_limit_fields(
        self,
        type_select,
        minimum_edit,
        maximum_edit
    ):

        enabled = type_select.currentData() != "none"

        minimum_edit.setEnabled(enabled)
        maximum_edit.setEnabled(enabled)

    # Zapisywanie reguł walidacji
    def save_rules(self):

        rules = {}

        for (
            column,
            type_select,
            minimum_edit,
            maximum_edit
        ) in self.rule_widgets:

            expected_type = type_select.currentData()

            if expected_type == "none":
                continue

            minimum_text = minimum_edit.text().strip()
            maximum_text = maximum_edit.text().strip()

            try:

                minimum = (
                    parse_number(minimum_text)
                    if minimum_text else None
                )

                maximum = (
                    parse_number(maximum_text)
                    if maximum_text else None
                )

                if (
                    minimum is not None
                    and maximum is not None
                    and minimum > maximum
                ):
                    raise ValueError(
                        "Minimum nie może być większe od maksimum."
                    )

            except ValueError as error:

                QMessageBox.warning(
                    self,
                    "Niepoprawna reguła",
                    f"Kolumna: {column}\n{error}"
                )

                return

            rules[column] = {
                "type": expected_type,
                "min": minimum,
                "max": maximum
            }

        self.rules = rules
        self.accept()
