from dataclasses import dataclass
from decimal import Decimal

import numpy as np  # type: ignore
import pandas as pd  # type: ignore

from data.data_loader import load_csv
from experiments.prepare_splits import sha256
from experiments.config import (
    DATASETS,
    SPLITS_DIR,
    SPLIT_HASHES,
    P1_SCENARIOS,
    P1_ERROR_RATES,
    MISSING_VALUE,
    INVALID_TYPE_VALUE,
    SYNTHETIC_ANOMALIES,
    LABEL_NOISE_RATES,
    LABEL_NOISE_TYPES,
    MINORITY_NOISE_WEIGHT,
    GROUND_TRUTH_COLUMNS,
    calculate_error_count
)


# Wynik generowania błędów
@dataclass
class GeneratedData:

    dataframe: pd.DataFrame
    ground_truth: pd.DataFrame


# Wczytywanie zatwierdzonego zbioru uczącego
def load_training_data(dataset):

    if dataset not in DATASETS:
        raise ValueError(f"Nieznany zbiór danych: {dataset}")

    config = DATASETS[dataset]
    directory = SPLITS_DIR / config["stem"]

    # Kontrola integralności danych uczących
    for filename in ("train.csv", "split_audit.csv"):

        if sha256(directory / filename) != SPLIT_HASHES[dataset][filename]:
            raise ValueError(
                f"Niezgodna suma kontrolna pliku: {filename}"
            )

    dataframe = load_csv(directory / "train.csv")

    audit = pd.read_csv(directory / "split_audit.csv")

    audit = audit.loc[
        audit["subset"] == "train"
    ].reset_index(drop=True)

    # Sprawdzenie zgodności danych i identyfikatorów
    if (
        len(dataframe) != config["train_rows"]
        or len(audit) != len(dataframe)
        or audit["split_row"].tolist()
        != list(range(1, len(dataframe) + 1))
        or audit["reference_row"].isna().any()
        or audit["source_row"].isna().any()
        or not audit["reference_row"].is_unique
        or not audit["source_row"].is_unique
    ):
        raise ValueError("Niepoprawny rejestr zbioru uczącego.")

    return dataframe, audit


# Tworzenie wpisu w rejestrze wprowadzonych błędów
def register_error(
    errors,
    error_type,
    row,
    identity,
    column=None,
    old_value=None,
    new_value=None
):

    errors.append({
        "error_id": len(errors) + 1,
        "error_type": error_type,
        "row": int(row),
        "reference_row": int(identity["reference_row"]),
        "source_row": int(identity["source_row"]),
        "column": column,
        "old_value": old_value,
        "new_value": new_value
    })


# Modyfikowanie wartości bez tworzenia duplikatów cech
def replace_unique_value(
    dataframe,
    row,
    column,
    new_value,
    feature_positions,
    feature_vectors,
    occupied_vectors
):

    column_position = dataframe.columns.get_loc(column)
    feature_position = feature_positions[column]

    old_value = dataframe.iat[row, column_position]

    if old_value == new_value:
        return False

    original_vector = feature_vectors[row]

    modified_vector = list(original_vector)
    modified_vector[feature_position] = new_value
    modified_vector = tuple(modified_vector)

    # Odrzucanie zmian tworzących identyczne wektory cech
    if modified_vector in occupied_vectors:
        return False

    dataframe.iat[row, column_position] = new_value

    occupied_vectors.remove(original_vector)
    occupied_vectors.add(modified_vector)

    feature_vectors[row] = modified_vector

    return True


