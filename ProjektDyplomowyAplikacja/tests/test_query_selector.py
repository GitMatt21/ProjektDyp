from pathlib import Path

import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data
from ml.active_learning import generate_oof_predictions

from ml.query_strategies import (
    calculate_strategy_scores,
    STRATEGY_ASCENDING
)

from ml.query_selector import (
    calculate_budget,
    rank_records,
    select_records
)


# Sprawdzenie obliczania budżetów
expected_budgets = {
    1: 2,
    2: 3,
    5: 7,
    10: 14
}

print("TEST BUDŻETÓW:")

for budget, expected in expected_budgets.items():

    count = calculate_budget(140, budget)

    assert count == expected

    print(f"{budget}%: {count} rekordów")

assert calculate_budget(0, 10) == 0
assert calculate_budget(1, 1) == 1

print("TEST OBLICZANIA BUDŻETU: OK")


# Sprawdzenie odrzucania niepoprawnych budżetów
invalid_budgets = [0, -1, 3, 15, 100, 1.5, True]

for budget in invalid_budgets:

    try:

        calculate_budget(140, budget)

    except ValueError:

        pass

    else:

        raise AssertionError(
            "Nie odrzucono niepoprawnego budżetu."
        )

print("TEST NIEPOPRAWNYCH BUDŻETÓW: OK")


# Przygotowanie przykładowych prawdopodobieństw
probabilities = pd.DataFrame(
    [
        [0.50, 0.50],
        [0.95, 0.05],
        [0.05, 0.95],
        [1.00, 0.00],
        [0.00, 1.00]
    ],
    index=[10, 20, 30, 40, 50],
    columns=["0", "1"]
)

y = pd.Series(
    ["0", "1", "1", "0", "0"],
    index=probabilities.index
)

scores = calculate_strategy_scores(
    probabilities,
    y
)

original_scores = scores.copy(deep=True)


# Oczekiwane rankingi poszczególnych strategii
expected_rankings = {
    "Random sampling": [30, 10, 40, 20, 50],
    "Least confidence": [10, 20, 30, 40, 50],
    "Margin sampling": [10, 20, 30, 40, 50],
    "Entropy sampling": [10, 20, 30, 40, 50],
    "Self-confidence": [50, 20, 10, 30, 40]
}

print("\nTEST RANKINGÓW:")

for strategy, expected in expected_rankings.items():

    ranking = rank_records(
        scores,
        strategy
    )

    assert ranking.index.tolist() == expected

    assert ranking["rank"].tolist() == [
        1, 2, 3, 4, 5
    ]

    np.testing.assert_array_equal(
        ranking["score"],
        scores.loc[expected, strategy]
    )

    print(
        f"{strategy}: {ranking.index.tolist()}"
    )

print("TEST RANKINGÓW I REMISÓW: OK")


# Sprawdzenie wykluczania zweryfikowanych rekordów
result = select_records(
    scores,
    strategy="Self-confidence",
    budget_percent=10,
    excluded_indices=[50, 20]
)

assert result.total_records == 5
assert result.eligible_records == 3
assert result.requested_count == 1
assert result.selected_count == 1

assert result.selected.index.tolist() == [10]

print("\nTEST WYKLUCZANIA REKORDÓW: OK")


# Sprawdzenie braku dostępnych kandydatów
result = select_records(
    scores,
    strategy="Self-confidence",
    budget_percent=10,
    excluded_indices=scores.index
)

assert result.requested_count == 1
assert result.eligible_records == 0
assert result.selected_count == 0

assert result.selected.empty
assert result.ranking.empty

print("TEST BRAKU KANDYDATÓW: OK")


# Sprawdzenie pustej puli rekordów
result = select_records(
    scores.iloc[:0],
    strategy="Self-confidence",
    budget_percent=10
)

assert result.total_records == 0
assert result.requested_count == 0
assert result.selected_count == 0

print("TEST PUSTEJ PULI: OK")


# Sprawdzenie zachowania oryginalnych miar
pd.testing.assert_frame_equal(
    scores,
    original_scores
)

print("TEST ZACHOWANIA MIAR: OK")


# Wczytywanie danych aktywnego uczenia
root = Path(__file__).resolve().parent.parent

frame = load_csv(
    root / "datasets" / "test_active_learning.csv"
)

original_frame = frame.copy(deep=True)

reference = pd.read_csv(
    root / "test_fixtures" / "active_learning_reference.csv",
    dtype={
        "original_label": str,
        "stored_label": str
    }
).set_index("record")

reference.index = reference.index - 1

assert reference.index.equals(frame.index)

