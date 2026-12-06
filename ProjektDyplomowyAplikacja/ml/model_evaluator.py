from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)  # type: ignore


# Obliczanie metryk klasyfikacyjnych
def evaluate_predictions(y_true, y_pred):

    # Sprawdzenie dostępności danych
    if y_true.empty or y_pred.empty:

        raise ValueError(
            "Brak danych do oceny modelu."
        )

    # Sprawdzenie zgodności indeksów
    if (
        not y_true.index.equals(y_pred.index)
        or not y_true.index.is_unique
    ):

        raise ValueError(
            "Indeksy etykiet i predykcji muszą być "
            "zgodne i unikalne."
        )

    # Sprawdzenie brakujących wartości
    if y_true.isna().any() or y_pred.isna().any():

        raise ValueError(
            "Etykiety i predykcje nie mogą zawierać braków."
        )

    # Pobieranie dostępnych klas
    classes = sorted(
        y_true.unique().tolist()
    )

    # Sprawdzenie warunku klasyfikacji binarnej
    if len(classes) != 2:

        raise ValueError(
            "Ocena wymaga dwóch klas referencyjnych."
        )

    # Sprawdzenie poprawności przewidywanych klas
    if not y_pred.isin(classes).all():

        raise ValueError(
            "Predykcje zawierają nieznane klasy."
        )

    # Obliczanie dokładności
    accuracy = accuracy_score(
        y_true,
        y_pred
    )

    # Obliczanie precyzji macro
    precision = precision_score(
        y_true,
        y_pred,
        labels=classes,
        average="macro",
        zero_division=0
    )

    # Obliczanie czułości macro
    recall = recall_score(
        y_true,
        y_pred,
        labels=classes,
        average="macro",
        zero_division=0
    )

    # Obliczanie miary F1 macro
    f1 = f1_score(
        y_true,
        y_pred,
        labels=classes,
        average="macro",
        zero_division=0
    )

    # Tworzenie macierzy pomyłek
    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=classes
    )

    # Zwracanie wyników oceny modelu
    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "confusion_matrix": matrix.tolist(),
        "classes": classes
    }


# Ocena wytrenowanego modelu
def evaluate_model(manager, X_test, y_test):

    # Generowanie predykcji zbioru testowego
    predictions = manager.predict(X_test)

    # Obliczanie metryk klasyfikacyjnych
    return evaluate_predictions(
        y_true=y_test,
        y_pred=predictions
    )
