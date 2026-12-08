from dataclasses import dataclass

from ml.active_learning_session import (
    CandidateBatch,
    build_candidates
)

from ml.model_manager import ModelManager
from ml.model_evaluator import evaluate_model
from ml.query_selector import calculate_budget
from ml.query_strategies import STRATEGY_ASCENDING


@dataclass
class CycleResult:

    metrics: dict
    batch: CandidateBatch | None = None
    eligible_records: int | None = None
    selection_error: str | None = None


# Liczenie kandydatów oczekujących na decyzję
def pending_count(batch, history, dataframe):

    if batch is None:

        return 0

    reviewed = history.reviewed_indices(
        dataframe,
        batch.target_column
    )

    return len(
        set(batch.table.index) - reviewed
    )


# Trening, ocena oraz opcjonalny wybór kolejnej grupy
def run_training_cycle(
    prepared,
    split,
    model_name,
    target_column,
    strategy=None,
    budget_percent=10,
    excluded_indices=None,
    *,
    progress=None
):

    # Ochrona zewnętrznego zbioru testowego
    if not split.X_train.index.intersection(
        split.X_test.index
    ).empty:

        raise ValueError(
            "Trening i test nie mogą się nakładać."
        )

    # Trenowanie klasyfikatora
    if progress is not None:

        progress(f"Trenowanie modelu: {model_name}...")

    manager = ModelManager(
        prepared,
        model_name=model_name,
        random_state=42
    )

    manager.train(
        split.X_train,
        split.y_train
    )

    # Ocena modelu
    if progress is not None:

        progress("Ocena modelu na zbiorze testowym...")

    result = CycleResult(
        metrics=evaluate_model(
            manager,
            split.X_test,
            split.y_test
        )
    )

    # Standardowa klasyfikacja bez aktywnego uczenia
    if strategy is None:

        return result

    try:

        # Sprawdzenie konfiguracji wyboru
        if progress is not None:

            progress("Sprawdzanie dostępności kandydatów...")

        if strategy not in STRATEGY_ASCENDING:

            raise ValueError(
                "Nieobsługiwana strategia wyboru."
            )

        calculate_budget(
            len(split.X_train),
            budget_percent
        )

        # Sprawdzenie dostępności kandydatów
        excluded = (
            set()
            if excluded_indices is None
            else set(excluded_indices)
        )

        available = (
            set(split.X_train.index) - excluded
        )

        result.eligible_records = len(available)

        # Po wyczerpaniu puli wykonano już końcowy trening
        if not available:

            return result

        # Generowanie kolejnej grupy kandydatów
        result.batch = build_candidates(
            prepared,
            split,
            model_name,
            target_column,
            strategy,
            budget_percent,
            excluded_indices=excluded,
            progress=progress
        )

    except (
        ValueError,
        TypeError,
        OverflowError
    ) as error:

        result.selection_error = str(error)

    return result
