import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd  # type: ignore

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data
from ml.data_splitter import split_data
from experiments.prepare_reference import ADULT_RULES, BANK_RULES


# Parametry stałego podziału danych
TEST_SIZE = 0.30
RANDOM_STATE = 42


# Parametry zatwierdzonych zbiorów referencyjnych
DATASETS = {
    "adult": {
        "stem": "adult",
        "target": "income",
        "rules": ADULT_RULES,
        "train_rows": 31615,
        "test_rows": 13550,
        "reference_sha256": "b5e8f34ca5e74f9c5d8c3354159c28ef90f2e4fbcb6a4194d052582c8cc43b55",
        "audit_sha256": "a033a9ba50e48dc1f860df4eec3b3bfa0ae39980bd876bb149c4102023e5d844"
    },
    "bank": {
        "stem": "bank_marketing",
        "target": "y",
        "rules": BANK_RULES,
        "train_rows": 31647,
        "test_rows": 13564,
        "reference_sha256": "9040031e67cc90935698ba599dbd66542da63a0185525f4549c259af6ce236e3",
        "audit_sha256": "8463e8aaad659cf66d45198502e454e5a52250848cc057a8bec5e563b80fe6fe"
    }
}


# Obliczanie sumy kontrolnej pliku
def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Przygotowanie stałego podziału wybranego zbioru danych
def prepare_fixed_split(dataset, reference_dir, destination):

    config = DATASETS[dataset]
    stem = config["stem"]
    target = config["target"]

    reference_dir = Path(reference_dir)
    destination = Path(destination)

    # Ochrona istniejących wyników przed nadpisaniem
    if destination.exists():
        raise FileExistsError(f"Katalog już istnieje: {destination}")

    reference_path = reference_dir / f"{stem}_clean.csv"
    audit_path = reference_dir / f"{stem}_reference_audit.csv"

    # Kontrola integralności danych referencyjnych
    if sha256(reference_path) != config["reference_sha256"]:
        raise ValueError("Niezgodna suma kontrolna zbioru referencyjnego.")

    if sha256(audit_path) != config["audit_sha256"]:
        raise ValueError("Niezgodna suma kontrolna rejestru referencyjnego.")

    dataframe = load_csv(reference_path)

    reference_audit = pd.read_csv(
        audit_path,
        dtype={
            "source_row": "Int64",
            "reference_row": "Int64"
        }
    )

    retained = reference_audit.loc[
        reference_audit["status"] == "retained"
    ].sort_values("reference_row")

    # Odtwarzanie powiązań rekordów ze źródłem
    if (
        retained["reference_row"].isna().any()
        or retained["reference_row"].tolist()
        != list(range(1, len(dataframe) + 1))
        or retained["source_row"].isna().any()
        or not retained["source_row"].is_unique
    ):
        raise ValueError("Niepoprawne identyfikatory referencyjne.")

    source_rows = retained.set_index("reference_row")["source_row"]

    # Wykorzystanie istniejącego mechanizmu przygotowania danych
    prepared = prepare_data(
        dataframe,
        target,
        config["rules"]
    )

    if prepared.excluded_rows:
        raise ValueError("Przygotowanie danych wykluczyło rekordy.")

    # Wykonanie stratyfikowanego podziału danych
    split = split_data(
        prepared,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    train_indices = split.X_train.index
    test_indices = split.X_test.index

    # Kontrola liczebności i rozłączności podzbiorów
    if (
        len(train_indices) != config["train_rows"]
        or len(test_indices) != config["test_rows"]
        or not train_indices.is_unique
        or not test_indices.is_unique
        or len(train_indices.intersection(test_indices)) != 0
        or set(train_indices).union(test_indices) != set(dataframe.index)
        or not train_indices.equals(split.y_train.index)
        or not test_indices.equals(split.y_test.index)
        or split.overlapping_test_rows != 0
    ):
        raise ValueError("Niepoprawny podział zbioru danych.")

    # Zachowanie oryginalnych wartości i kolejności rekordów
    train = dataframe.loc[train_indices].reset_index(drop=True)
    test = dataframe.loc[test_indices].reset_index(drop=True)

    # Rejestrowanie identyfikatorów poza cechami modelu
    audit_parts = []

    for subset, indices in (
        ("train", train_indices),
        ("test", test_indices)
    ):

        reference_rows = indices.to_numpy() + 1

        audit_parts.append(pd.DataFrame({
            "subset": subset,
            "split_row": range(1, len(indices) + 1),
            "reference_row": reference_rows,
            "source_row": source_rows.loc[
                reference_rows
            ].to_numpy(dtype="int64")
        }))

    audit = pd.concat(audit_parts, ignore_index=True)

    # Zapisywanie podzbiorów i rejestru podziału
    destination.mkdir(parents=True, exist_ok=False)

    for frame, filename in (
        (train, "train.csv"),
        (test, "test.csv"),
        (audit, "split_audit.csv")
    ):

        frame.to_csv(
            destination / filename,
            index=False,
            mode="x",
            encoding="utf-8-sig",
            lineterminator="\n"
        )

    # Przygotowanie podsumowania i sum kontrolnych
    summary = {
        "dataset": stem,
        "target_column": target,
        "reference_file": reference_path.name,
        "reference_sha256": config["reference_sha256"],
        "reference_audit_sha256": config["audit_sha256"],
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "stratified": True,
        "reference_rows": len(dataframe),
        "train_rows": len(train),
        "test_rows": len(test),
        "columns": len(dataframe.columns),
        "excluded_rows": len(prepared.excluded_rows),
        "overlapping_test_rows": split.overlapping_test_rows,
        "train_class_counts": train[target].value_counts().to_dict(),
        "test_class_counts": test[target].value_counts().to_dict(),
        "train_sha256": sha256(destination / "train.csv"),
        "test_sha256": sha256(destination / "test.csv"),
        "audit_sha256": sha256(destination / "split_audit.csv")
    }

    # Zapisywanie podsumowania podziału
    with (destination / "split_summary.json").open(
        "x",
        encoding="utf-8",
        newline="\n"
    ) as file:

        json.dump(summary, file, ensure_ascii=False, indent=4)
        file.write("\n")

    print(json.dumps(summary, ensure_ascii=False, indent=4))
    print(f"Przygotowanie stałego podziału {stem}: OK")


# Uruchamianie przygotowania wybranego podziału
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "dataset",
        choices=["adult", "bank"]
    )

    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent

    prepare_fixed_split(
        args.dataset,
        root / "experiments" / "reference_data",
        root / "experiments" / "splits" / DATASETS[args.dataset]["stem"]
    )
