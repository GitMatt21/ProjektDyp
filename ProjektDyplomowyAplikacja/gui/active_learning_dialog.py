from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QComboBox, QDialogButtonBox, QLabel, QTableWidget, QTableWidgetItem, QAbstractItemView,
    QHeaderView, QPushButton, QMessageBox,)  # type: ignore

from PyQt6.QtCore import Qt  # type: ignore
from gui.custom_widgets import IndicatorCheckBox

from ml.query_strategies import STRATEGY_ASCENDING
from ml.query_selector import ALLOWED_BUDGETS


# Tworzenie tabeli tylko do odczytu
def make_table(headers, rows):

    table = QTableWidget(
        len(rows),
        len(headers)
    )

    table.setHorizontalHeaderLabels(headers)

    table.setEditTriggers(
        QAbstractItemView.EditTrigger.NoEditTriggers
    )

    table.setSelectionBehavior(
        QAbstractItemView.SelectionBehavior.SelectRows
    )

    table.setSelectionMode(
        QAbstractItemView.SelectionMode.SingleSelection
    )

    table.setAlternatingRowColors(True)
    table.setSortingEnabled(False)

    table.verticalHeader().setVisible(False)

    for row, values in enumerate(rows):

        for column, value in enumerate(values):

            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))

            table.setItem(row, column, item)

    table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.ResizeToContents
    )

    table.horizontalHeader().setStretchLastSection(True)

    return table


# Otwieranie okna historii weryfikacji
def show_history(
    history,
    dataframe,
    target_column,
    parent
):

    dialog = ReviewHistoryDialog(
        history,
        dataframe,
        target_column,
        parent
    )

    try:

        dialog.exec()

    finally:

        dialog.deleteLater()


class ActiveLearningDialog(QDialog):

    def __init__(
        self,
        settings,
        history,
        dataframe,
        target_column,
        parent=None
    ):

        super().__init__(parent)

        self.setWindowTitle("Ustawienia Active Learning")
        self.setMinimumWidth(420)

        enabled, strategy, budget = settings

        layout = QVBoxLayout(self)

        # Włączanie aktywnego uczenia
        self.enabled_checkbox = IndicatorCheckBox(
            "Włącz aktywne uczenie"
        )

        self.enabled_checkbox.setChecked(enabled)

        layout.addWidget(self.enabled_checkbox)

        form = QFormLayout()

        # Wybór strategii
        self.strategy_select = QComboBox()

        self.strategy_select.addItems(
            list(STRATEGY_ASCENDING)
        )

        self.strategy_select.setCurrentText(strategy)

        form.addRow(
            "Strategia:",
            self.strategy_select
        )

        # Wybór budżetu
        self.budget_select = QComboBox()

        for value in ALLOWED_BUDGETS:

            self.budget_select.addItem(
                f"{value}%",
                value
            )

        self.budget_select.setCurrentIndex(
            self.budget_select.findData(budget)
        )

        form.addRow(
            "Budżet weryfikacji:",
            self.budget_select
        )

        form.addRow(
            "Podzbiory OOF:",
            QLabel("Maksymalnie 5")
        )

        layout.addLayout(form)

        info = QLabel(
            "Active Learning działa z Random Forest "
            "i Logistic Regression."
        )

        info.setWordWrap(True)

        layout.addWidget(info)

        # Dostęp do historii niezależnie od aktualnego rankingu
        history_button = QPushButton(
            "Historia weryfikacji"
        )

        history_button.clicked.connect(
            lambda: show_history(
                history,
                dataframe,
                target_column,
                self
            )
        )

        layout.addWidget(history_button)

        # Przyciski zatwierdzania i anulowania
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Ok
        ).setText("Zastosuj")

        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setText("Anuluj")

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        self.enabled_checkbox.toggled.connect(
            self.update_controls
        )

        self.update_controls(enabled)

    # Aktualizacja dostępności ustawień
    def update_controls(self, enabled):

        self.strategy_select.setEnabled(enabled)
        self.budget_select.setEnabled(enabled)

    # Pobieranie wybranych ustawień
    def get_settings(self):

        return (
            self.enabled_checkbox.isChecked(),
            self.strategy_select.currentText(),
            self.budget_select.currentData()
        )


