from pathlib import Path

import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from sklearn.model_selection import train_test_split  # type: ignore


# Generowanie powtarzalnego zbioru testowego
def generate_test_data():

    root = Path(__file__).resolve().parent

    dataset_path = (
        root / "datasets" / "test_active_learning.csv"
    )

    reference_path = (
        root / "test_fixtures" / "active_learning_reference.csv"
    )

    # Ochrona wcześniej zapisanych plików
    if dataset_path.exists() or reference_path.exists():

        raise FileExistsError(
            "Pliki testowe już istnieją. "
            "Nie zostaną nadpisane."
        )

    # Tworzenie unikalnych kombinacji cech
    records = []

    education = [
        "HS-grad",
        "Bachelors",
        "Masters"
    ]

    for i in range(200):

        age = 20 + i // 10
        hours = 30 + i % 10

        records.append({
            "age": age,
            "education": education[i % 3],
            "hours-per-week": hours,
            "income": "1" if hours >= 35 else "0"
        })

    clean = pd.DataFrame(records)

    noisy = clean.copy(deep=True)

    # Podział danych przed wprowadzeniem błędów
    train_indices, test_indices = train_test_split(
        clean.index.to_numpy(),
        test_size=0.30,
        random_state=42,
        stratify=clean["income"]
    )

    # Losowanie siedmiu etykiet każdej klasy ze zbioru uczącego
    rng = np.random.default_rng(42)

    flipped_indices = []

    for label in ("0", "1"):

        candidates = train_indices[
            clean.loc[
                train_indices,
                "income"
            ].to_numpy() == label
        ]

        selected = rng.choice(
            candidates,
            size=7,
            replace=False
        )

        flipped_indices.extend(
            selected.tolist()
        )

    # Zamiana wybranych etykiet na klasę przeciwną
    noisy.loc[flipped_indices, "income"] = (
        clean.loc[flipped_indices, "income"].map({
            "0": "1",
            "1": "0"
        })
    )

    # Przygotowanie informacji referencyjnych poza danymi modelu
    reference = pd.DataFrame({
        "record": clean.index + 1,
        "subset": "train",
        "original_label": clean["income"],
        "stored_label": noisy["income"],
        "flipped": (
            clean["income"] != noisy["income"]
        ).astype(int)
    })

    reference.loc[
        test_indices,
        "subset"
    ] = "test"

    # Zapis plików bez nadpisywania
    dataset_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    reference_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    noisy.to_csv(
        dataset_path,
        index=False,
        mode="x",
        encoding="utf-8-sig"
    )

    reference.to_csv(
        reference_path,
        index=False,
        mode="x",
        encoding="utf-8-sig"
    )

    print("Zbiór:", dataset_path)
    print("Dane referencyjne:", reference_path)
    print("Rekordy:", len(noisy))
    print("Trening:", len(train_indices))
    print("Test:", len(test_indices))
    print("Zmienione etykiety:", len(flipped_indices))


if __name__ == "__main__":

    generate_test_data()
