from dataclasses import dataclass

import pandas as pd  # type: ignore

from sklearn.model_selection import train_test_split  # type: ignore

from ml.data_preprocessor import PreparedData


@dataclass
class DataSplit:

    X_train: pd.DataFrame
    X_test: pd.DataFrame

    y_train: pd.Series
    y_test: pd.Series

    overlapping_test_rows: int


# Stratyfikowany podział zbioru danych
def split_data(
    prepared_data: PreparedData,
    test_size=0.30,
    random_state=42
):

    X = prepared_data.X
    y = prepared_data.y

    # Sprawdzenie zgodności indeksów
    if (
        not X.index.equals(y.index)
        or not X.index.is_unique
    ):

        raise ValueError(
            "Indeksy cech i etykiet muszą być zgodne i unikalne."
        )

    # Sprawdzenie liczebności klas
    counts = y.value_counts()

    if (
        y.isna().any()
        or len(counts) != 2
        or counts.min() < 2
    ):

        raise ValueError(
            "Wymagane są dwie klasy, "
            "każda z co najmniej dwoma rekordami."
        )

    # Podział danych na zbiór uczący i testowy
    try:

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=test_size,
            random_state=random_state,
            stratify=y
        )

    except ValueError as error:

        raise ValueError(
            f"Nie można wykonać podziału stratyfikowanego: {error}"
        ) from error

    # Sprawdzenie obecności obu klas
    if (
        y_train.nunique() != 2
        or y_test.nunique() != 2
    ):

        raise ValueError(
            "Obie klasy muszą występować "
            "w zbiorze uczącym i testowym."
        )

    # Wykrywanie identycznych wektorów cech w obu zbiorach
    overlap = X_test.merge(
        X_train.drop_duplicates(),
        on=list(X.columns),
        how="inner"
    )

    # Zwracanie podzielonych danych
    return DataSplit(
        X_train=X_train,
        X_test=X_test,
        y_train=y_train,
        y_test=y_test,
        overlapping_test_rows=len(overlap)
    )