# Generowanie brakujących wartości
def inject_missing_values(
    dataframe,
    audit,
    features,
    count,
    rng,
    feature_positions,
    feature_vectors,
    occupied_vectors
):

    errors = []

    # Losowanie komórek bez zwracania
    positions = rng.permutation(
        len(dataframe) * len(features)
    )

    for position in positions:

        if len(errors) == count:
            break

        row, feature_index = divmod(
            int(position),
            len(features)
        )

        column = features[feature_index]
        old_value = dataframe.at[row, column]

        if not replace_unique_value(
            dataframe,
            row,
            column,
            MISSING_VALUE,
            feature_positions,
            feature_vectors,
            occupied_vectors
        ):
            continue

        register_error(
            errors,
            "missing_values",
            row + 1,
            audit.iloc[row],
            column,
            old_value,
            MISSING_VALUE
        )

    return dataframe, errors


# Generowanie dodatkowych duplikatów
def inject_duplicates(dataframe, audit, count, rng):

    errors = []

    selected = rng.choice(
        len(dataframe),
        size=count,
        replace=False
    )

    duplicates = dataframe.iloc[selected].copy()

    original_rows = len(dataframe)

    # Dopisywanie kopii rekordów na końcu zbioru
    dataframe = pd.concat(
        [dataframe, duplicates],
        ignore_index=True
    )

    for offset, row in enumerate(selected, start=1):

        register_error(
            errors,
            "duplicates",
            original_rows + offset,
            audit.iloc[int(row)]
        )

    return dataframe, errors


# Przygotowanie wartości błędnych i anomalnych
def get_replacement_values(dataset, scenario):

    config = DATASETS[dataset]
    replacements = {}

    if scenario == "synthetic_anomalies":

        anomaly = SYNTHETIC_ANOMALIES[dataset]

        return {
            anomaly["column"]: anomaly["value"]
        }

    for column, rule in config["rules"].items():

        if column == config["target"]:
            continue

        if rule["type"] not in ("integer", "number"):
            continue

        if scenario == "invalid_type":

            replacements[column] = INVALID_TYPE_VALUE

        elif scenario == "out_of_range":

            # Przekraczanie zdefiniowanej granicy walidacji
            if rule["max"] is not None:

                replacements[column] = str(rule["max"] + 1)

            elif rule["min"] is not None:

                replacements[column] = str(rule["min"] - 1)

    if not replacements:
        raise ValueError("Brak dostępnych wartości zastępczych.")

    return replacements


# Generowanie błędów w pojedynczych cechach liczbowych
def inject_numeric_errors(
    dataframe,
    audit,
    dataset,
    scenario,
    count,
    rng,
    feature_positions,
    feature_vectors,
    occupied_vectors
):

    errors = []

    replacements = get_replacement_values(
        dataset,
        scenario
    )

    columns = list(replacements)

    # Losowanie rekordów bez zwracania
    selected_rows = rng.permutation(len(dataframe))

    for row in selected_rows:

        if len(errors) == count:
            break

        row = int(row)

        # Losowanie kolejności dostępnych cech liczbowych
        for column_index in rng.permutation(len(columns)):

            column = columns[int(column_index)]

            old_value = dataframe.at[row, column]
            new_value = replacements[column]

            if not replace_unique_value(
                dataframe,
                row,
                column,
                new_value,
                feature_positions,
                feature_vectors,
                occupied_vectors
            ):
                continue

            register_error(
                errors,
                scenario,
                row + 1,
                audit.iloc[row],
                column,
                old_value,
                new_value
            )

            # Maksymalnie jeden błąd w wybranym rekordzie
            break

    return dataframe, errors


