from PyQt6.QtWidgets import QLabel #type: ignore
from PyQt6.QtCore import QTimer, Qt #type: ignore
from PyQt6.QtGui import QFont #type: ignore


class Notification(QLabel):

    def __init__(self, parent, message="Saved...", duration=2000):

        super().__init__(parent)
        self.setText(message)
        self.setFixedSize(100, 50)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFont(QFont("Segoe UI", 10))

        self.setStyleSheet("""
            QLabel {
                background-color: #2b2b2b;
                color: white;
                border-radius: 10px;
                border: 1px solid #444;
            }
        """)

        self.adjust_position()
        self.show()
        QTimer.singleShot(duration, self.close)

    def adjust_position(self):

        parent_rect = self.parent().rect()
        x = parent_rect.width() - self.width() - 20
        y = parent_rect.height() - self.height() - 20
        self.move(x, y)