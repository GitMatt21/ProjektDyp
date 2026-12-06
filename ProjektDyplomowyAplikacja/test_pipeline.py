from decimal import Decimal

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data
from ml.data_splitter import split_data
from ml.model_pipeline import build_preprocessor


# Wczytywanie danych
dataframe = load_csv("datasets/test.csv")

original_data = dataframe.copy(deep=True)

# Definiowanie reguł walidacji
rules = {
    "age": {
        "type": "integer",
        "min": Decimal("0"),
        "max": Decimal("120")
    },
    "hours-per-week": {
        "type": "integer",
        "min": Decimal("0"),
        "max": Decimal("168")
    }
}

# Przygotowanie cech i etykiet
prepared_data = prepare_data(
    dataframe=dataframe,
    target_column="income",
    rules=rules
)

# Podział danych
split = split_data(prepared_data)

print("\nPODZIAŁ DANYCH:")

print("X_train:", split.X_train.shape)
print("X_test:", split.X_test.shape)

print("\nROZKŁAD KLAS - TRENING:")
print(split.y_train.value_counts())

print("\nROZKŁAD KLAS - TEST:")
print(split.y_test.value_counts())

print(
    "\nREKORDY TESTOWE O CECHACH IDENTYCZNYCH "
    "Z DANYMI UCZĄCYMI:",
    split.overlapping_test_rows
)

# Przygotowanie transformacji bez skalowania
preprocessor = build_preprocessor(
    prepared_data,
    scale_numeric=False
)

# Dopasowanie transformacji na zbiorze uczącym
X_train_transformed = preprocessor.fit_transform(
    split.X_train
)

# Transformacja zbioru testowego
X_test_transformed = preprocessor.transform(
    split.X_test
)

# Pobieranie median obliczonych podczas treningu
numeric_pipeline = (
    preprocessor.named_transformers_["numeric"]
)

imputer = numeric_pipeline.named_steps["imputer"]

print("\nMEDIANY CECH LICZBOWYCH:")
print(imputer.statistics_)

# Pobieranie kategorii poznanych podczas treningu
categorical_pipeline = (
    preprocessor.named_transformers_["categorical"]
)

encoder = categorical_pipeline.named_steps["encoder"]

print("\nKATEGORIE:")
print(encoder.categories_)

print("\nNAZWY CECH PO TRANSFORMACJI:")
print(preprocessor.get_feature_names_out())

print("\nPRZEKSZTAŁCONY ZBIÓR UCZĄCY:")
print(X_train_transformed)

print("\nPRZEKSZTAŁCONY ZBIÓR TESTOWY:")
print(X_test_transformed)

print("\nWYMIARY PO TRANSFORMACJI:")
print("X_train:", X_train_transformed.shape)
print("X_test:", X_test_transformed.shape)

# Przygotowanie transformacji ze skalowaniem
scaled_preprocessor = build_preprocessor(
    prepared_data,
    scale_numeric=True
)

X_train_scaled = scaled_preprocessor.fit_transform(
    split.X_train
)

X_test_scaled = scaled_preprocessor.transform(
    split.X_test
)

print("\nZBIÓR UCZĄCY ZE SKALOWANIEM:")
print(X_train_scaled)

print("\nZBIÓR TESTOWY ZE SKALOWANIEM:")
print(X_test_scaled)

# Sprawdzenie poprawności podziału
assert split.X_train.index.intersection(
    split.X_test.index
).empty

# Sprawdzenie obecności obu klas
assert split.y_train.nunique() == 2
assert split.y_test.nunique() == 2

# Sprawdzenie wymiarów przekształconych danych
assert (
    X_train_transformed.shape[1]
    == X_test_transformed.shape[1]
)

# Sprawdzenie nieznanej kategorii
assert "Masters" not in encoder.categories_[0]

# Sprawdzenie zachowania oryginalnego zbioru
assert dataframe.equals(original_data)

print("\nWSZYSTKIE TESTY PRZESZŁY POPRAWNIE.")
