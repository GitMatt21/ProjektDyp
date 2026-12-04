import math
from sklearn.ensemble import IsolationForest  # type: ignore
from data.data_validator import parse_number, create_error


# Wykrywanie anomalii za pomocą Isolation Forest
def detect_anomalies(
    dataframe,
    rules,
    target_column,
    validation_errors
):

    if target_column not in dataframe.columns:
        raise ValueError("Wybierz kolumnę docelową.")

    # Wybór liczbowych cech wejściowych
    columns = [
        column
        for column, rule in rules.items()
        if column != target_column
        and rule["type"] in ("integer", "number")
    ]

    if not columns:
        raise ValueError(
            "Ustaw przynajmniej jedną regułę liczbową "
            "dla cechy wejściowej."
        )

    # Pomijanie rekordów z wykrytymi błędami
    excluded_rows = {
        error["row"]
        for error in validation_errors
    }

    records = []
    row_numbers = []

    # Przygotowanie danych liczbowych
    for row_number, values in enumerate(
        dataframe[columns].itertuples(
            index=False, name=None
        ),
        start=1
    ):

        if row_number in excluded_rows:
            continue

        numbers = [
            float(parse_number(value))
            for value in values
        ]

        if any(
            not math.isfinite(number)
            or abs(number) > 3.4e38
            for number in numbers
        ):
            raise ValueError(
                "Wartość liczbowa przekracza zakres "
                "obsługiwany przez model."
            )

        records.append(numbers)
        row_numbers.append(row_number)

    # Sprawdzenie liczby dostępnych rekordów
    if len(records) < 20:
        raise ValueError(
            "Potrzeba co najmniej 20 rekordów "
            "bez wykrytych błędów regułowych."
        )

    # Sprawdzenie zmienności cech
    if all(
        all(value == records[0][i] for value in column)
        for i, column in enumerate(zip(*records))
    ):
        raise ValueError(
            "Wybrane cechy nie wykazują zmienności."
        )

    # Inicjalizacja modelu
    model = IsolationForest(
        n_estimators=100,
        contamination="auto",
        random_state=42
    )

    # Trenowanie i wykrywanie anomalii
    predictions = model.fit_predict(records)
    scores = model.decision_function(records)

    errors = []

    # Przygotowanie wyników analizy
    for row_number, prediction, score in zip(
        row_numbers, predictions, scores
    ):

        if prediction == -1:

            errors.append(
                create_error(
                    f"Podejrzenie anomalii "
                    f"(Isolation Forest, wynik: {score:.4f})",
                    row_number
                )
            )

    return errors, len(records)
