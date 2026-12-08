from dataclasses import dataclass
from numbers import Integral

import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from ml.query_strategies import STRATEGY_ASCENDING


ALLOWED_BUDGETS = (1, 2, 5, 10)

UNCERTAINTY_STRATEGIES = (
    "Least confidence",
    "Margin sampling",
    "Entropy sampling"
)


@dataclass
class SelectionResult:

    strategy: str
    budget_percent: int
    total_records: int
    eligible_records: int
    requested_count: int
    ranking: pd.DataFrame
    selected: pd.DataFrame

    @property
    def selected_count(self):

        return len(self.selected)


# Obliczanie liczby rekordów z zaokrągleniem w górę
def calculate_budget(total_records, budget_percent):

    if (
        isinstance(total_records, bool)
        or not isinstance(total_records, Integral)
        or total_records < 0
    ):

        raise ValueError(
            "Niepoprawna liczba rekordów."
        )

    if (
        isinstance(budget_percent, bool)
        or not isinstance(budget_percent, Integral)
        or budget_percent not in ALLOWED_BUDGETS
    ):

        raise ValueError(
            "Dozwolone budżety: 1%, 2%, 5%, 10%."
        )

    return (
        int(total_records) * int(budget_percent) + 99
    ) // 100


# Tworzenie rankingu dostępnych rekordów
def rank_records(
    scores,
    strategy,
    excluded_indices=None
):

    if strategy not in STRATEGY_ASCENDING:

        raise ValueError(
            "Nieobsługiwana strategia wyboru."
        )

    if (
        not scores.index.is_unique
        or scores.index.hasnans
        or not scores.columns.is_unique
        or not set(STRATEGY_ASCENDING).issubset(scores.columns)
    ):

        raise ValueError(
            "Niepoprawna macierz miar strategii."
        )

    # Sprawdzenie wartości miar
    try:

        numeric_scores = scores[
            list(STRATEGY_ASCENDING)
        ].astype(float)

    except (TypeError, ValueError, OverflowError) as error:

        raise ValueError(
            "Miary muszą być liczbami."
        ) from error

    if not np.isfinite(numeric_scores.to_numpy()).all():

        raise ValueError(
            "Miary muszą mieć skończone wartości."
        )

    # Pomijanie wcześniej zweryfikowanych rekordów
    eligible = numeric_scores

    if excluded_indices is not None:

        eligible = eligible.loc[
            ~eligible.index.isin(excluded_indices)
        ]

    # Wspólny klucz sortowania dla strategii niepewności
    if strategy in UNCERTAINTY_STRATEGIES:

        sort_key = eligible[
            "Least confidence"
        ].round(12)

        ascending = False

    else:

        sort_key = eligible[strategy]

        ascending = STRATEGY_ASCENDING[strategy]

    # Stabilne sortowanie zachowuje kolejność przy remisie
    ordered_indices = sort_key.sort_values(
        ascending=ascending,
        kind="stable"
    ).index

    # Zachowanie oryginalnych indeksów i surowych wartości miary
    ranking = pd.DataFrame({
        "rank": np.arange(
            1,
            len(ordered_indices) + 1
        ),
        "score": eligible.loc[
            ordered_indices,
            strategy
        ].to_numpy()
    }, index=ordered_indices)

    return ranking


# Wybieranie rekordów według strategii i budżetu
def select_records(
    scores,
    strategy,
    budget_percent=10,
    excluded_indices=None
):

    total_records = len(scores)

    requested_count = calculate_budget(
        total_records,
        budget_percent
    )

    ranking = rank_records(
        scores,
        strategy,
        excluded_indices
    )

    # Ograniczenie budżetu do liczby dostępnych rekordów
    selected_count = min(
        requested_count,
        len(ranking)
    )

    selected = ranking.head(
        selected_count
    ).copy()

    return SelectionResult(
        strategy=strategy,
        budget_percent=int(budget_percent),
        total_records=total_records,
        eligible_records=len(ranking),
        requested_count=requested_count,
        ranking=ranking,
        selected=selected
    )
