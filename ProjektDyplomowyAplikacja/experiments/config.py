from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from experiments.prepare_splits import (
    DATASETS,
    RANDOM_STATE as SPLIT_RANDOM_STATE,
    TEST_SIZE as SPLIT_TEST_SIZE
)


# Ścieżki modułu badawczego
PROJECT_ROOT = Path(__file__).resolve().parent.parent

EXPERIMENTS_DIR = PROJECT_ROOT / "experiments"

REFERENCE_DIR = EXPERIMENTS_DIR / "reference_data"
SPLITS_DIR = EXPERIMENTS_DIR / "splits"
RESULTS_DIR = EXPERIMENTS_DIR / "results"
FIGURES_DIR = EXPERIMENTS_DIR / "figures"


# Ziarna losowości kolejnych powtórzeń eksperymentów
RANDOM_SEEDS = (42, 43, 44, 45, 46)


# Sumy kontrolne zatwierdzonych podziałów danych
SPLIT_HASHES = {
    "adult": {
        "train.csv": "1a1c5d3134bf6dffe03f360e9dc189ffd8527edee5b3e36109df21f746d03c91",
        "test.csv": "8c17fcb29f94e7a9139681951f96d7dde0f8b7bdb834dc2cb23fe0c1c78c0929",
        "split_audit.csv": "305977b3c4f512defe9863b85554940ad9cb16642ce6c80b9d80cad0fe0ed2fe"
    },
    "bank": {
        "train.csv": "07107bf16495f16e3982fa186c2cf68f4530a975f7f0c3c7bd0a7a7b82fed3e4",
        "test.csv": "cbcdcb87c979f3e3c902eb6c0aaeee6d48a4b91bd67356ed59d8082ab0b330b3",
        "split_audit.csv": "c88d152e097fe3b12b794a7a3d41d74ddb817db19b5374cba1b8874e0bc8e464"
    }
}


# Intensywności błędów w eksperymencie P1
P1_ERROR_RATES = {
    "missing_values": 0.05,
    "duplicates": 0.02,
    "out_of_range": 0.015,
    "invalid_type": 0.015,
    "synthetic_anomalies": 0.01
}


# Scenariusze eksperymentu P1
P1_SCENARIOS = ("clean", *P1_ERROR_RATES.keys())


# Wartości wykorzystywane podczas generowania błędów
MISSING_VALUE = "?"
INVALID_TYPE_VALUE = "abc"


# Parametry syntetycznych anomalii
SYNTHETIC_ANOMALIES = {
    "adult": {
        "column": "age",
        "value": "120"
    },
    "bank": {
        "column": "age",
        "value": "120"
    }
}


# Poziomy szumu etykiet w eksperymentach P2 i P3
LABEL_NOISE_RATES = (0.05, 0.10, 0.20)


# Mechanizmy generowania błędnych etykiet
LABEL_NOISE_TYPES = (
    "random_label_noise",
    "class_dependent_label_noise"
)


# Względna waga zaszumiania klasy mniejszościowej
MINORITY_NOISE_WEIGHT = 2


# Budżety weryfikacji rekordów w eksperymentach P2 i P3
REVIEW_BUDGET_PERCENTAGES = (1, 2, 5, 10)


# Struktura rejestru wprowadzonych błędów
GROUND_TRUTH_COLUMNS = (
    "error_id",
    "error_type",
    "row",
    "reference_row",
    "source_row",
    "column",
    "old_value",
    "new_value"
)


# Obliczanie liczby błędów z zaokrągleniem połówek w górę
def calculate_error_count(population_size, rate):

    if population_size < 0:
        raise ValueError("Liczebność populacji nie może być ujemna.")

    decimal_rate = Decimal(str(rate))

    if not decimal_rate.is_finite() or not 0 <= decimal_rate <= 1:
        raise ValueError("Intensywność błędów musi należeć do zakresu od 0 do 1.")

    count = Decimal(population_size) * decimal_rate

    return int(
        count.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )
