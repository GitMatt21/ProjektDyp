import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd  # type: ignore

from data.data_loader import load_csv
from data.data_validator import is_missing, validate_data
from prepare_adult import COLUMNS, EXPECTED_LABELS
from prepare_bank_marketing import (
    COLUMNS as BANK_COLUMNS,
    EXPECTED_RECORDS as BANK_EXPECTED_RECORDS,
    EXPECTED_LABELS as BANK_EXPECTED_LABELS,
)


# Reguły walidacji zbioru Adult
ADULT_RULES = {
    column: {"type": "integer", "min": minimum, "max": maximum}
    for column, minimum, maximum in (
        ("age", 17, 120),
        ("fnlwgt", 1, None),
        ("education-num", 1, 16),
        ("capital-gain", 0, None),
        ("capital-loss", 0, None),
        ("hours-per-week", 1, 168),
    )
}


# Reguły walidacji zbioru Bank Marketing
BANK_RULES = {
    column: {"type": "integer", "min": minimum, "max": maximum}
    for column, minimum, maximum in (
        ("age", 18, 120),
        ("balance", None, None),
        ("day", 1, 31),
        ("duration", 0, None),
        ("campaign", 1, None),
        ("pdays", -1, None),
        ("previous", 0, None),
    )
}


# Oczekiwane liczebności kategorii unknown
BANK_UNKNOWN_COUNTS = {
    "job": 288,
    "education": 1857,
    "contact": 13020,
    "poutcome": 36959
}


# Oczyszczanie danych Adult i rejestrowanie przyczyn usunięcia rekordów
def clean_adult(dataframe):

    if list(dataframe.columns) != COLUMNS:
        raise ValueError("Niepoprawna struktura zbioru Adult.")

    clean = dataframe.reset_index(drop=True).copy()

    audit = pd.DataFrame({
        "source_row": range(1, len(clean) + 1),
        "reference_row": pd.Series(pd.NA, index=clean.index, dtype="Int64"),
        "status": "retained"
    })

    # Usuwanie rekordów zawierających braki
    missing = clean.apply(
        lambda column: column.map(is_missing)
    ).any(axis=1)

    audit.loc[missing, "status"] = "missing"
    clean = clean.loc[~missing].copy()

    # Usuwanie kolejnych wystąpień identycznych rekordów
    duplicates = clean.index[clean.duplicated(keep="first")]
    audit.loc[duplicates, "status"] = "duplicate"
    clean = clean.drop(index=duplicates)

    # Usuwanie grup identycznych cech o sprzecznych etykietach
    features = [column for column in COLUMNS if column != "income"]

    conflicts = clean.index[
        clean.duplicated(subset=features, keep=False)
    ]

    audit.loc[conflicts, "status"] = "conflicting_label"
    clean = clean.drop(index=conflicts)

    # Sprawdzanie poprawności klas i danych referencyjnych
    if set(clean["income"]) != set(EXPECTED_LABELS):
        raise ValueError("Niepoprawne klasy docelowe.")

    errors = validate_data(clean, ADULT_RULES)

    if errors:
        raise ValueError(f"Wykryto błędy regułowe: {len(errors)}.")

    # Powiązanie rekordów referencyjnych ze źródłem
    audit.loc[clean.index, "reference_row"] = range(1, len(clean) + 1)

    return clean.reset_index(drop=True), audit


# Przygotowanie i zapisywanie zbioru referencyjnego Adult
def prepare_adult_reference(source, destination):

    source = Path(source)
    destination = Path(destination)

    clean_path = destination / "adult_clean.csv"
    audit_path = destination / "adult_reference_audit.csv"
    summary_path = destination / "adult_reference_summary.json"

    # Ochrona istniejących wyników przed nadpisaniem
    for path in (clean_path, audit_path, summary_path):
        if path.exists():
            raise FileExistsError(f"Plik już istnieje: {path}")

    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    dataframe = load_csv(source)

    # Sprawdzanie struktury i rozkładu klas
    if list(dataframe.columns) != COLUMNS:
        raise ValueError("Niepoprawna struktura zbioru Adult.")

    if dataframe["income"].value_counts().to_dict() != EXPECTED_LABELS:
        raise ValueError("Niepoprawny rozkład klas zbioru źródłowego.")

    clean, audit = clean_adult(dataframe)

    # Przygotowanie podsumowania oczyszczania
    summary = {
        "dataset": "Adult",
        "source_file": source.name,
        "source_sha256": source_hash,
        "source_rows": len(dataframe),
        "reference_rows": len(clean),
        "columns": len(clean.columns),
        "status_counts": audit["status"].value_counts().to_dict(),
        "source_class_counts": dataframe["income"].value_counts().to_dict(),
        "reference_class_counts": clean["income"].value_counts().to_dict(),
        "validation_errors": 0
    }

    destination.mkdir(parents=True, exist_ok=True)

    # Zapisywanie danych i rejestru w osobnych plikach
    for frame, path in ((clean, clean_path), (audit, audit_path)):
        frame.to_csv(
            path,
            index=False,
            mode="x",
            encoding="utf-8-sig",
            lineterminator="\n"
        )

    # Obliczanie sum kontrolnych wygenerowanych plików
    summary["reference_sha256"] = hashlib.sha256(
        clean_path.read_bytes()
    ).hexdigest()

    summary["audit_sha256"] = hashlib.sha256(
        audit_path.read_bytes()
    ).hexdigest()

    # Zapisywanie podsumowania
    with summary_path.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(summary, file, ensure_ascii=False, indent=4)
        file.write("\n")

    print(json.dumps(summary, ensure_ascii=False, indent=4))
    print("Przygotowanie zbioru Adult: OK")


