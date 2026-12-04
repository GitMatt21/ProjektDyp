from PyQt6.QtWidgets import QMainWindow, QSplitter  # type: ignore
from PyQt6.QtCore import Qt  # type: ignore
from PyQt6.QtGui import QIcon  # type: ignore
import os

from gui.toolbar import Toolbar
from gui.explorer import Explorer
from gui.data_preview import DataPreview
from gui.error_panel import ErrorPanel
from gui.correction_dialog import CorrectionDialog
from gui.statistics_dialog import StatisticsDialog


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("System Walidacji Danych")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.resize(1200, 800)

        # Pasek narzędzi
        self.toolbar = Toolbar(self)
        self.addToolBar(self.toolbar)

        # Przechowywanie statystyk
        self.previous_statistics = None
        self.latest_statistics = None

        # Inicjalizacja interfejsu
        self.init_ui()

    def init_ui(self):

        # Główny splitter poziomy
        main_splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        # Inicjalizacja paneli
        self.explorer = Explorer()
        self.data_preview = DataPreview()
        self.error_panel = ErrorPanel()
        
        # Podłączenie okna korekty
        self.error_panel.error_selected.connect(
            self.open_correction_dialog
        )

        # Dodanie paneli do głównego okna
        main_splitter.addWidget(self.explorer)
        main_splitter.addWidget(self.data_preview)
        main_splitter.addWidget(self.error_panel)

        # Początkowe proporcje paneli
        main_splitter.setSizes([300, 600, 300])

        # Zabezpieczenie przed zwinięciem paneli
        main_splitter.setChildrenCollapsible(False)

        # Ustawienie centralnego widgetu
        self.setCentralWidget(main_splitter)

        # Podłączenie przycisków
        self.toolbar.load_button.clicked.connect(
            self.load_selected_file
        )

        self.toolbar.statistics_button.clicked.connect(
            self.open_statistics_dialog
        )

        self.toolbar.exit_button.clicked.connect(
            self.close
        )

    # Otwieranie okna korekty błędu
    def open_correction_dialog(self, error):

        dialog = CorrectionDialog(
            error_text=error.get("error_text"),
            parent=self,
            row=error.get("row"),
            column=error.get("column"),
            current_value=error.get("current_value")
        )

        dialog.exec()
        dialog.deleteLater()

    # Otwieranie okna statystyk
    def open_statistics_dialog(self):

        dialog = StatisticsDialog(
            previous_statistics=self.previous_statistics,
            latest_statistics=self.latest_statistics,
            parent=self
        )

        dialog.exec()
        dialog.deleteLater()

    # Aktualizacja statystyk
    def update_statistics(self, statistics):

        self.previous_statistics = self.latest_statistics
        self.latest_statistics = statistics.copy()

    # Wczytywanie zawartości pliku
    def load_selected_file(self):

        path = self.explorer.get_selected_path()

        if not path or not os.path.isfile(path):
            self.data_preview.set_text(
                "Proszę zaznaczyć plik do wczytania."
            )
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            self.data_preview.set_text(content)

        except Exception as e:
            self.data_preview.set_text(
                f"Błąd wczytywania pliku:\n{e}"
            )
