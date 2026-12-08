from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot  # type: ignore

from analysis_service import run_analysis


# Wykonywanie analizy poza głównym wątkiem interfejsu
class AnalysisWorker(QObject):

    progress = pyqtSignal(str)

    completed = pyqtSignal(object, object)

    def __init__(self, **analysis_arguments):

        super().__init__()

        self.analysis_arguments = analysis_arguments

    @pyqtSlot()
    def run(self):

        try:

            result = run_analysis(
                **self.analysis_arguments,
                progress=self.progress.emit
            )

        except Exception as error:

            self.completed.emit(
                None,
                f"{type(error).__name__}: {error}"
            )

        else:

            self.completed.emit(result, None)
