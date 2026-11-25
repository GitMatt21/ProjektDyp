from PyQt6.QtWidgets import QMainWindow, QSplitter, QWidget, QVBoxLayout  # type: ignore
from PyQt6.QtCore import Qt  # type: ignore
from PyQt6.QtGui import QIcon #type: ignore
import os

from gui.toolbar import Toolbar
from gui.explorer import Explorer
from gui.data_preview import DataPreview
from gui.error_panel import ErrorPanel
from gui.correction_panel import CorrectionPanel
from gui.visualization import Visualization
from utils.report_logger import init_report


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("System Walidacji Danych")
        self.setWindowIcon(QIcon("assets/icon.ico"))
        self.resize(1200, 800)

        # --- Toolbar ---
        self.toolbar = Toolbar(self)
        self.addToolBar(self.toolbar)

        # --- Inicjalizacja UI ---
        self.init_ui()

    def init_ui(self):

        # --- Główny splitter (poziomy) ---
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # --- Explorer po lewej ---
        self.explorer = Explorer()
        main_splitter.addWidget(self.explorer)

        # --- Prawa część okna ---
        right_widget = QWidget()
        right_layout = QVBoxLayout()

        # --- Splitter górny i dolny ---
        top_splitter = QSplitter(Qt.Orientation.Horizontal)
        bottom_splitter = QSplitter(Qt.Orientation.Horizontal)

        # --- Panelek DataPreview po lewej górnej ---
        self.data_preview = DataPreview()
        self.error_panel = ErrorPanel()

        # --- Panelek korekcji i wizualizacji ---
        self.correction_panel = CorrectionPanel()
        self.error_panel.error_selected.connect(self.correction_panel.load_error)
        visualization = Visualization()

        # --- Dodanie widgetów do splitterów ---
        top_splitter.addWidget(self.data_preview)
        top_splitter.addWidget(self.error_panel)

        bottom_splitter.addWidget(self.correction_panel)
        self.correction_panel.error_panel = self.error_panel
        bottom_splitter.addWidget(visualization)

        # --- Ułożenie prawych paneli w layout ---
        right_layout.addWidget(top_splitter)
        right_layout.addWidget(bottom_splitter)
        right_widget.setLayout(right_layout)

        # --- Dodanie prawego widgetu do głównego splittera ---
        main_splitter.addWidget(right_widget)
        main_splitter.setSizes([300, 900])

        # --- Ustawienie centralnego widgetu ---
        self.setCentralWidget(main_splitter)

        # --- Podłączenie przycisków w toolbarze ---
        self.toolbar.load_button.clicked.connect(self.load_selected_file) #"Wczytaj"
        self.toolbar.exit_button.clicked.connect(self.close)  #"Wyjdź"

        # --- Inicjalizacja loggera raportu ---
        init_report()

    # Funkcja wczytująca zawartość pliku
    def load_selected_file(self):
        path = self.explorer.get_selected_path()
        if not path or not os.path.isfile(path):
            self.data_preview.set_text("Proszę zaznaczyć plik do wczytania.")
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.data_preview.set_text(content)
        except Exception as e:
            self.data_preview.set_text(f"Błąd wczytywania pliku:\n{e}")