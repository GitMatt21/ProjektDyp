
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QFileSystemModel, QTreeView  # type: ignore

class ExplorerPanel(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()

        self.model = QFileSystemModel()
        self.model.setRootPath("")

        self.tree = QTreeView()
        self.tree.setModel(self.model)

        layout.addWidget(self.tree)

        self.setLayout(layout)