class ReviewHistoryDialog(QDialog):

    def __init__(
        self,
        history,
        dataframe,
        target_column,
        parent=None
    ):

        super().__init__(parent)

        self.setWindowTitle(
            "Historia weryfikacji etykiet"
        )

        self.resize(1100, 500)

        layout = QVBoxLayout(self)

        current = history.reviewed_indices(
            dataframe,
            target_column
        )

        layout.addWidget(
            QLabel(
                f"Decyzje: {len(history.entries)} | "
                f"Aktualnie zweryfikowane: {len(current)}"
            )
        )

        # Przygotowanie historii decyzji
        rows = [
            [
                entry.review_id,
                entry.index + 1,
                entry.target_column,
                entry.old_label,
                entry.new_label,
                entry.decision,
                entry.model_name,
                entry.strategy,
                "Aktualna"
                if history.is_current(
                    entry,
                    dataframe,
                    target_column
                )
                else "Nieaktualna"
            ]
            for entry in history.entries
        ]

        headers = [
            "ID",
            "Rekord",
            "Kolumna",
            "Poprzednia etykieta",
            "Nowa etykieta",
            "Decyzja",
            "Model",
            "Strategia",
            "Aktualność"
        ]

        layout.addWidget(
            make_table(headers, rows)
        )

        note = QLabel(
            "Historia dotyczy bieżącej sesji "
            "i nie zmienia raportów błędów."
        )

        note.setWordWrap(True)

        layout.addWidget(note)

        close_button = QPushButton("Zamknij")

        close_button.clicked.connect(self.reject)

        layout.addWidget(close_button)


class LabelReviewDialog(QDialog):

    def __init__(
        self,
        index,
        record,
        candidate,
        classes,
        strategy,
        parent=None
    ):

        super().__init__(parent)

        self.setWindowTitle(
            f"Weryfikacja etykiety — rekord {int(index) + 1}"
        )

        self.resize(700, 500)

        self.new_label = None

        layout = QVBoxLayout(self)

        # Informacje o predykcji modelu
        info = QLabel(
            f"Zapisana etykieta: "
            f"{candidate['Zapisana etykieta']}\n"
            f"Predykcja OOF: "
            f"{candidate['Predykcja OOF']}\n"
            f"{strategy}: "
            f"{candidate['Wartość miary']:.4f}"
        )

        info.setTextFormat(
            Qt.TextFormat.PlainText
        )

        layout.addWidget(info)

        # Wyświetlanie wszystkich cech rekordu
        layout.addWidget(
            make_table(
                ["Kolumna", "Wartość"],
                list(record.items())
            )
        )

        layout.addWidget(
            QLabel("Nowa etykieta:")
        )

        # Wybór wyłącznie spośród dostępnych klas
        self.label_select = QComboBox()

        self.label_select.addItems([
            str(label)
            for label in classes
            if label != candidate["Zapisana etykieta"]
        ])

        self.label_select.setCurrentIndex(-1)

        layout.addWidget(self.label_select)

        note = QLabel(
            "Predykcja modelu jest wskazówką, "
            "nie potwierdzeniem błędu."
        )

        note.setWordWrap(True)

        layout.addWidget(note)

        # Przyciski decyzji użytkownika
        row = QHBoxLayout()

        cancel = QPushButton("Anuluj")

        accept = QPushButton(
            "Zaakceptuj etykietę"
        )

        apply = QPushButton(
            "Zastosuj zmianę"
        )

        apply.setEnabled(False)

        self.label_select.currentIndexChanged.connect(
            lambda i: apply.setEnabled(i >= 0)
        )

        cancel.clicked.connect(self.reject)
        accept.clicked.connect(self.accept_label)
        apply.clicked.connect(self.correct_label)

        for button in (cancel, accept, apply):

            row.addWidget(button)

        layout.addLayout(row)

    # Akceptacja istniejącej etykiety
    def accept_label(self):

        self.new_label = None

        self.accept()

    # Zatwierdzanie nowej etykiety
    def correct_label(self):

        if self.label_select.currentIndex() >= 0:

            self.new_label = (
                self.label_select.currentText()
            )

            self.accept()