# Przygotowanie i zapisywanie zbioru referencyjnego Bank Marketing
def prepare_bank_reference(source, destination):

    source = Path(source)
    destination = Path(destination)

    clean_path = destination / "bank_marketing_clean.csv"
    audit_path = destination / "bank_marketing_reference_audit.csv"
    summary_path = destination / "bank_marketing_reference_summary.json"

    # Ochrona istniejących wyników przed nadpisaniem
    for path in (clean_path, audit_path, summary_path):
        if path.exists():
            raise FileExistsError(f"Plik już istnieje: {path}")

    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    dataframe = load_csv(source)

    # Sprawdzanie struktury i liczby rekordów
    if (
        list(dataframe.columns) != BANK_COLUMNS
        or len(dataframe) != BANK_EXPECTED_RECORDS
    ):
        raise ValueError("Niepoprawna struktura zbioru Bank Marketing.")

    # Sprawdzanie rozkładu klas
    if dataframe["y"].value_counts().to_dict() != BANK_EXPECTED_LABELS:
        raise ValueError("Niepoprawny rozkład klas zbioru Bank Marketing.")

    # Sprawdzanie i zachowanie kategorii unknown
    unknown = dataframe.eq("unknown").sum()
    unknown_counts = unknown[unknown > 0].to_dict()

    if unknown_counts != BANK_UNKNOWN_COUNTS:
        raise ValueError("Niepoprawne liczebności kategorii unknown.")

    # Sprawdzanie poprawności danych referencyjnych
    errors = validate_data(dataframe, BANK_RULES)

    if errors:
        raise ValueError(f"Wykryto błędy regułowe: {len(errors)}.")

    # Sprawdzanie unikalności wektorów cech
    if dataframe.drop(columns="y").duplicated().any():
        raise ValueError("Wykryto powtarzające się wektory cech.")

    clean = dataframe.reset_index(drop=True).copy()

    # Wszystkie rekordy źródłowe zostają zachowane
    audit = pd.DataFrame({
        "source_row": range(1, len(clean) + 1),
        "reference_row": pd.Series(
            range(1, len(clean) + 1),
            dtype="Int64"
        ),
        "status": "retained"
    })

    # Przygotowanie podsumowania danych
    summary = {
        "dataset": "Bank Marketing",
        "source_file": source.name,
        "source_sha256": source_hash,
        "source_rows": len(dataframe),
        "reference_rows": len(clean),
        "columns": len(clean.columns),
        "status_counts": audit["status"].value_counts().to_dict(),
        "source_class_counts": dataframe["y"].value_counts().to_dict(),
        "reference_class_counts": clean["y"].value_counts().to_dict(),
        "unknown_counts": unknown_counts,
        "validation_errors": 0
    }

    destination.mkdir(parents=True, exist_ok=True)

    # Zapisywanie danych i rejestru w osobnych plikach
    for frame, path in ((clean, clean_path), (audit, audit_path)):
        frame.to_csv(
            path,
            index=False,
            mode="x",
            encoding="utf-8-sig",
            lineterminator="\n"
        )

    # Obliczanie sum kontrolnych wygenerowanych plików
    summary["reference_sha256"] = hashlib.sha256(
        clean_path.read_bytes()
    ).hexdigest()

    summary["audit_sha256"] = hashlib.sha256(
        audit_path.read_bytes()
    ).hexdigest()

    # Zapisywanie podsumowania
    with summary_path.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(summary, file, ensure_ascii=False, indent=4)
        file.write("\n")

    print(json.dumps(summary, ensure_ascii=False, indent=4))
    print("Przygotowanie zbioru Bank Marketing: OK")


# Uruchamianie przygotowania wybranego zbioru referencyjnego
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "dataset",
        choices=["adult", "bank"],
        nargs="?",
        default="adult"
    )

    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    destination = root / "experiments" / "reference_data"

    # Przygotowanie zbioru Adult
    if args.dataset == "adult":

        prepare_adult_reference(
            root / "datasets" / "adult.csv",
            destination
        )

    # Przygotowanie zbioru Bank Marketing
    elif args.dataset == "bank":

        prepare_bank_reference(
            root / "datasets" / "bank_marketing.csv",
            destination
        )
