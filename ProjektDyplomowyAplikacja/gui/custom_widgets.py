from PyQt6.QtWidgets import (QCheckBox, QStyle, QStyleOptionButton )  # type: ignore

class IndicatorCheckBox(QCheckBox):

    def hitButton(self, pos):

        option = QStyleOptionButton()

        self.initStyleOption(option)

        indicator = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator,
            option, self)

        # Powiększenie obszaru klikalności z każdej strony
        margin = 8

        hit_area = indicator.adjusted(
            -margin,
            -margin,
            margin,
            margin
        )

        return hit_area.contains(pos)