class CandidateDialog(QDialog):

    def __init__(
        self,
        batch,
        dataframe,
        classes,
        history,
        review_callback,
        parent=None
    ):

        super().__init__(parent)

        self.setWindowTitle(
            "Kandydaci do weryfikacji"
        )

        self.resize(1200, 600)

        self.batch = batch
        self.dataframe = dataframe
        self.classes = classes
        self.history = history

        self.review_callback = review_callback

        self.indices = batch.table.index.tolist()

        layout = QVBoxLayout(self)

        selection = batch.selection

        # Informacje o przeprowadzonej analizie
        info = QLabel(
            f"Model: {batch.model_name} | "
            f"Kolumna docelowa: {batch.target_column}\n"
            f"Strategia: {selection.strategy} | "
            f"Budżet: {selection.budget_percent}%\n"
            f"Wybrano: {selection.selected_count}/"
            f"{selection.requested_count} | "
            f"Dostępni: {selection.eligible_records}/"
            f"{selection.total_records} | "
            f"Podzbiory OOF: {batch.n_splits}"
        )

        info.setTextFormat(
            Qt.TextFormat.PlainText
        )

        info.setWordWrap(True)

        layout.addWidget(info)

        note = QLabel(
            "Wyniki OOF i zapisane etykiety w tabeli "
            "pochodzą z początku iteracji. "
            "Po korekcie pozostały ranking się nie zmienia. "
            "Kliknij Rozpocznij, aby ponownie wytrenować "
            "model i odświeżyć statystyki."
        )

        note.setWordWrap(True)

        layout.addWidget(note)

        # Przygotowanie tabeli kandydatów
        rows = []

        for values in batch.table.itertuples(
            index=False,
            name=None
        ):

            rows.append([
                f"{float(value):.4f}"
                if (
                    column.startswith("P(")
                    or column == "Wartość miary"
                )
                else str(value)
                for column, value in zip(
                    batch.table.columns,
                    values
                )
            ] + ["Oczekuje"])

        self.table = make_table(
            list(batch.table.columns) + ["Status"],
            rows
        )

        # Wyrównanie wartości liczbowych
        for row in range(len(rows)):

            for column, name in enumerate(
                batch.table.columns
            ):

                if (
                    name in (
                        "Pozycja",
                        "Rekord",
                        "Podzbiór OOF",
                        "Wartość miary"
                    )
                    or name.startswith("P(")
                ):

                    self.table.item(
                        row,
                        column
                    ).setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

        layout.addWidget(self.table)

        # Informacja o postępie weryfikacji grupy
        self.progress = QLabel()

        layout.addWidget(self.progress)

        # Przyciski obsługi kandydatów
        buttons = QHBoxLayout()

        self.review_button = QPushButton(
            "Weryfikuj etykietę"
        )

        self.review_button.clicked.connect(
            self.review_selected
        )

        history_button = QPushButton(
            "Historia weryfikacji"
        )

        history_button.clicked.connect(
            lambda: show_history(
                self.history,
                self.dataframe,
                self.batch.target_column,
                self
            )
        )

        close_button = QPushButton("Zamknij")

        close_button.clicked.connect(self.reject)

        buttons.addWidget(self.review_button)
        buttons.addWidget(history_button)
        buttons.addStretch()
        buttons.addWidget(close_button)

        layout.addLayout(buttons)

        # Obsługa zaznaczenia i podwójnego kliknięcia
        self.table.itemSelectionChanged.connect(
            self.update_button
        )

        self.table.cellDoubleClicked.connect(
            lambda *_: self.review_selected()
        )

        if self.indices:

            self.table.selectRow(0)

        self.refresh_status()

    # Pobieranie aktualnej decyzji z historii
    def current_entry(self, index):

        return self.history.current_entry(
            index,
            self.dataframe,
            self.batch.target_column
        )

    # Aktualizowanie statusów i postępu weryfikacji
    def refresh_status(self):

        completed = 0

        for row, index in enumerate(self.indices):

            entry = self.current_entry(index)

            status = "Oczekuje"

            if entry is not None:

                completed += 1

                status = (
                    f"{entry.decision}: {entry.new_label}"
                )

            item = self.table.item(
                row,
                self.table.columnCount() - 1
            )

            item.setText(status)
            item.setToolTip(status)

        self.progress.setText(
            f"Zweryfikowano w tej grupie: "
            f"{completed}/{len(self.indices)}"
        )

        self.update_button()

    # Blokowanie ponownej weryfikacji zakończonych rekordów
    def update_button(self):

        row = self.table.currentRow()

        self.review_button.setEnabled(
            0 <= row < len(self.indices)
            and self.current_entry(
                self.indices[row]
            ) is None
        )

    # Otwieranie okna weryfikacji wybranej etykiety
    def review_selected(self):

        row = self.table.currentRow()

        if not 0 <= row < len(self.indices):

            return

        index = self.indices[row]

        if self.current_entry(index) is not None:

            return

        dialog = LabelReviewDialog(
            index,
            self.dataframe.loc[index],
            self.batch.table.loc[index],
            self.classes,
            self.batch.selection.strategy,
            self
        )

        try:

            if not dialog.exec():

                return

            self.review_callback(
                index,
                dialog.new_label
            )

        except ValueError as error:

            QMessageBox.warning(
                self,
                "Weryfikacja etykiety",
                str(error)
            )

        finally:

            dialog.deleteLater()

        self.refresh_status()
