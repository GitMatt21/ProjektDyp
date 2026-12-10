import argparse
import csv

from collections import Counter
from io import BytesIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile


# Nazwy kolumn zgodne ze strukturą Bank Marketing
COLUMNS = [
    "age",
    "job",
    "marital",
    "education",
    "default",
    "balance",
    "housing",
    "loan",
    "contact",
    "day",
    "month",
    "duration",
    "campaign",
    "pdays",
    "previous",
    "poutcome",
    "y"
]


# Oczekiwane parametry zbioru
EXPECTED_RECORDS = 45211

EXPECTED_LABELS = {
    "no": 39922,
    "yes": 5289
}


# Odczytywanie właściwego wariantu zbioru
# Źródło: Moro, Rita i Cortez (2014), Bank Marketing, UCI
# Licencja CC BY 4.0
# https://doi.org/10.24432/C5K306
def read_records(archive):

    members = [
        name for name in archive.namelist()
        if Path(name).name == "bank-full.csv"
    ]

    if len(members) != 1:

        raise ValueError(
            "Nie znaleziono jednoznacznego pliku bank-full.csv."
        )

    records = []

    with archive.open(members[0]) as raw:

        with TextIOWrapper(
            raw,
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.reader(
                file,
                delimiter=";",
                strict=True
            )

            # Sprawdzenie nagłówków
            header = next(reader, None)

            if header != COLUMNS:

                raise ValueError(
                    "Niepoprawne naglowki zbioru."
                )

            # Odczytywanie rekordów
            for number, row in enumerate(
                reader, start=2
            ):

                if not row:

                    continue

                row = [
                    value.strip()
                    for value in row
                ]

                if len(row) != len(COLUMNS):

                    raise ValueError(
                        f"Wiersz {number}: "
                        "niepoprawna liczba pol."
                    )

                if row[-1] not in EXPECTED_LABELS:

                    raise ValueError(
                        f"Wiersz {number}: "
                        "niepoprawna etykieta."
                    )

                records.append(row)

    return records


# Obsługa archiwum bezpośredniego i zagnieżdżonego
def read_archive(source):

    with ZipFile(source) as archive:

        nested = [
            name for name in archive.namelist()
            if Path(name).name == "bank.zip"
        ]

        if nested:

            if len(nested) != 1:

                raise ValueError(
                    "Znaleziono kilka archiwow bank.zip."
                )

            content = BytesIO(
                archive.read(nested[0])
            )

            with ZipFile(content) as inner:

                return read_records(inner)

        return read_records(archive)


# Przygotowanie zbioru Bank Marketing
def prepare_bank_marketing(source, destination):

    source = Path(source)
    destination = Path(destination)

    # Ochrona istniejącego zbioru przed nadpisaniem
    if destination.exists():

        raise FileExistsError(
            f"Plik juz istnieje: {destination}"
        )

    records = read_archive(source)

    # Kontrola liczby rekordów
    if len(records) != EXPECTED_RECORDS:

        raise ValueError(
            f"Niepoprawna liczba rekordow: {len(records)}."
        )

    # Kontrola rozkładu klas
    labels = Counter(
        row[-1] for row in records
    )

    if labels != EXPECTED_LABELS:

        raise ValueError(
            f"Niepoprawny rozklad klas: {labels}"
        )

    # Zliczanie nieznanych wartości
    unknown = Counter(
        column
        for row in records
        for column, value in zip(COLUMNS, row)
        if value == "unknown"
    )

    # Zliczanie pozostałych oznaczeń braków
    missing = Counter(
        column
        for row in records
        for column, value in zip(COLUMNS, row)
        if value in ("", "?")
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Zapis ze standardowym separatorem przecinkowym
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
    print("Unknown:", dict(unknown))
    print("Lacznie unknown:", sum(unknown.values()))
    print("Pozostale braki:", dict(missing))
    print("Lacznie pozostalych brakow:", sum(missing.values()))


# Uruchamianie skryptu z poziomu terminala
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "source",
        type=Path
    )

    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    prepare_bank_marketing(
        args.source,
        root / "datasets" / "bank_marketing.csv"
    )
