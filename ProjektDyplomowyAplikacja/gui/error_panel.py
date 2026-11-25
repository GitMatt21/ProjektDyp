from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget  # type: ignore
from PyQt6.QtCore import Qt # type: ignore
from PyQt6.QtCore import pyqtSignal  # type: ignore

class ErrorPanel(QWidget):

    error_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Znalezione błędy"))

        self.errors = QListWidget()
        self.errors.addItems([
            "Błąd: niepoprawna etykieta | linia 3",
            "Błąd: wartość odstająca | linia 2",
            "Błąd: niepoprawna etykieta | linia 34",
            "Błąd: wartość odstająca | linia 78",
            "Błąd: brak wartości | linia 102"
        ])

        self.errors.itemClicked.connect(self.error_clicked)
        layout.addWidget(self.errors)
        self.setLayout(layout)

    #Wyświetl błąd
    def error_clicked(self, item):
        self.error_selected.emit(item.text())
        
    #Usuwa błąd
    def remove_error(self, error_text):
        matching_items = self.errors.findItems(error_text, Qt.MatchFlag.MatchExactly)
        for item in matching_items:
            row = self.errors.row(item)
            self.errors.takeItem(row)