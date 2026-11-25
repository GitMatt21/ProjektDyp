from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextEdit, QPushButton #type: ignore
from PyQt6.QtCore import QTimer #type: ignore
from gui.notification import Notification
from utils.report_logger import save_changes
from utils.report_logger import log_error

class CorrectionPanel(QWidget):

    def __init__(self):

        super().__init__()
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Popraw dane"))
        self.editor = QTextEdit()
        layout.addWidget(self.editor)
        button = QPushButton("Zastosuj poprawkę")
        button.clicked.connect(self.apply_changes)
        layout.addWidget(button)
        self.setLayout(layout)

        self.error_panel = None
        self.current_error_text = None

    def load_error(self, error_text):
        self.current_error_text = error_text
        line_data = ["3", "9.9", "20.1", "?"]
        html = f"""
        {line_data[0]}, {line_data[1]}, {line_data[2]}, 
        <span style="color:red;font-weight:bold">{line_data[3]}</span>
        """
        self.editor.setHtml(html)
        log_error(f"Niepoprawna wartość '{line_data[3]}' w linii {line_data[0]}")

    def apply_changes(self):
        text = self.editor.toPlainText()
        changes = [line.strip() for line in text.splitlines() if line.strip()]
        if not changes:
            return
        save_changes(*changes)

     #   #Usuwa błąd z ErrorPanel
        if self.error_panel and self.current_error_text:
            self.error_panel.remove_error(self.current_error_text)

        self.editor.clear()
        Notification(self, "Saved..")
