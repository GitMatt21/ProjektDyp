from PyQt6.QtWidgets import (
    QCheckBox,
    QStyle,
    QStyleOptionButton
)  # type: ignore


# Checkbox reagujący wyłącznie na kliknięcie pola zaznaczenia
class IndicatorCheckBox(QCheckBox):

    def hitButton(self, pos):

        option = QStyleOptionButton()

        self.initStyleOption(option)

        indicator = self.style().subElementRect(
            QStyle.SubElement.SE_CheckBoxIndicator,
            option,
            self
        )

        return indicator.contains(pos)
