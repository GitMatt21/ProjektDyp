from pathlib import Path

import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data
from ml.model_manager import ModelManager
from ml.active_learning import generate_oof_predictions


root = Path(__file__).resolve().parent.parent

# Wczytywanie danych i informacji referencyjnych
frame = load_csv(
    root / "datasets" / "test_active_learning.csv"
)

original = frame.copy(deep=True)

reference = pd.read_csv(
    root / "test_fixtures" / "active_learning_reference.csv",
    dtype={
        "original_label": str,
        "stored_label": str
    }
).set_index("record")

reference.index = reference.index - 1

# Sprawdzenie zgodności danych referencyjnych
assert reference.index.equals(frame.index)

assert (
    reference["stored_label"].tolist()
    == frame["income"].tolist()
)

assert reference["flipped"].sum() == 14

assert (
    reference["original_label"]
    != reference["stored_label"]
).astype(int).equals(reference["flipped"])

# Odtworzenie zapisanego podziału bez ponownego losowania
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

assert reference.loc[
    test_indices,
    "flipped"
].sum() == 0

# Przygotowanie danych z istniejącymi regułami walidacji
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

prepared = prepare_data(
    frame,
    "income",
    rules
)

X_train = prepared.X.loc[train_indices]
y_train = prepared.y.loc[train_indices]

assert not prepared.X.duplicated().any()

assert y_train.value_counts().to_dict() == {
    "0": 70,
    "1": 70
}

# Sprawdzanie obu klasyfikatorów
for model_name in (
    "Random Forest",
    "Logistic Regression"
):

    result = generate_oof_predictions(
        prepared,
        X_train,
        y_train,
        model_name=model_name
    )

    probabilities = result.probabilities

    assert result.n_splits == 5

    assert result.fold_ids.value_counts().to_dict() == {
        i: 28
        for i in range(1, 6)
    }

    assert probabilities.shape == (140, 2)

    assert probabilities.index.equals(
        y_train.index
    )

    assert probabilities.index.intersection(
        test_indices
    ).empty

    assert probabilities.columns.tolist() == [
        "0",
        "1"
    ]

    assert np.allclose(
        probabilities.sum(axis=1),
        1.0
    )

    # Niezależne odtworzenie predykcji każdego podzbioru
    for fold in range(1, result.n_splits + 1):

        validation = result.fold_ids == fold

        manager = ModelManager(
            prepared,
            model_name=model_name
        )

        manager.train(
            X_train.loc[~validation],
            y_train.loc[~validation]
        )

        expected = manager.predict_proba(
            X_train.loc[validation]
        )

        np.testing.assert_allclose(
            probabilities.loc[validation].to_numpy(),
            expected.to_numpy()
        )

    # Sprawdzenie powtarzalności
    repeated = generate_oof_predictions(
        prepared,
        X_train,
        y_train,
        model_name=model_name
    )

    pd.testing.assert_frame_equal(
        probabilities,
        repeated.probabilities
    )

    pd.testing.assert_series_equal(
        result.fold_ids,
        repeated.fold_ids
    )

    print("\nMODEL:", model_name)

    print(
        "Podzbiory OOF:",
        result.n_splits
    )

    print(
        "Wymiary prawdopodobieństw:",
        probabilities.shape
    )

    print(
        probabilities.head().round(4)
    )

    print("TEST OOF: OK")


# Sprawdzenie automatycznego zmniejszenia liczby podzbiorów
small_indices = y_train[
    y_train == "0"
].index[:3].append(
    y_train[y_train == "1"].index[:2]
)

small = generate_oof_predictions(
    prepared,
    X_train.loc[small_indices],
    y_train.loc[small_indices],
    model_name="Logistic Regression"
)

assert small.n_splits == 2

print(
    "\nTEST ZMNIEJSZENIA LICZBY PODZBIORÓW: OK"
)


# Sprawdzenie odrzucenia zbyt małej klasy
invalid_indices = small_indices[:-1]

try:

    generate_oof_predictions(
        prepared,
        X_train.loc[invalid_indices],
        y_train.loc[invalid_indices]
    )

except ValueError:

    print("TEST ZBYT MAŁEJ KLASY: OK")

else:

    raise AssertionError(
        "Nie odrzucono zbyt małej klasy."
    )


# Sprawdzenie zachowania oryginalnego zbioru
pd.testing.assert_frame_equal(
    frame,
    original
)

print("TEST ZACHOWANIA DANYCH: OK")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
