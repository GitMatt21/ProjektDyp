from PyQt6.QtWidgets import ( QWidget, QLabel, QVBoxLayout, QTreeView, QFileDialog,
    QInputDialog, QPushButton, QHBoxLayout, QMessageBox, QHeaderView )  # type: ignore

from PyQt6.QtGui import QFileSystemModel, QPalette, QColor # type: ignore

from PyQt6.QtCore import Qt  # type: ignore

from pathlib import Path
import shutil


class Explorer(QWidget):

    def __init__(self):
        super().__init__()

        self.setFixedWidth(400)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Eksplorator plików"))

        # Katalog danych użytkownika
        application_path = Path(__file__).resolve().parents[1]
        self.root_path = application_path / "datasets"
        self.root_path.mkdir(exist_ok=True)
        self.root_path = self.root_path.resolve()

        # Model systemu plików
        self.model = QFileSystemModel()
        self.model.setRootPath(str(self.root_path))
        self.model.setReadOnly(True)

        # Drzewo plików
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIndex(
            self.model.index(str(self.root_path))
        )

        self.tree.setSelectionMode(
            QTreeView.SelectionMode.SingleSelection
        )

        self.tree.setSelectionBehavior(
            QTreeView.SelectionBehavior.SelectRows
        )

        self.tree.setAlternatingRowColors(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setIndentation(10)
        self.tree.setUniformRowHeights(True)

        # Nagłówek eksploratora
        header = self.tree.header()
        header.setSectionsMovable(False)
        header.setStretchLastSection(False)

        header.setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        header.setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )

        header.setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
        )

        # Podświetlenie zaznaczenia
        palette = self.tree.palette()

        palette.setColor(
            QPalette.ColorRole.Highlight,
            QColor(50, 150, 255)
        )

        palette.setColor(
            QPalette.ColorRole.HighlightedText,
            Qt.GlobalColor.white
        )

        self.tree.setPalette(palette)

        layout.addWidget(self.tree)

        # Przyciski eksploratora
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

    # Pobieranie zaznaczonej ścieżki
    def get_selected_path(self):

        indexes = self.tree.selectionModel().selectedRows()

        if not indexes:
            return None

        path = Path(self.model.filePath(indexes[0]))

        if path.is_symlink():
            return None

        path = path.resolve()

        if not path.is_relative_to(self.root_path):
            return None

        return str(path)

    # Pobieranie katalogu docelowego
    def get_target_directory(self):

        selected_path = self.get_selected_path()

        if selected_path is None:
            return self.root_path

        path = Path(selected_path)

        if path.is_file():
            return path.parent

        return path

    # Sprawdzanie poprawności nazwy
    def validate_name(self, name):

        name = name.strip()

        if (
            not name
            or name in (".", "..")
            or any(char in name for char in '\\/:*?"<>|')
            or name.endswith(".")
        ):
            raise ValueError("Niepoprawna nazwa pliku lub folderu.")

        return name

    # Przygotowanie ścieżki nowego elementu
    def get_new_path(self, name):

        name = self.validate_name(name)

        path = self.get_target_directory() / name

        if path.exists() or path.is_symlink():
            raise FileExistsError(
                "Plik lub folder o tej nazwie już istnieje."
            )

        if not path.resolve().is_relative_to(self.root_path):
            raise ValueError("Niedozwolona ścieżka.")

        return path

    # Wyświetlanie komunikatu o błędzie
    def show_error(self, error):

        QMessageBox.warning(
            self,
            "Błąd operacji",
            str(error)
        )

    # Tworzenie folderu
    def create_folder(self):

        name, ok = QInputDialog.getText(
            self,
            "Nowy folder",
            "Nazwa folderu:"
        )

        if not ok:
            return

        try:
            path = self.get_new_path(name)
            path.mkdir()

        except (OSError, ValueError) as error:
            self.show_error(error)

    # Tworzenie pliku
    def create_file(self):

        name, ok = QInputDialog.getText(
            self,
            "Nowy plik",
            "Nazwa pliku:"
        )

        if not ok:
            return

        try:
            path = self.get_new_path(name)
            path.touch(exist_ok=False)

        except (OSError, ValueError) as error:
            self.show_error(error)

    # Importowanie pliku
    def import_file(self):

        file, _ = QFileDialog.getOpenFileName(
            self,
            "Wybierz plik"
        )

        if not file:
            return

        try:
            source = Path(file)
            destination = self.get_new_path(source.name)

            shutil.copy2(source, destination)

        except (OSError, ValueError) as error:
            self.show_error(error)

    # Usuwanie zaznaczonego elementu
    def delete_item(self):

        selected_path = self.get_selected_path()

        if selected_path is None:
            return

        path = Path(selected_path)

        # Zabezpieczenie katalogu głównego
        if (
            path == self.root_path
            or not path.is_relative_to(self.root_path)
        ):
            self.show_error(
                "Nie można usunąć tego katalogu."
            )
            return

        reply = QMessageBox.question(
            self,
            "Usuń",
            f"Czy na pewno usunąć?\n{path.name}",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            if path.is_file():
                path.unlink()

            elif path.is_dir():
                shutil.rmtree(path)

        except OSError as error:
            self.show_error(error)
