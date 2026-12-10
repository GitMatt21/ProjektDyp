from dataclasses import dataclass

from data.data_validator import validate_data
from data.anomaly_detector import detect_anomalies
from data.error_history import PENDING, merge_history
from ml.data_preprocessor import prepare_data
from ml.data_splitter import split_data
from ml.active_learning_session import ActiveLearningSession, CandidateBatch
from ml.active_learning_cycle import run_training_cycle


@dataclass
class AnalysisResult:

    history: list
    validation_count: int
    anomaly_count: int
    new_count: int
    accepted_count: int
    pending_count: int
    message: str
    session: ActiveLearningSession | None
    iteration: int
    statistics: dict | None = None
    batch: CandidateBatch | None = None
    status_message: str | None = None


# Analiza danych niezależna od interfejsu graficznego
def run_analysis(
    dataframe, rules, model_name, target_column, dataset_name,
    *,
    al_settings=(False, "Self-confidence", 10),
    al_session=None,
    al_history=None,
    previous_errors=(),
    al_iteration=0,
    progress=None
):

    def report(message):

        if progress is not None:

            progress(message)

    enabled, strategy, budget = al_settings

    session = al_session
    iteration = al_iteration

    statistics = None
    batch = None
    status_message = None

    anomaly_count = 0
    anomaly_ran = False

    # Walidacja regułowa
    report("Walidacja regułowa danych...")

    errors = validate_data(dataframe, rules)

    validation_count = len(errors)

    # Wykrywanie anomalii
    if model_name == "Isolation Forest":

        try:

            report("Wykrywanie anomalii...")

            anomalies, analyzed_rows = detect_anomalies(
                dataframe, rules, target_column, errors
            )

            anomaly_count = len(anomalies)

            errors.extend(anomalies)

            anomaly_ran = True

            message = (
                "Rekordy analizowane przez Isolation Forest: "
                f"{analyzed_rows}"
            )

        except (ValueError, OverflowError) as error:

            message = (
                f"Wykrywanie anomalii pominięto:\n{error}"
            )

        if enabled:

            message += (
                "\n\nActive Learning nie jest dostępny "
                "dla Isolation Forest."
            )

    # Klasyfikacja i opcjonalne aktywne uczenie
    elif model_name in (
        "Random Forest",
        "Logistic Regression"
    ):

        try:

            report("Przygotowanie danych i podziału...")

            # Inicjalizacja sesji wraz z jednorazowym przygotowaniem danych
            if enabled and session is None:

                session, prepared, split = (
                    ActiveLearningSession.create_with_split(
                        dataframe,
                        target_column,
                        rules
                    )
                )

            # Przygotowanie aktualnych danych istniejącej sesji
            elif session is not None:

                prepared, split = session.prepare_split(
                    dataframe, target_column, rules
                )

            # Standardowa klasyfikacja
            else:

                prepared = prepare_data(
                    dataframe, target_column, rules
                )

                split = split_data(prepared)

            reviewed = (
                set() if al_history is None
                else al_history.reviewed_indices(
                    dataframe, target_column
                )
            )

            # Przekazywanie komunikatów z treningu i wyboru kandydatów
            cycle = run_training_cycle(
                prepared,
                split,
                model_name,
                target_column,
                strategy=strategy if enabled else None,
                budget_percent=budget,
                excluded_indices=reviewed,
                progress=report
            )

            metrics = cycle.metrics

            train_count = len(split.X_train)
            test_count = len(split.X_test)

            omitted = (
                len(dataframe) - train_count - test_count
            )

            statistics = {
                "model": model_name,
                "dataset": dataset_name,
                "detected_errors": validation_count,
                **metrics
            }

            message = (
                "Trenowanie i ocena zakończone.\n"
                f"Rekordy uczące: {train_count}\n"
                f"Rekordy testowe: {test_count}\n"
                f"Pominięte rekordy: {omitted}\n"
                f"Accuracy: {metrics['accuracy']:.4f}\n"
                f"F1 macro: {metrics['f1']:.4f}\n"
                "Pełne wyniki dostępne w oknie Statystyki."
            )

            if session is not None:

                message += (
                    "\nPodział danych utrwalony "
                    "do ponownego wczytania zbioru."
                )

            if split.overlapping_test_rows:

                message += (
                    "\n\nUwaga: identyczne cechy w treningu i teście: "
                    f"{split.overlapping_test_rows} rekordów testowych."
                )

            # Obsługa wyniku aktywnego uczenia
            if enabled:

                verified = len(
                    set(split.X_train.index) & reviewed
                )

                if cycle.selection_error is not None:

                    message += (
                        "\n\nActive Learning pominięto:\n"
                        f"{cycle.selection_error}"
                    )

                elif cycle.batch is None:

                    status_message = (
                        "Active Learning: brak dostępnych kandydatów."
                    )

                    message += (
                        f"\n\n{status_message}\n"
                        f"Zweryfikowane rekordy uczące: "
                        f"{verified}/{train_count}\n"
                        "Wykonano trening na aktualnych danych "
                        "bez kolejnego OOF."
                    )

                else:

                    batch = cycle.batch

                    iteration += 1

                    selection = batch.selection

                    status_message = (
                        f"Active Learning — iteracja {iteration}"
                    )

                    message += (
                        f"\n\n{status_message}\n"
                        f"Strategia: {strategy} | Budżet: {budget}%\n"
                        f"Zweryfikowane rekordy uczące: "
                        f"{verified}/{train_count}\n"
                        f"Dostępni kandydaci: "
                        f"{selection.eligible_records}\n"
                        f"Wybrani kandydaci: "
                        f"{selection.selected_count}/"
                        f"{selection.requested_count}\n"
                        f"Podzbiory OOF: {batch.n_splits}\n"
                        "Wyniki dostępne pod przyciskiem Kandydaci."
                    )

        except (
            ValueError,
            TypeError,
            OverflowError
        ) as error:

            message = (
                "Trenowanie pominięto lub nie powiodło się:\n"
                f"{error}\n\n"
                "Statystyki pozostają bez zmian."
            )

            statistics = None
            batch = None
            iteration = al_iteration
            status_message = None

    else:

        message = (
            "Nieobsługiwany model. "
            "Wykonano walidację regułową."
        )

    # Przygotowanie zgłoszeń z pierwotnymi numerami rekordów
    report("Przygotowanie wyników i historii zgłoszeń...")

    errors.sort(
        key=lambda error: error["row"]
    )

    detected_errors = []

    for error in errors:

        row = error["row"]
        column = error["column"]
        current_value = error["current_value"]

        if column is None and row is not None:

            record = dataframe.iloc[row - 1]

            current_value = " | ".join(
                f"{name}: {value!r}"
                for name, value in record.items()
            )

        if row is not None:

            row = int(dataframe.index[row - 1]) + 1

        detected_errors.append({
            "error_text": error["error_text"],
            "row": row,
            "column": column,
            "current_value": current_value
        })

    # Łączenie historii z bieżącymi wynikami
    history, new_count, accepted_count = merge_history(
        previous=previous_errors,
        detected=detected_errors,
        dataframe=dataframe,
        rules=rules,
        target_column=target_column,
        anomaly_ran=anomaly_ran
    )

    return AnalysisResult(
        history=history,
        validation_count=validation_count,
        anomaly_count=anomaly_count,
        new_count=new_count,
        accepted_count=accepted_count,
        pending_count=sum(
            error["status"] == PENDING
            for error in history
        ),
        message=message,
        session=session,
        iteration=iteration,
        statistics=statistics,
        batch=batch,
        status_message=status_message
    )
