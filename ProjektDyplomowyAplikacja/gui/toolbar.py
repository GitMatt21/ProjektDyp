from PyQt6.QtWidgets import QToolBar, QPushButton, QLabel, QComboBox, QWidget, QSizePolicy  # type: ignore

class Toolbar(QToolBar):

    def __init__(self, parent=None):
        super().__init__("Opcje", parent)

        self.addWidget(QPushButton("Nowy"))
        self.load_button = QPushButton("Wczytaj")
        self.addWidget(self.load_button)

        self.addSeparator()
        self.addWidget(QLabel("Model:"))
        self.model_select = QComboBox()
        self.model_select.addItems([
            "Random Forest",
            "Logistic Regression",
            "SVM",
            "Isolation Forest"
        ])
        self.addWidget(self.model_select)

        self.addSeparator()
        # Przycisk konfiguracji walidacji
        self.validation_button = QPushButton("Reguły walidacji")
        self.addWidget(self.validation_button)

        self.start_button = QPushButton("Rozpocznij")
        self.addWidget(self.start_button)
    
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

    # Pobieranie wybranego modelu
    def get_selected_model(self):
        return self.model_select.currentText()