# Generowanie wybranego scenariusza eksperymentu P1
def generate_p1(dataset, scenario, seed=42):

    if scenario not in P1_SCENARIOS:
        raise ValueError(f"Nieznany scenariusz P1: {scenario}")

    original, audit = load_training_data(dataset)

    dataframe = original.copy(deep=True)

    config = DATASETS[dataset]
    target = config["target"]

    rng = np.random.default_rng(seed)

    features = [
        column
        for column in dataframe.columns
        if column != target
    ]

    # Przygotowanie kontroli unikalności wektorów cech
    feature_positions = {
        column: index
        for index, column in enumerate(features)
    }

    feature_vectors = list(
        dataframe[features].itertuples(
            index=False,
            name=None
        )
    )

    occupied_vectors = set(feature_vectors)

    if len(occupied_vectors) != len(dataframe):
        raise ValueError(
            "Zbiór uczący zawiera powtarzające się wektory cech."
        )

    errors = []
    count = 0

    # Scenariusz referencyjny bez wprowadzania błędów
    if scenario == "clean":

        pass

    # Brakujące wartości na poziomie komórek
    elif scenario == "missing_values":

        count = calculate_error_count(
            len(dataframe) * len(features),
            P1_ERROR_RATES[scenario]
        )

        dataframe, errors = inject_missing_values(
            dataframe,
            audit,
            features,
            count,
            rng,
            feature_positions,
            feature_vectors,
            occupied_vectors
        )

    # Dodatkowe kopie rekordów
    elif scenario == "duplicates":

        count = calculate_error_count(
            len(dataframe),
            P1_ERROR_RATES[scenario]
        )

        dataframe, errors = inject_duplicates(
            dataframe,
            audit,
            count,
            rng
        )

    # Błędy zakresu, typu oraz syntetyczne anomalie
    else:

        count = calculate_error_count(
            len(dataframe),
            P1_ERROR_RATES[scenario]
        )

        dataframe, errors = inject_numeric_errors(
            dataframe,
            audit,
            dataset,
            scenario,
            count,
            rng,
            feature_positions,
            feature_vectors,
            occupied_vectors
        )

    # Kontrola wymaganej liczby wprowadzonych błędów
    if len(errors) != count:
        raise ValueError(
            f"Nie udało się wygenerować wymaganej liczby błędów. "
            f"Oczekiwano: {count}, uzyskano: {len(errors)}."
        )

    # Kontrola niezamierzonych duplikatów
    if (
        scenario != "duplicates"
        and dataframe[features].duplicated().any()
    ):
        raise ValueError(
            "Wykryto niezamierzone duplikaty wektorów cech."
        )

    # Ochrona etykiet oryginalnych rekordów
    if not dataframe[target].iloc[:len(original)].equals(
        original[target]
    ):
        raise ValueError(
            "Generator P1 zmodyfikował etykiety klas."
        )

    # Utworzenie rejestru rzeczywiście wprowadzonych błędów
    ground_truth = pd.DataFrame(
        errors,
        columns=GROUND_TRUTH_COLUMNS
    )

    return GeneratedData(
        dataframe=dataframe,
        ground_truth=ground_truth
    )


# Wybieranie rekordów do losowej zmiany etykiet
def select_random_label_noise(dataframe, count, rng):

    return rng.choice(
        len(dataframe),
        size=count,
        replace=False
    )


# Wybieranie rekordów do zmiany etykiet zależnej od klasy
def select_class_dependent_label_noise(
    dataframe,
    target,
    count,
    rng
):

    class_counts = dataframe[target].value_counts()

    if len(class_counts) != 2:
        raise ValueError(
            "Generator wymaga klasyfikacji binarnej."
        )

    # Wyznaczanie klasy większościowej i mniejszościowej
    majority_class = class_counts.index[0]
    minority_class = class_counts.index[1]

    majority_size = int(class_counts.iloc[0])
    minority_size = int(class_counts.iloc[1])

    if majority_size == minority_size:
        raise ValueError(
            "Nie można jednoznacznie wyznaczyć klasy mniejszościowej."
        )

    # Wyznaczanie proporcji błędnych etykiet
    weighted_minority = (
        MINORITY_NOISE_WEIGHT * minority_size
    )

    minority_fraction = (
        Decimal(weighted_minority)
        / Decimal(majority_size + weighted_minority)
    )

    minority_count = calculate_error_count(
        count,
        minority_fraction
    )

    majority_count = count - minority_count

    # Kontrola dostępnej liczby rekordów w obu klasach
    if (
        minority_count > minority_size
        or majority_count > majority_size
    ):
        raise ValueError(
            "Nie można uzyskać wymaganych proporcji szumu etykiet."
        )

    # Identyfikowanie rekordów należących do poszczególnych klas
    majority_indices = np.flatnonzero(
        dataframe[target].eq(majority_class).to_numpy()
    )

    minority_indices = np.flatnonzero(
        dataframe[target].eq(minority_class).to_numpy()
    )

    # Losowanie rekordów w obrębie każdej klasy
    selected_majority = rng.choice(
        majority_indices,
        size=majority_count,
        replace=False
    )

    selected_minority = rng.choice(
        minority_indices,
        size=minority_count,
        replace=False
    )

    selected = np.concatenate([
        selected_majority,
        selected_minority
    ])

    # Losowa kolejność wybranych rekordów
    return rng.permutation(selected)


