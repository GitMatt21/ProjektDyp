from decimal import Decimal

import numpy as np  # type: ignore

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data
from ml.data_splitter import split_data
from ml.model_manager import ModelManager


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

# Modele przeznaczone do testowania
model_names = [
    "Random Forest",
    "Logistic Regression"
]

# Trenowanie i testowanie modeli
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

    # Trenowanie wyłącznie na zbiorze uczącym
    manager.train(
        split.X_train,
        split.y_train
    )

    print("\nMODEL WYTRENOWANY:")
    print(manager.is_trained)

    # Przewidywanie klas
    predictions = manager.predict(
        split.X_test
    )

    print("\nETYKIETY TESTOWE:")
    print(split.y_test)

    print("\nPRZEWIDYWANE KLASY:")
    print(predictions)

    # Wyznaczanie prawdopodobieństw
    probabilities = manager.predict_proba(
        split.X_test
    )

    print("\nPRAWDOPODOBIEŃSTWA KLAS:")
    print(probabilities.round(6))

    # Sprawdzenie wymiarów predykcji
    assert len(predictions) == len(split.y_test)

    assert probabilities.shape == (
        len(split.y_test),
        2
    )

    # Sprawdzenie zgodności indeksów
    assert predictions.index.equals(
        split.y_test.index
    )

    assert probabilities.index.equals(
        split.y_test.index
    )

    # Sprawdzenie nazw klas
    assert set(probabilities.columns) == set(
        split.y_train.unique()
    )

    # Sprawdzenie zakresu prawdopodobieństw
    assert (
        (probabilities >= 0)
        & (probabilities <= 1)
    ).all().all()

    # Sprawdzenie sum prawdopodobieństw
    assert np.allclose(
        probabilities.sum(axis=1),
        1.0
    )

    # Sprawdzenie zgodności predykcji
    assert (
        predictions == probabilities.idxmax(axis=1)
    ).all()

    # Sprawdzenie zachowania oryginalnych danych
    assert dataframe.equals(original_data)

    print("\nTEST MODELU ZAKOŃCZONY POPRAWNIE.")

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
