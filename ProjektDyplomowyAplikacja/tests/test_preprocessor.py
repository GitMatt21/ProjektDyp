from decimal import Decimal

from data.data_loader import load_csv
from ml.data_preprocessor import prepare_data


# Wczytywanie zbioru testowego
dataframe = load_csv("datasets/test.csv")

# Tworzenie reguł walidacji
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

# Przygotowanie danych do uczenia maszynowego
prepared_data = prepare_data(
    dataframe=dataframe,
    target_column="income",
    rules=rules
)

print("\nCECHY WEJŚCIOWE X:")
print(prepared_data.X)

print("\nETYKIETY Y:")
print(prepared_data.y)

print("\nCECHY LICZBOWE:")
print(prepared_data.numeric_columns)

print("\nCECHY KATEGORYCZNE:")
print(prepared_data.categorical_columns)

print("\nREKORDY BEZ ETYKIET:")
print(prepared_data.excluded_rows)

print("\nNIEPOPRAWNE WARTOŚCI LICZBOWE:")
print(prepared_data.invalid_numeric_counts)

print("\nROZKŁAD KLAS:")
print(prepared_data.y.value_counts())

print("\nORYGINALNE DANE:")
print(dataframe)
