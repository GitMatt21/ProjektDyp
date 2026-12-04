import re
from decimal import Decimal, InvalidOperation
import pandas as pd  # type: ignore


# Rozpoznawanie brakujących wartości
def is_missing(value):
    return pd.isna(value) or str(value).strip() in ("", "?")


# Odczytywanie liczby bez zmiany danych źródłowych
def parse_number(value):
    text = str(value).strip()

    if not re.fullmatch(
        r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)(?:[eE][+-]?[0-9]+)?",
        text
    ):
        raise ValueError("Niepoprawna liczba.")

    try:
        number = Decimal(text.replace(",", "."))

    except InvalidOperation as error:
        raise ValueError("Niepoprawna liczba.") from error

    if not number.is_finite():
        raise ValueError("Liczba musi być skończona.")

    return number


# Tworzenie informacji o błędzie
def create_error(description, row, column=None, value=None):
    return {
        "error_text": description,
        "row": row,
        "column": column,
        "current_value": None if pd.isna(value) else str(value)
    }


# Wykrywanie brakujących wartości
def detect_missing_values(dataframe):

    errors = []

    for column in dataframe.columns:

        for row, value in enumerate(
            dataframe[column], start=1
        ):

            if is_missing(value):
                errors.append(
                    create_error(
                        "Brak wartości",
                        row,
                        column,
                        value
                    )
                )

    return errors


# Wykrywanie zduplikowanych rekordów
def detect_duplicates(dataframe):

    errors = []

    duplicate_mask = dataframe.duplicated(keep="first")

    for row, duplicate in enumerate(
        duplicate_mask, start=1
    ):

        if duplicate:
            errors.append(
                create_error(
                    "Zduplikowany rekord",
                    row
                )
            )

    return errors


# Wykrywanie niepoprawnych typów i zakresów
def detect_invalid_values(dataframe, rules):

    errors = []

    for column, rule in rules.items():

        expected_type = rule["type"]
        minimum = rule["min"]
        maximum = rule["max"]

        for row, value in enumerate(
            dataframe[column], start=1
        ):

            if is_missing(value):
                continue

            # Sprawdzanie typu danych
            try:
                number = parse_number(value)

                if (
                    expected_type == "integer"
                    and number != number.to_integral_value()
                ):
                    raise ValueError(
                        "Oczekiwano liczby całkowitej."
                    )

            except (ValueError, InvalidOperation):

                description = (
                    "Niepoprawny typ danych (liczba całkowita)"
                    if expected_type == "integer"
                    else "Niepoprawny typ danych (liczba rzeczywista)"
                )

                errors.append(
                    create_error(
                        description,
                        row,
                        column,
                        value
                    )
                )

                continue

            # Sprawdzanie dolnej granicy
            if minimum is not None and number < minimum:

                errors.append(
                    create_error(
                        f"Wartość spoza zakresu (minimum: {minimum})",
                        row,
                        column,
                        value
                    )
                )

            # Sprawdzanie górnej granicy
            elif maximum is not None and number > maximum:

                errors.append(
                    create_error(
                        f"Wartość spoza zakresu (maksimum: {maximum})",
                        row,
                        column,
                        value
                    )
                )

    return errors


# Przeprowadzanie walidacji danych
def validate_data(dataframe, rules=None):

    errors = detect_missing_values(dataframe)

    errors.extend(detect_duplicates(dataframe))

    errors.extend(
        detect_invalid_values(dataframe, rules or {})
    )

    return sorted(
        errors,
        key=lambda error: error["row"]
    )
