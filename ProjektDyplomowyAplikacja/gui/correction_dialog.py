from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, 
                             QLineEdit, QPushButton )  # type: ignore
from PyQt6.QtCore import Qt  # type: ignore

class CorrectionDialog(QDialog):

    def __init__(
        self,
        error_text,
        parent=None,
        row=None,
        column=None,
        current_value=None
    ):
        super().__init__(parent)

        self.setWindowTitle("Korekta błędu")
        self.setFixedSize(550, 200)
        self.setModal(True)

        self.action = None
        self.new_value = None

        #Główny layout
        layout = QVBoxLayout(self)

        #Informacje o błędzie
        layout.addWidget(QLabel("Informacje o błędzie"))

        error_label = QLabel(error_text)
        error_label.setTextFormat(Qt.TextFormat.PlainText)
        error_label.setWordWrap(True)
        layout.addWidget(error_label)

        #Szczegóły błędu
        form_layout = QFormLayout()

        row_label = QLabel(
            str(row) if row is not None else "Brak danych"
        )

        column_label = QLabel(
            str(column) if column is not None else "Brak danych"
        )
        column_label.setTextFormat(Qt.TextFormat.PlainText)

        form_layout.addRow("Rekord:", row_label)
        form_layout.addRow("Kolumna:", column_label)

        #Obecna wartość
        self.current_value = QLineEdit()
        self.current_value.setReadOnly(True)

        if current_value is not None:
            self.current_value.setText(str(current_value))
        else:
            self.current_value.setPlaceholderText("Brak danych")

        form_layout.addRow("Obecna wartość:", self.current_value)

        #Nowa wartość
        self.editor = QLineEdit()
        self.editor.setPlaceholderText("Wprowadź poprawną wartość")

        form_layout.addRow("Nowa wartość:", self.editor)

        layout.addLayout(form_layout)

        #Przyciski
        button_layout = QHBoxLayout()

        self.cancel_button = QPushButton("Anuluj")
        self.valid_button = QPushButton("Oznacz jako poprawny")
        self.apply_button = QPushButton("Zastosuj poprawkę")

        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.valid_button)
        button_layout.addWidget(self.apply_button)

        layout.addLayout(button_layout)

        #Podłączenie przycisków
        self.cancel_button.clicked.connect(self.reject)
        self.valid_button.clicked.connect(self.mark_as_valid)
        self.apply_button.clicked.connect(self.apply_correction)

        #Blokada zapisu do czasu integracji z danymi
        self.valid_button.setEnabled(True)
        self.apply_button.setEnabled(True)

    #Oznaczenie wartości jako poprawnej
    def mark_as_valid(self):
        self.action = "valid"
        self.accept()

    #Zatwierdzenie nowej wartości
    def apply_correction(self):
        self.new_value = self.editor.text()
        self.action = "correct"
        self.accept()
