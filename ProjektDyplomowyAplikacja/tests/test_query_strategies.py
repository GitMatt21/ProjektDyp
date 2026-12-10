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

# Przygotowanie zapisanych etykiet
y = pd.Series(
    ["0", "1", "1", "0", "0"],
    index=probabilities.index
)

original_probabilities = probabilities.copy(deep=True)
original_y = y.copy(deep=True)

# Obliczanie wartości wszystkich strategii
scores = calculate_strategy_scores(
    probabilities,
    y
)

print("\nTESTOWE WARTOŚCI MIAR:")
print(scores.round(4).to_string())

# Sprawdzenie Least confidence
np.testing.assert_allclose(
    scores["Least confidence"],
    [0.50, 0.05, 0.05, 0.00, 0.00]
)

print("\nTEST LEAST CONFIDENCE: OK")

# Sprawdzenie Margin sampling
np.testing.assert_allclose(
    scores["Margin sampling"],
    [0.00, 0.90, 0.90, 1.00, 1.00]
)

print("TEST MARGIN SAMPLING: OK")

# Sprawdzenie Entropy sampling
np.testing.assert_allclose(
    scores["Entropy sampling"],
    [1.0, 0.2863969571, 0.2863969571, 0.0, 0.0]
)

print("TEST ENTROPY SAMPLING: OK")

# Sprawdzenie Self-confidence
np.testing.assert_allclose(
    scores["Self-confidence"],
    [0.50, 0.05, 0.95, 1.00, 0.00]
)

print("TEST SELF-CONFIDENCE: OK")

# Sprawdzenie zakresu wartości losowych
assert (
    (scores["Random sampling"] >= 0)
    & (scores["Random sampling"] < 1)
).all()

# Sprawdzenie powtarzalności losowania
repeated = calculate_strategy_scores(
    probabilities,
    y,
    random_state=42
)

pd.testing.assert_frame_equal(
    scores,
    repeated
)

# Sprawdzenie zmiany ziarna losowości
different_seed = calculate_strategy_scores(
    probabilities,
    y,
    random_state=43
)

assert not scores["Random sampling"].equals(
    different_seed["Random sampling"]
)

print("TEST RANDOM SAMPLING: OK")

# Sprawdzenie zachowania indeksów
assert scores.index.equals(y.index)

# Sprawdzenie niezależności od kolejności kolumn klas
reversed_scores = calculate_strategy_scores(
    probabilities[["1", "0"]],
    y
)

pd.testing.assert_frame_equal(
    scores,
    reversed_scores
)

print("TEST KOLEJNOŚCI KLAS: OK")

# Sprawdzenie obsługi tekstowych etykiet
text_probabilities = probabilities.rename(
    columns={
        "0": "no",
        "1": "yes"
    }
)

text_y = y.map({
    "0": "no",
    "1": "yes"
})

text_scores = calculate_strategy_scores(
    text_probabilities,
    text_y
)

pd.testing.assert_frame_equal(
    scores,
    text_scores
)

print("TEST ETYKIET TEKSTOWYCH: OK")


# Sprawdzenie odrzucania niepoprawnych danych
invalid_cases = [
    (
        probabilities.iloc[::-1],
        y
    ),
    (
        probabilities,
        y.replace("0", "unknown")
    ),
    (
        probabilities.assign(**{"0": np.nan}),
        y
    ),
    (
        probabilities.assign(**{"0": 0.3}),
        y
    ),
    (
        probabilities.assign(**{"0": -1}),
        y
    ),
    (
        probabilities.rename(columns={"1": "0"}),
        y
    ),
    (
        probabilities,
        y.mask(y == "0")
    )
]

for invalid_probabilities, invalid_y in invalid_cases:

    try:

        calculate_strategy_scores(
            invalid_probabilities,
            invalid_y
        )

    except ValueError:

        pass

    else:

        raise AssertionError(
            "Nie odrzucono niepoprawnych danych."
        )

print("TEST NIEPOPRAWNYCH DANYCH: OK")

# Sprawdzenie zachowania oryginalnych danych
pd.testing.assert_frame_equal(
    probabilities,
    original_probabilities
)

pd.testing.assert_series_equal(
    y,
    original_y
)

print("TEST ZACHOWANIA DANYCH: OK")


# Wczytywanie zbioru aktywnego uczenia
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

# Odtworzenie zapisanego podziału danych
train_indices = reference.index[
    reference["subset"] == "train"
]

test_indices = reference.index[
    reference["subset"] == "test"
]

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

# Przygotowanie danych
prepared = prepare_data(
    frame,
    "income",
    rules
)

X_train = prepared.X.loc[train_indices]
y_train = prepared.y.loc[train_indices]


# Testowanie strategii dla obu klasyfikatorów
for model_name in (
    "Random Forest",
    "Logistic Regression"
):

    print("\n" + "=" * 50)
    print("MODEL:", model_name)
    print("=" * 50)

    # Generowanie prawdopodobieństw OOF
    result = generate_oof_predictions(
        prepared,
        X_train,
        y_train,
        model_name=model_name
    )

    # Obliczanie miar wszystkich strategii
    scores = calculate_strategy_scores(
        result.probabilities,
        y_train
    )

    print("\nWYMIARY MACIERZY MIAR:")
    print(scores.shape)

    print("\nPIERWSZE WYNIKI:")
    print(scores.head().round(4).to_string())

    # Sprawdzenie wymiarów i indeksów
    assert scores.shape == (140, 5)

    assert scores.index.equals(y_train.index)

    assert scores.index.intersection(
        test_indices
    ).empty

    assert np.isfinite(scores.to_numpy()).all()

    # Sprawdzenie zależności między miarami niepewności
    np.testing.assert_allclose(
        scores["Margin sampling"],
        1 - 2 * scores["Least confidence"],
        atol=1e-12
    )

    # Porównanie rankingów strategii niepewności
    rankings = []

    for strategy in (
        "Least confidence",
        "Margin sampling",
        "Entropy sampling"
    ):

        ranking = scores[strategy].round(12).sort_values(
            ascending=STRATEGY_ASCENDING[strategy],
            kind="stable"
        ).index.tolist()

        rankings.append(ranking)

    assert rankings[0] == rankings[1] == rankings[2]

    print("\nTEST RÓWNOWAŻNOŚCI RANKINGÓW: OK")
    print("TEST STRATEGII NA DANYCH OOF: OK")


# Sprawdzenie zachowania oryginalnego zbioru
pd.testing.assert_frame_equal(
    frame,
    original_frame
)

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
