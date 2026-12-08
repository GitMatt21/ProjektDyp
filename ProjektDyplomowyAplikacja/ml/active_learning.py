from dataclasses import dataclass

import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict
)  # type: ignore

from ml.data_preprocessor import PreparedData
from ml.model_manager import ModelManager


@dataclass
class OOFResult:

    probabilities: pd.DataFrame
    fold_ids: pd.Series
    n_splits: int


# Generowanie predykcji poza podzbiorem treningowym
def generate_oof_predictions(
    prepared_data: PreparedData,
    X_train,
    y_train,
    model_name="Random Forest",
    n_splits=5,
    random_state=42
):

    # Sprawdzenie dostępności danych
    if X_train.empty or y_train.empty:

        raise ValueError(
            "Brak danych uczących do analizy OOF."
        )

    # Sprawdzenie zgodności indeksów
    if (
        not X_train.index.equals(y_train.index)
        or not X_train.index.is_unique
    ):

        raise ValueError(
            "Indeksy cech i etykiet muszą być zgodne i unikalne."
        )

    # Sprawdzenie zgodności cech
    if list(X_train.columns) != list(prepared_data.X.columns):

        raise ValueError(
            "Niepoprawny zestaw cech wejściowych."
        )

    # Sprawdzenie liczebności klas
    counts = y_train.value_counts()

    if y_train.isna().any() or len(counts) != 2:

        raise ValueError(
            "Analiza OOF wymaga dwóch klas "
            "bez brakujących etykiet."
        )

    if counts.min() < 2:

        raise ValueError(
            "Każda klasa musi zawierać "
            "co najmniej dwa rekordy uczące."
        )

    # Sprawdzenie i dostosowanie liczby podzbiorów
    if type(n_splits) is not int or n_splits < 2:

        raise ValueError(
            "Liczba podzbiorów musi być liczbą "
            "całkowitą nie mniejszą niż 2."
        )

    actual_splits = min(
        n_splits,
        int(counts.min())
    )

    # Inicjalizacja kompletnego Pipeline
    manager = ModelManager(
        prepared_data=prepared_data,
        model_name=model_name,
        random_state=random_state
    )

    # Przygotowanie stratyfikowanych podziałów
    cv = StratifiedKFold(
        n_splits=actual_splits,
        shuffle=True,
        random_state=random_state
    )

    folds = list(
        cv.split(X_train, y_train)
    )

    # Zapamiętywanie podzbioru walidacyjnego każdego rekordu
    fold_ids = np.zeros(
        len(X_train),
        dtype=int
    )

    for number, (_, validation_positions) in enumerate(
        folds,
        start=1
    ):

        fold_ids[validation_positions] = number

    # Trenowanie niezależnych kopii Pipeline i generowanie predykcji
    probabilities = cross_val_predict(
        manager.model,
        X_train,
        y_train,
        cv=folds,
        method="predict_proba",
        n_jobs=1
    )

    # Zachowanie kolejności klas stosowanej przez scikit-learn
    classes = np.unique(
        y_train.to_numpy()
    )

    # Sprawdzenie prawidłowości prawdopodobieństw
    if (
        probabilities.shape != (len(X_train), len(classes))
        or not np.isfinite(probabilities).all()
        or (probabilities < 0).any()
        or (probabilities > 1).any()
        or not np.allclose(
            probabilities.sum(axis=1),
            1.0
        )
    ):

        raise ValueError(
            "Model zwrócił niepoprawne prawdopodobieństwa OOF."
        )

    # Zwracanie wyników z zachowaniem indeksów rekordów
    return OOFResult(
        probabilities=pd.DataFrame(
            probabilities,
            index=X_train.index,
            columns=classes
        ),
        fold_ids=pd.Series(
            fold_ids,
            index=X_train.index,
            name="fold"
        ),
        n_splits=actual_splits
    )
