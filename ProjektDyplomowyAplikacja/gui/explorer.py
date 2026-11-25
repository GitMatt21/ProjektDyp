from PyQt6.QtWidgets import ( QWidget, QLabel, QVBoxLayout, QTreeView, QFileDialog, QInputDialog, QPushButton, QHBoxLayout,QMessageBox) # type: ignore
from PyQt6.QtGui import QFileSystemModel, QPalette, QColor  # type: ignore
from PyQt6.QtGui import QFileSystemModel # type: ignore
from PyQt6.QtWidgets import QHeaderView # type: ignore
from PyQt6.QtCore import Qt # type: ignore

import os
import shutil


class Explorer(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedWidth(400)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Eksplorator plików"))

        # --- MODEL SYSTEMU PLIKÓW ---
        self.model = QFileSystemModel()
        self.root_path = os.path.join(os.getcwd(), "data")
        os.makedirs(self.root_path, exist_ok=True)
        self.last_clicked_index = None
        self.model.setRootPath(self.root_path)

        # --- TREEVIEW ---
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIndex(self.model.index(self.root_path))
        self.tree.setSelectionMode(QTreeView.SelectionMode.SingleSelection)
        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(True)
        self.tree.clicked.connect(self.handle_click)
        self.tree.setIndentation(10)
        self.tree.setUniformRowHeights(True)

        # --- Nagłówek ---
        header = self.tree.header()
        header.setSectionsMovable(False)
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        # --- Podświetlenie wyboru ---
        palette = self.tree.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor(50, 150, 255))
        palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.white)
        self.tree.setPalette(palette)

        layout.addWidget(self.tree)

        # --- PASEK PRZYCISKÓW ---
        button_layout = QHBoxLayout()
        add_file_btn = QPushButton("Nowy plik")
        add_folder_btn = QPushButton("Nowy folder")
        import_btn = QPushButton("Importuj")
        delete_btn = QPushButton("Usuń")

        add_file_btn.clicked.connect(self.create_file)
        add_folder_btn.clicked.connect(self.create_folder)
        import_btn.clicked.connect(self.import_file)
        delete_btn.clicked.connect(self.delete_item)

        button_layout.addWidget(add_file_btn)
        button_layout.addWidget(add_folder_btn)
        button_layout.addWidget(import_btn)
        button_layout.addWidget(delete_btn)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def handle_click(self, index):
        if self.last_clicked_index == index:
            self.tree.selectionModel().clearSelection()
            self.last_clicked_index = None
        else:
            self.last_clicked_index = index

    # --- POMOCNICZE ---
    def get_selected_path(self):
        index = self.tree.currentIndex()
        if not index.isValid():
            return self.root_path
        return self.model.filePath(index)

    def refresh(self, path):
        """Odśwież folder w drzewie"""
        if os.path.isfile(path):
            path = os.path.dirname(path)
        self.model.directoryLoaded.emit(path)

    # --- FUNKCJE PRZYCISKÓW ---
    def create_folder(self):
        name, ok = QInputDialog.getText(self, "Nowy folder", "Nazwa folderu:")
        if ok and name:
            selected_path = self.get_selected_path()
            if os.path.isfile(selected_path):
                selected_path = os.path.dirname(selected_path)
            path = os.path.join(selected_path, name)
            os.makedirs(path, exist_ok=True)
            self.refresh(selected_path)

    def create_file(self):
        name, ok = QInputDialog.getText(self, "Nowy plik", "Nazwa pliku:")
        if ok and name:
            selected_path = self.get_selected_path()
            if os.path.isfile(selected_path):
                selected_path = os.path.dirname(selected_path)
            path = os.path.join(selected_path, name)
            with open(path, "w") as f:
                f.write("")
            self.refresh(selected_path)

    def import_file(self):
        file, _ = QFileDialog.getOpenFileName(self, "Wybierz plik")
        if file:
            selected_path = self.get_selected_path()
            if os.path.isfile(selected_path):
                selected_path = os.path.dirname(selected_path)
            destination = os.path.join(selected_path, os.path.basename(file))
            shutil.copy(file, destination)
            self.refresh(selected_path)

    def delete_item(self):
        path = self.get_selected_path()
        if not path:
            return
        reply = QMessageBox.question(
            self,
            "Usuń",
            f"Czy na pewno usunąć?\n{path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if os.path.isfile(path):
                os.remove(path)
            elif os.path.isdir(path):
                shutil.rmtree(path)
            parent_path = os.path.dirname(path)
            self.refresh(parent_path)