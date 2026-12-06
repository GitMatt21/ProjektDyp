from decimal import Decimal
from math import isclose

import pandas as pd  # type: ignore

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data
from ml.data_splitter import split_data
from ml.model_manager import ModelManager

from ml.model_evaluator import (
    evaluate_predictions,
    evaluate_model
)


# Wczytywanie danych
dataframe = load_csv("datasets/test.csv")

original_data = dataframe.copy(deep=True)

# Definiowanie reguł walidacji
rules = {
    "age": {
        "type": "integer",
        "min": Decimal("0"),
        "max": Decimal("120")
    },
    "hours-per-week": {
        "type": "integer",
        "min": Decimal("0"),
        "max": Decimal("168")
    }
}

# Przygotowanie cech i etykiet
prepared_data = prepare_data(
    dataframe=dataframe,
    target_column="income",
    rules=rules
)

# Podział danych
split = split_data(prepared_data)

# Modele przeznaczone do oceny
model_names = [
    "Random Forest",
    "Logistic Regression"
]

# Trenowanie i ocena modeli
for model_name in model_names:

    print("\n" + "=" * 50)
    print("MODEL:", model_name)
    print("=" * 50)

    # Inicjalizacja modelu
    manager = ModelManager(
        prepared_data=prepared_data,
        model_name=model_name,
        random_state=42
    )

    # Trenowanie modelu
    manager.train(
        split.X_train,
        split.y_train
    )

    # Ocena modelu
    results = evaluate_model(
        manager=manager,
        X_test=split.X_test,
        y_test=split.y_test
    )

    print("\nMETRYKI KLASYFIKACYJNE:")

    print(
        f"Accuracy: {results['accuracy']:.4f}"
    )

    print(
        f"Precision macro: {results['precision']:.4f}"
    )

    print(
        f"Recall macro: {results['recall']:.4f}"
    )

    print(
        f"F1 macro: {results['f1']:.4f}"
    )

    # Wyświetlanie macierzy pomyłek
    matrix = pd.DataFrame(
        results["confusion_matrix"],
        index=results["classes"],
        columns=results["classes"]
    )

    matrix.index.name = "Referencyjna"
    matrix.columns.name = "Przewidywana"

    print("\nMACIERZ POMYŁEK:")
    print(matrix)

    # Sprawdzenie oczekiwanych metryk
    assert isclose(
        results["accuracy"], 2 / 3
    )

    assert isclose(
        results["precision"], 1 / 3
    )

    assert isclose(
        results["recall"], 0.5
    )

    assert isclose(
        results["f1"], 0.4
    )

    # Sprawdzenie macierzy pomyłek
    assert results["confusion_matrix"] == [
        [2, 0],
        [1, 0]
    ]

    # Sprawdzenie liczby ocenionych rekordów
    assert sum(
        sum(row)
        for row in results["confusion_matrix"]
    ) == len(split.y_test)

    print("\nTEST METRYK ZAKOŃCZONY POPRAWNIE.")


# Test idealnej klasyfikacji
y_true = pd.Series(
    ["0", "0", "1", "1"]
)

perfect_predictions = pd.Series(
    ["0", "0", "1", "1"]
)

perfect_results = evaluate_predictions(
    y_true,
    perfect_predictions
)

for key in ("accuracy", "precision", "recall", "f1"):

    assert isclose(
        perfect_results[key],
        1.0
    )

print("\nTEST IDEALNEJ KLASYFIKACJI: OK")


# Test całkowicie błędnej klasyfikacji
wrong_predictions = pd.Series(
    ["1", "1", "0", "0"]
)

wrong_results = evaluate_predictions(
    y_true,
    wrong_predictions
)

for key in ("accuracy", "precision", "recall", "f1"):

    assert isclose(
        wrong_results[key],
        0.0
    )

print("\nTEST BŁĘDNEJ KLASYFIKACJI: OK")


# Test niezgodnych indeksów
try:

    evaluate_predictions(
        y_true,
        perfect_predictions.iloc[::-1]
    )

except ValueError:

    print("\nTEST NIEZGODNYCH INDEKSÓW: OK")

else:

    raise AssertionError(
        "Nie wykryto niezgodności indeksów."
    )


# Test zachowania oryginalnych danych
assert dataframe.equals(original_data)

print("\nTEST ZACHOWANIA DANYCH: OK")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