assert (
    reference["stored_label"].tolist()
    == frame["income"].tolist()
)


# Odtworzenie zapisanego podziału danych
train_indices = reference.index[
    reference["subset"] == "train"
]

test_indices = reference.index[
    reference["subset"] == "test"
]

assert len(train_indices) == 140
assert len(test_indices) == 60

assert train_indices.intersection(
    test_indices
).empty


# Pobieranie maski celowo zmienionych etykiet
flipped_indices = reference.index[
    reference["flipped"] == 1
]

assert len(flipped_indices) == 14

assert flipped_indices.difference(
    train_indices
).empty


# Przygotowanie reguł walidacji
rules = {
    "age": {
        "type": "integer",
        "min": 0,
        "max": 120
    },
    "hours-per-week": {
        "type": "integer",
        "min": 0,
        "max": 168
    }
}

# Przygotowanie danych uczących
prepared = prepare_data(
    frame,
    "income",
    rules
)

X_train = prepared.X.loc[train_indices]
y_train = prepared.y.loc[train_indices]


# Testowanie obu klasyfikatorów
for model_name in (
    "Random Forest",
    "Logistic Regression"
):

    print("\n" + "=" * 65)
    print("MODEL:", model_name)
    print("=" * 65)

    # Generowanie predykcji OOF
    oof = generate_oof_predictions(
        prepared,
        X_train,
        y_train,
        model_name=model_name
    )

    # Obliczanie miar strategii
    scores = calculate_strategy_scores(
        oof.probabilities,
        y_train
    )

    original_scores = scores.copy(deep=True)

    # Sprawdzanie wszystkich strategii i budżetów
    for strategy in STRATEGY_ASCENDING:

        print(f"\nSTRATEGIA: {strategy}")

        previous_indices = []

        for budget, expected in expected_budgets.items():

            result = select_records(
                scores,
                strategy=strategy,
                budget_percent=budget
            )

            selected_indices = result.selected.index

            # Sprawdzenie liczebności wyboru
            assert result.selected_count == expected

            # Sprawdzenie unikalności rekordów
            assert selected_indices.is_unique

            # Sprawdzenie przynależności do zbioru uczącego
            assert selected_indices.difference(
                train_indices
            ).empty

            # Ochrona zewnętrznego zbioru testowego
            assert selected_indices.intersection(
                test_indices
            ).empty

            # Sprawdzenie zagnieżdżenia budżetów
            assert selected_indices.tolist()[
                :len(previous_indices)
            ] == previous_indices

            previous_indices = selected_indices.tolist()

            # Ocena wyboru na podstawie maski referencyjnej
            detected = len(
                selected_indices.intersection(
                    flipped_indices
                )
            )

            print(
                f"Budżet: {budget:2}% | "
                f"Wybrane: {result.selected_count:2} | "
                f"Błędne etykiety: {detected:2}/14"
            )

        # Symulacja wyboru po zakończonej weryfikacji
        next_result = select_records(
            scores,
            strategy=strategy,
            budget_percent=10,
            excluded_indices=previous_indices
        )

        assert next_result.selected_count == 14

        assert next_result.selected.index.intersection(
            previous_indices
        ).empty

    # Sprawdzenie równoważności rankingów
    uncertainty_rankings = []

    for strategy in (
        "Least confidence",
        "Margin sampling",
        "Entropy sampling"
    ):

        ranking = rank_records(
            scores,
            strategy
        )

        uncertainty_rankings.append(
            ranking.index.tolist()
        )

    assert (
        uncertainty_rankings[0]
        == uncertainty_rankings[1]
        == uncertainty_rankings[2]
    )

    print("\nTEST RÓWNOWAŻNOŚCI RANKINGÓW: OK")

    # Pozostawienie tylko trzech dostępnych rekordów
    limited_result = select_records(
        scores,
        strategy="Self-confidence",
        budget_percent=10,
        excluded_indices=scores.index[:-3]
    )

    assert limited_result.requested_count == 14
    assert limited_result.eligible_records == 3
    assert limited_result.selected_count == 3

    print("TEST OGRANICZENIA BUDŻETU: OK")

    # Sprawdzenie zachowania macierzy miar
    pd.testing.assert_frame_equal(
        scores,
        original_scores
    )

    print("TEST WSZYSTKICH STRATEGII I BUDŻETÓW: OK")
    print("TEST KOLEJNEGO WYBORU: OK")


# Sprawdzenie zachowania oryginalnych danych
pd.testing.assert_frame_equal(
    frame,
    original_frame
)

print("\nTEST ZACHOWANIA DANYCH: OK")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
