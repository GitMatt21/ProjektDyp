from pathlib import Path

import pandas as pd  # type: ignore

from data.data_loader import load_csv

from ml.active_learning_session import (
    ActiveLearningSession,
    build_candidates
)

from ml.label_review import LabelReviewHistory


root = Path(__file__).resolve().parent.parent

# Wczytywanie danych testowych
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

# Rozpoczęcie sesji aktywnego uczenia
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

# Generowanie pierwszej grupy kandydatów
batch = build_candidates(
    prepared,
    split,
    "Random Forest",
    "income",
    "Self-confidence",
    10
)

history = LabelReviewHistory()

snapshot = frame.copy(deep=True)

# Pobieranie dwóch pierwszych kandydatów
a, b = batch.table.index[:2]

# Sprawdzenie akceptacji istniejącej etykiety
entry = history.review(
    frame,
    session,
    batch,
    a,
    None,
    rules,
    snapshot
)

assert entry.decision == "Zaakceptowano"

pd.testing.assert_frame_equal(
    frame,
    original
)

# Sprawdzenie korekty etykiety
new_label = next(
    label
    for label in session.classes
    if label != frame.at[b, "income"]
)

entry = history.review(
    frame,
    session,
    batch,
    b,
    new_label,
    rules,
    snapshot
)

assert entry.decision == "Zmodyfikowano"

assert frame.at[b, "income"] == new_label

assert history.reviewed_indices(
    frame,
    "income"
) == {a, b}

assert len(history.entries) == 2

print("TEST AKCEPTACJI I KOREKTY: OK")


# Sprawdzenie zabezpieczeń mechanizmu weryfikacji
snapshot = frame.copy(deep=True)

invalid_cases = [
    (a, None),
    (session.test_indices[0], None),
    (b, "unknown"),
    (batch.table.index[2], "unknown")
]

for index, label in invalid_cases:

    try:

        history.review(
            frame,
            session,
            batch,
            index,
            label,
            rules,
            snapshot
        )

    except ValueError:

        pass

    else:

        raise AssertionError(
            "Nie odrzucono niepoprawnej decyzji."
        )

assert len(history.entries) == 2

pd.testing.assert_frame_equal(
    frame,
    snapshot
)

print("TEST OCHRONY WERYFIKACJI: OK")


# Przygotowanie danych po ręcznej weryfikacji
prepared2, split2 = session.prepare_split(
    frame,
    "income",
    rules
)

# Sprawdzenie niezmienności zbioru testowego
pd.testing.assert_frame_equal(
    split.X_test,
    split2.X_test
)

pd.testing.assert_series_equal(
    split.y_test,
    split2.y_test
)

# Wybieranie kolejnej grupy innym modelem i strategią
next_batch = build_candidates(
    prepared2,
    split2,
    "Logistic Regression",
    "income",
    "Random sampling",
    10,
    excluded_indices=history.reviewed_indices(
        frame,
        "income"
    )
)

# Sprawdzenie wykluczania zweryfikowanych rekordów
assert next_batch.selection.eligible_records == 138

assert next_batch.selection.selected_count == 14

assert not set(next_batch.table.index) & {a, b}

print("TEST WYKLUCZANIA I STAŁEGO TESTU: OK")


# Symulacja późniejszej zmiany cechy rekordu
frame.at[a, "age"] = "99"

assert history.reviewed_indices(
    frame,
    "income"
) == {b}

assert not history.is_current(
    history.entries[0],
    frame,
    "income"
)

assert len(history.entries) == 2

# Sprawdzenie odrzucania nieaktualnych wyników
try:

    history.review(
        frame,
        session,
        batch,
        batch.table.index[2],
        None,
        rules,
        snapshot
    )

except ValueError:

    pass

else:

    raise AssertionError(
        "Nie odrzucono nieaktualnych danych."
    )

# Sprawdzenie usunięcia zweryfikowanego rekordu
assert history.reviewed_indices(
    frame.drop(b),
    "income"
) == set()

# Sprawdzenie innej kolumny docelowej
assert history.reviewed_indices(
    frame,
    "education"
) == set()

print("TEST AKTUALNOŚCI HISTORII: OK")


# Przygotowanie kolejnej analizy po zmianie cech
prepared3, split3 = session.prepare_split(
    frame,
    "income",
    rules
)

# Pozostawienie zmienionego rekordu jako jedynego kandydata
forced_batch = build_candidates(
    prepared3,
    split3,
    "Random Forest",
    "income",
    "Self-confidence",
    10,
    excluded_indices=(
        split3.X_train.index.difference([a])
    )
)

assert forced_batch.table.index.tolist() == [a]

# Ponowna weryfikacja rekordu, którego cechy uległy zmianie
entry = history.review(
    frame,
    session,
    forced_batch,
    a,
    None,
    rules,
    frame.copy(deep=True)
)

assert entry.review_id == 3

assert history.reviewed_indices(
    frame,
    "income"
) == {a, b}

# Starsza decyzja powinna pozostać w historii
assert not history.is_current(
    history.entries[0],
    frame,
    "income"
)

assert history.is_current(
    entry,
    frame,
    "income"
)

print("TEST PONOWNEJ WERYFIKACJI: OK")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
