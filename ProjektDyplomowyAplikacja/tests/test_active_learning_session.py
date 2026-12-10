from pathlib import Path

import pandas as pd  # type: ignore

from data.data_loader import load_csv

from ml.active_learning_session import (
    ActiveLearningSession,
    build_candidates
)

from ml.model_manager import ModelManager
from ml.model_evaluator import evaluate_model


root = Path(__file__).resolve().parent.parent

# Wczytywanie danych
frame = load_csv(
    root / "datasets" / "test_active_learning.csv"
)

original = frame.copy(deep=True)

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

# Rozpoczęcie sesji z podziałem stosowanym przez GUI
session = ActiveLearningSession(
    frame,
    "income",
    rules
)

prepared, split = session.prepare_split(
    frame,
    "income",
    rules
)

assert len(split.X_train) == 140
assert len(split.X_test) == 60

assert split.X_train.index.intersection(
    split.X_test.index
).empty

print("TEST STAŁEGO PODZIAŁU: OK")


# Testowanie obu klasyfikatorów
for model_name in (
    "Random Forest",
    "Logistic Regression"
):

    manager = ModelManager(
        prepared,
        model_name=model_name
    )

    manager.train(
        split.X_train,
        split.y_train
    )

    results = evaluate_model(
        manager,
        split.X_test,
        split.y_test
    )

    batch = build_candidates(
        prepared,
        split,
        model_name,
        "income",
        "Self-confidence",
        10
    )

    # Sprawdzenie wyników aktywnego uczenia
    assert batch.n_splits == 5

    assert batch.selection.selected_count == 14

    assert batch.table.shape == (14, 8)

    assert batch.table.index.equals(
        batch.selection.selected.index
    )

    assert batch.table.index.intersection(
        split.X_test.index
    ).empty

    # Sprawdzenie numeracji rekordów
    assert batch.table["Rekord"].tolist() == [
        int(i) + 1
        for i in batch.table.index
    ]

    print(f"\nMODEL: {model_name}")

    print(
        f"Accuracy: {results['accuracy']:.4f}"
    )

    print(
        batch.table.head().round(4).to_string()
    )

    print("TEST KANDYDATÓW: OK")


# Symulacja korekty etykiety rekordu uczącego
modified = frame.copy(deep=True)

index = split.X_train.index[0]

modified.loc[index, "income"] = (
    "1"
    if split.y_train.loc[index] == "0"
    else "0"
)

_, changed = session.prepare_split(
    modified,
    "income",
    rules
)

assert (
    changed.y_train.loc[index]
    != split.y_train.loc[index]
)

assert changed.X_train.index.equals(
    split.X_train.index
)

# Sprawdzenie niezmienności testu
pd.testing.assert_frame_equal(
    changed.X_test,
    split.X_test
)

pd.testing.assert_series_equal(
    changed.y_test,
    split.y_test
)

# Symulacja usunięcia rekordu uczącego
_, reduced = session.prepare_split(
    modified.drop(index),
    "income",
    rules
)

assert len(reduced.X_train) == 139

pd.testing.assert_frame_equal(
    reduced.X_test,
    split.X_test
)

pd.testing.assert_series_equal(
    reduced.y_test,
    split.y_test
)

print(
    "\nTEST ZACHOWANIA TESTU "
    "PO KOREKCIE I USUNIĘCIU: OK"
)


# Sprawdzenie zabezpieczeń stałego testu
bad_test = frame.copy(deep=True)

bad_test.loc[
    split.X_test.index[0],
    "age"
] = "99"

for bad_frame, target in (
    (bad_test, "income"),
    (frame.drop(split.X_test.index[0]), "income"),
    (frame, "education")
):

    try:

        session.prepare_split(
            bad_frame,
            target,
            rules
        )

    except ValueError:

        pass

    else:

        raise AssertionError(
            "Nie wykryto zmiany sesji."
        )

# Sprawdzenie zachowania oryginalnych danych
pd.testing.assert_frame_equal(
    frame,
    original
)

print("TEST OCHRONY SESJI: OK")

print("TEST ZACHOWANIA DANYCH: OK")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