# Generowanie błędnych etykiet dla eksperymentów P2 i P3
def generate_label_noise(
    dataset,
    noise_type,
    rate,
    seed=42
):

    if noise_type not in LABEL_NOISE_TYPES:
        raise ValueError(
            f"Nieznany mechanizm szumu etykiet: {noise_type}"
        )

    if rate not in LABEL_NOISE_RATES:
        raise ValueError(
            f"Nieobsługiwany poziom szumu etykiet: {rate}"
        )

    original, audit = load_training_data(dataset)

    dataframe = original.copy(deep=True)

    target = DATASETS[dataset]["target"]

    rng = np.random.default_rng(seed)

    # Wyznaczanie klas docelowych
    classes = sorted(
        dataframe[target].unique().tolist()
    )

    if len(classes) != 2:
        raise ValueError(
            "Generator wymaga dokładnie dwóch klas docelowych."
        )

    # Mapowanie każdej klasy na klasę przeciwną
    opposite_classes = {
        classes[0]: classes[1],
        classes[1]: classes[0]
    }

    # Obliczanie wymaganej liczby błędnych etykiet
    count = calculate_error_count(
        len(dataframe),
        rate
    )

    # Wybieranie rekordów zgodnie z mechanizmem szumu
    if noise_type == "random_label_noise":

        selected = select_random_label_noise(
            dataframe,
            count,
            rng
        )

    else:

        selected = select_class_dependent_label_noise(
            dataframe,
            target,
            count,
            rng
        )

    # Kontrola liczby i unikalności wybranych rekordów
    if (
        len(selected) != count
        or len(set(selected)) != count
    ):
        raise ValueError(
            "Niepoprawny wybór rekordów do zmiany etykiet."
        )

    errors = []

    # Zmienianie etykiet wybranych rekordów
    for row in selected:

        row = int(row)

        old_value = dataframe.at[row, target]
        new_value = opposite_classes[old_value]

        dataframe.at[row, target] = new_value

        register_error(
            errors,
            noise_type,
            row + 1,
            audit.iloc[row],
            target,
            old_value,
            new_value
        )

    # Kontrola rzeczywistej liczby zmienionych etykiet
    changed_labels = int(
        dataframe[target].ne(original[target]).sum()
    )

    if changed_labels != count or len(errors) != count:
        raise ValueError(
            "Liczba zmienionych etykiet jest niezgodna z założeniami."
        )

    # Kontrola zachowania oryginalnych cech wejściowych
    if not dataframe.drop(columns=target).equals(
        original.drop(columns=target)
    ):
        raise ValueError(
            "Generator błędnych etykiet zmodyfikował cechy wejściowe."
        )

    # Kontrola zachowania obu klas docelowych
    if set(dataframe[target].unique()) != set(classes):
        raise ValueError(
            "Po wprowadzeniu szumu zmienił się zbiór klas docelowych."
        )

    # Utworzenie rejestru rzeczywiście zmienionych etykiet
    ground_truth = pd.DataFrame(
        errors,
        columns=GROUND_TRUTH_COLUMNS
    )

    return GeneratedData(
        dataframe=dataframe,
        ground_truth=ground_truth
    )
