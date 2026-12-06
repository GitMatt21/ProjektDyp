from dataclasses import dataclass
import math
import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from data.data_validator import is_missing, parse_number


@dataclass
class PreparedData:

    X: pd.DataFrame
    y: pd.Series

    numeric_columns: list[str]
    categorical_columns: list[str]

    excluded_rows: list[int]
    invalid_numeric_counts: dict[str, int]


# Przygotowanie pojedynczej wartości liczbowej
def prepare_number(value, expected_type):

    if is_missing(value):

        return np.nan, False

    try:

        number = parse_number(value)

        # Sprawdzenie typu całkowitego
        if (
            expected_type == "integer"
            and number != number.to_integral_value()
        ):

            raise ValueError(
                "Oczekiwano liczby całkowitej."
            )

        result = float(number)

        # Sprawdzenie zakresu obsługiwanego przez modele
        if (
            not math.isfinite(result)
            or abs(result) > np.finfo(np.float32).max
        ):

            raise ValueError(
                "Liczba poza zakresem modelu."
            )

    except (ValueError, OverflowError):

        return np.nan, True

    return result, False


# Przygotowanie wartości tekstowej
def prepare_category(value):

    if is_missing(value):

        return np.nan

    return str(value).strip()


# Przygotowanie cech wejściowych i etykiet
def prepare_data(
    dataframe,
    target_column,
    rules=None
):

    rules = rules or {}

    # Sprawdzenie dostępności danych
    if dataframe is None or dataframe.empty:

        raise ValueError(
            "Brak danych do przygotowania."
        )

    # Sprawdzenie kolumny docelowej
    if target_column not in dataframe.columns:

        raise ValueError(
            "Wybierz kolumnę docelową."
        )

    # Sprawdzenie liczby dostępnych cech
    if len(dataframe.columns) < 2:

        raise ValueError(
            "Wymagana jest co najmniej jedna cecha."
        )

    # Sprawdzenie unikalności kolumn i indeksów
    if (
        not dataframe.columns.is_unique
        or not dataframe.index.is_unique
    ):

        raise ValueError(
            "Nazwy kolumn i indeksy muszą być unikalne."
        )

    # Sprawdzenie reguł walidacji
    if any(
        column not in dataframe.columns
        for column in rules
    ):

        raise ValueError(
            "Reguły dotyczą nieistniejących kolumn."
        )

    # Przygotowanie etykiet bez ich imputacji
    labels = dataframe[target_column].map(
        prepare_category
    )

    valid_labels = labels.notna()

    # Zapamiętywanie rekordów bez etykiet
    excluded_rows = [
        int(index) + 1
        for index in dataframe.index[~valid_labels]
    ]

    # Przygotowanie zmiennej docelowej
    y = labels.loc[valid_labels].astype(str).copy()

    # Sprawdzenie warunku klasyfikacji binarnej
    if y.nunique() != 2:

        raise ValueError(
            "Wymagane są dokładnie dwie klasy docelowe."
        )

    # Przygotowanie tabeli cech
    X = pd.DataFrame(index=y.index)

    numeric_columns = []
    categorical_columns = []

    invalid_numeric_counts = {}

    # Przetwarzanie poszczególnych kolumn
    for column in dataframe.columns:

        # Pomijanie zmiennej docelowej
        if column == target_column:

            continue

        values = dataframe.loc[y.index, column]

        expected_type = rules.get(
            column, {}
        ).get("type", "none")

        # Przetwarzanie cech liczbowych
        if expected_type in ("integer", "number"):

            numeric_columns.append(column)

            converted = [
                prepare_number(value, expected_type)
                for value in values
            ]

            X[column] = pd.Series(
                [
                    value
                    for value, invalid in converted
                ],
                index=y.index,
                dtype="float64"
            )

            # Zliczanie niepoprawnych wartości liczbowych
            invalid_numeric_counts[column] = sum(
                invalid
                for value, invalid in converted
            )

        # Przetwarzanie cech kategorycznych
        elif expected_type == "none":

            categorical_columns.append(column)

            X[column] = values.map(
                prepare_category
            ).astype(object)

        else:

            raise ValueError(
                f"Nieobsługiwany typ cechy: {column}."
            )

    # Zwracanie przygotowanych danych
    return PreparedData(
        X=X,
        y=y,
        numeric_columns=numeric_columns,
        categorical_columns=categorical_columns,
        excluded_rows=excluded_rows,
        invalid_numeric_counts=invalid_numeric_counts
    )
