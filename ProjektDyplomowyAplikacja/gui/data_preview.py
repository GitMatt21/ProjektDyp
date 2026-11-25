from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextEdit  # type: ignore

class DataPreview(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Podgląd danych"))

        # QTextEdit jako atrybut
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)  # tylko do podglądu

        layout.addWidget(self.preview)
        self.setLayout(layout)

    def set_text(self, text: str):
        """Ustaw zawartość podglądu"""
        self.preview.setText(text)