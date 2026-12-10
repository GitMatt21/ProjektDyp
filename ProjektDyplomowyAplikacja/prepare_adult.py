import argparse
import csv

from collections import Counter
from pathlib import Path
from zipfile import ZipFile


# Nazwy kolumn zgodne ze strukturą zbioru Adult
COLUMNS = [
    "age",
    "workclass",
    "fnlwgt",
    "education",
    "education-num",
    "marital-status",
    "occupation",
    "relationship",
    "race",
    "sex",
    "capital-gain",
    "capital-loss",
    "hours-per-week",
    "native-country",
    "income"
]


# Oczekiwane liczebności plików źródłowych
SOURCE_COUNTS = {
    "adult.data": 32561,
    "adult.test": 16281
}


# Oczekiwany rozkład klas docelowych
EXPECTED_LABELS = {
    "<=50K": 37155,
    ">50K": 11687
}


# Odczytywanie i normalizacja rekordów z pliku źródłowego
# Źródło: Becker i Kohavi (1996), Adult, UCI, CC BY 4.0
# https://doi.org/10.24432/C5XW20
def read_records(archive, name):

    records = []

    with archive.open(name) as file:

        for number, raw in enumerate(file, start=1):

            line = raw.decode(
                "utf-8-sig"
            ).strip()

            # Pomijanie pustych linii i komentarzy
            if not line or line.startswith("|"):

                continue

            # Rozdzielanie wartości i usuwanie zbędnych spacji
            row = next(
                csv.reader([line], strict=True)
            )

            row = [
                value.strip()
                for value in row
            ]

            # Sprawdzenie liczby kolumn
            if len(row) != len(COLUMNS):

                raise ValueError(
                    f"{name}:{number}: "
                    "niepoprawna liczba pol."
                )

            # Ujednolicenie etykiet obu plików
            row[-1] = row[-1].removesuffix(".")

            if row[-1] not in EXPECTED_LABELS:

                raise ValueError(
                    f"{name}:{number}: "
                    "niepoprawna etykieta."
                )

            records.append(row)

    # Sprawdzenie kompletności pliku źródłowego
    if len(records) != SOURCE_COUNTS[name]:

        raise ValueError(
            f"{name}: niepoprawna liczba rekordow: "
            f"{len(records)}."
        )

    return records


# Przygotowanie kompletnego zbioru Adult
def prepare_adult(source, destination):

    source = Path(source)
    destination = Path(destination)

    # Ochrona istniejącego zbioru przed nadpisaniem
    if destination.exists():

        raise FileExistsError(
            f"Plik juz istnieje: {destination}"
        )

    # Odczytywanie obu części bez rozpakowywania archiwum
    with ZipFile(source) as archive:

        records = read_records(
            archive,
            "adult.data"
        )

        records.extend(
            read_records(
                archive,
                "adult.test"
            )
        )

    # Kontrola rozkładu klas
    labels = Counter(
        row[-1] for row in records
    )

    if labels != EXPECTED_LABELS:

        raise ValueError(
            f"Niepoprawny rozklad klas: {labels}"
        )

    # Zliczanie brakujących wartości bez ich modyfikowania
    missing = Counter(
        column
        for row in records
        for column, value in zip(COLUMNS, row)
        if value in ("", "?")
    )

    # Przygotowanie katalogu docelowego
    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Zapisywanie zbioru z nagłówkami
    with destination.open(
        "x",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow(COLUMNS)
        writer.writerows(records)

    # Wyświetlanie podsumowania przygotowania danych
    print("Plik:", destination)
    print("Rekordy:", len(records))
    print("Kolumny:", len(COLUMNS))
    print("Klasy:", dict(labels))
    print("Braki:", dict(missing))
    print("Lacznie brakow:", sum(missing.values()))


# Uruchamianie skryptu z poziomu terminala
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "source",
        type=Path
    )

    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    prepare_adult(
        args.source,
        root / "datasets" / "adult.csv"
    )
