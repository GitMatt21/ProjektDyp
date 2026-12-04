from PyQt6.QtWidgets import QToolBar, QPushButton, QLabel, QComboBox, QWidget, QSizePolicy  # type: ignore

class Toolbar(QToolBar):

    def __init__(self, parent=None):
        super().__init__("Opcje", parent)

        self.addWidget(QPushButton("Nowy"))
        self.load_button = QPushButton("Wczytaj")
        self.addWidget(self.load_button)

        self.addSeparator()
        self.addWidget(QLabel("Model:"))
        model_select = QComboBox()
        model_select.addItems([
            "Random Forest",
            "Logistic Regression",
            "SVM"
        ])

        self.addWidget(model_select)
        self.addSeparator()
        self.addWidget(QPushButton("Rozpocznij"))
        self.addSeparator()

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.addWidget(spacer)

        #Przycisk statystyk wyrówany do prawej
        self.statistics_button = QPushButton("Statystyki")
        self.addWidget(self.statistics_button)

        #Przycisk Wyjdź wyrównany do prawej
        self.exit_button = QPushButton("Wyjdź")
        self.addWidget(self.exit_button)