from pathlib import Path
from unittest.mock import patch

import pandas as pd  # type: ignore

from data.data_loader import load_csv
from ml.active_learning_session import ActiveLearningSession

from ml.active_learning_cycle import (
    run_training_cycle,
    pending_count
)

from ml.label_review import LabelReviewHistory


root = Path(__file__).resolve().parent.parent

# Wczytywanie oryginalnego zbioru
original = load_csv(
    root / "datasets" / "test_active_learning.csv"
)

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


# Symulacja pełnego cyklu dla każdego klasyfikatora
for model_name in (
    "Random Forest",
    "Logistic Regression"
):

    frame = original.copy(deep=True)

    session = ActiveLearningSession(
        frame,
        "income",
        rules
    )

    history = LabelReviewHistory()

    prepared, initial = session.prepare_split(
        frame,
        "income",
        rules
    )

    seen = set()
    corrections = 0

    print("\nMODEL:", model_name)

    # Przeprowadzenie dziesięciu iteracji wyboru
    for number in range(1, 11):

        prepared, split = session.prepare_split(
            frame,
            "income",
            rules
        )

        # Sprawdzenie niezmienności podziału
        pd.testing.assert_frame_equal(
            split.X_test,
            initial.X_test
        )

        pd.testing.assert_series_equal(
            split.y_test,
            initial.y_test
        )

        assert split.X_train.index.equals(
            initial.X_train.index
        )

        # Wykonanie cyklu treningowego
        cycle = run_training_cycle(
            prepared,
            split,
            model_name,
            "income",
            "Self-confidence",
            10,
            history.reviewed_indices(
                frame,
                "income"
            )
        )

        assert cycle.selection_error is None

        assert cycle.eligible_records == (
            140 - len(seen)
        )

        batch = cycle.batch

        assert batch is not None

        assert batch.selection.selected_count == 14

        # Ochrona przed ponownym wyborem rekordów
        assert set(batch.table.index).isdisjoint(
            seen
        )

        # Ochrona zbioru testowego
        assert set(batch.table.index).isdisjoint(
            session.test_indices
        )

        assert pending_count(
            batch,
            history,
            frame
        ) == 14

        snapshot = frame.copy(deep=True)

        # Symulowanie decyzji użytkownika
        for index in batch.table.index:

            # Wyrocznia korzysta z reguły generatora
            correct = (
                "1"
                if int(
                    frame.at[index, "hours-per-week"]
                ) >= 35
                else "0"
            )

            # Akceptowanie poprawnej etykiety lub jej korekta
            new_label = (
                None
                if frame.at[index, "income"] == correct
                else correct
            )

            entry = history.review(
                frame,
                session,
                batch,
                index,
                new_label,
                rules,
                snapshot
            )

            # Aktualizacja kopii danych bieżącej iteracji
            if entry.decision == "Zmodyfikowano":

                corrections += 1

                snapshot.at[index, "income"] = (
                    frame.at[index, "income"]
                )

            seen.add(index)

        # Sprawdzenie zakończenia weryfikacji grupy
        assert pending_count(
            batch,
            history,
            frame
        ) == 0

        assert history.reviewed_indices(
            frame,
            "income"
        ) == seen

        print(
            f"Iteracja {number:2} | "
            f"Zweryfikowane: {len(seen):3}/140 | "
            f"Korekty: {corrections:2} | "
            f"F1 przed weryfikacją: "
            f"{cycle.metrics['f1']:.4f}"
        )

    # Przygotowanie końcowego treningu
    prepared, final_split = session.prepare_split(
        frame,
        "income",
        rules
    )

    # Sprawdzenie pominięcia OOF po wyczerpaniu puli
    with patch(
        "ml.active_learning_cycle.build_candidates",
        side_effect=AssertionError(
            "Niepotrzebny OOF"
        )
    ):

        final = run_training_cycle(
            prepared,
            final_split,
            model_name,
            "income",
            "Self-confidence",
            10,
            seen
        )

    assert final.selection_error is None

    assert final.batch is None

    assert final.eligible_records == 0

    # Sprawdzenie kompletności historii
    assert len(history.entries) == 140

    assert seen == set(initial.X_train.index)

    assert corrections == sum(
        entry.decision == "Zmodyfikowano"
        for entry in history.entries
    )

    # Sprawdzenie poprawności wszystkich etykiet uczących
    assert all(
        frame.at[index, "income"] == (
            "1"
            if int(
                frame.at[index, "hours-per-week"]
            ) >= 35
            else "0"
        )
        for index in seen
    )

    # Sprawdzenie niezmienności surowych danych testowych
    pd.testing.assert_frame_equal(
        frame.loc[session.test_indices],
        original.loc[session.test_indices]
    )

    # Sprawdzenie niezmienności przygotowanego testu
    pd.testing.assert_frame_equal(
        final_split.X_test,
        initial.X_test
    )

    pd.testing.assert_series_equal(
        final_split.y_test,
        initial.y_test
    )

    print(
        f"Końcowe Accuracy: "
        f"{final.metrics['accuracy']:.4f}"
    )

    print(
        f"Końcowe F1 macro: "
        f"{final.metrics['f1']:.4f}"
    )

    print("TEST PEŁNEGO CYKLU: OK")


# Sprawdzenie błędu OOF przy poprawnym treningu
small = load_csv(
    root / "datasets" / "test.csv"
)

small_session = ActiveLearningSession(
    small,
    "income",
    rules
)

prepared, split = small_session.prepare_split(
    small,
    "income",
    rules
)

result = run_training_cycle(
    prepared,
    split,
    "Random Forest",
    "income",
    "Self-confidence",
    10
)

assert result.batch is None

assert result.selection_error is not None

assert "accuracy" in result.metrics

print("\nTEST NIEUDANEGO OOF: OK")


# Sprawdzenie klasyfikacji z wyłączonym Active Learning
with patch(
    "ml.active_learning_cycle.build_candidates",
    side_effect=AssertionError(
        "Niepotrzebny OOF"
    )
):

    standard = run_training_cycle(
        prepared,
        split,
        "Random Forest",
        "income"
    )

assert standard.batch is None

assert standard.selection_error is None

assert standard.metrics == result.metrics

print("TEST STANDARDOWEJ KLASYFIKACJI: OK")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
