import csv
from pathlib import Path
import pandas as pd  # type: ignore


# Wczytywanie zbioru danych
def load_csv(path, separator=",", has_header=True):

    path = Path(path)

    if path.suffix.lower() not in (".csv", ".data", ".txt"):
        raise ValueError("Nieobsługiwany format pliku.")

    with path.open("r", encoding="utf-8-sig", newline="") as file:

        reader = csv.reader(file, delimiter=separator, strict=True)
        rows = (row for row in reader if row)

        first_row = next(rows, None)

        if first_row is None:
            raise ValueError("Plik jest pusty.")

        width = len(first_row)

        if width < 2:
            raise ValueError(
                "Wykryto tylko jedną kolumnę. Sprawdź separator."
            )

        # Odczytywanie nagłówków
        if has_header:

            columns = [name.strip() for name in first_row]
            records = []

            if not all(columns) or len(set(columns)) != width:
                raise ValueError(
                    "Nagłówki muszą być niepuste i unikalne."
                )

        else:

            columns = [
                f"Kolumna {i + 1}"
                for i in range(width)
            ]

            records = [first_row]

        # Odczytywanie rekordów
        for row in rows:

            if len(row) != width:
                raise ValueError(
                    f"Niepoprawna liczba pól przy linii "
                    f"{reader.line_num}."
                )

            records.append(row)

    if not records:
        raise ValueError("Plik nie zawiera rekordów danych.")

    # Utworzenie DataFrame
    return pd.DataFrame(
        records,
        columns=columns,
        dtype="string"
    )
