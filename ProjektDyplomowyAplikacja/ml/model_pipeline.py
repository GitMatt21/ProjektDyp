from sklearn.compose import ColumnTransformer  # type: ignore
from sklearn.impute import SimpleImputer  # type: ignore
from sklearn.pipeline import Pipeline  # type: ignore

from sklearn.preprocessing import (
    OneHotEncoder,
    StandardScaler
)  # type: ignore

from ml.data_preprocessor import PreparedData


MISSING_CATEGORY = "__BRAK__"


# Budowanie mechanizmu przetwarzania cech
def build_preprocessor(
    prepared_data: PreparedData,
    scale_numeric=False
):

    transformers = []

    # Przetwarzanie cech liczbowych
    if prepared_data.numeric_columns:

        numeric_steps = [
            (
                "imputer",
                SimpleImputer(
                    strategy="median",
                    keep_empty_features=True
                )
            )
        ]

        # Opcjonalna standaryzacja cech liczbowych
        if scale_numeric:

            numeric_steps.append(
                (
                    "scaler",
                    StandardScaler()
                )
            )

        numeric_pipeline = Pipeline(
            numeric_steps
        )

        transformers.append(
            (
                "numeric",
                numeric_pipeline,
                prepared_data.numeric_columns
            )
        )

    # Przetwarzanie cech kategorycznych
    if prepared_data.categorical_columns:

        categorical_pipeline = Pipeline([
            (
                "imputer",
                SimpleImputer(
                    strategy="constant",
                    fill_value=MISSING_CATEGORY,
                    keep_empty_features=True
                )
            ),
            (
                "encoder",
                OneHotEncoder(
                    handle_unknown="ignore"
                )
            )
        ])

        transformers.append(
            (
                "categorical",
                categorical_pipeline,
                prepared_data.categorical_columns
            )
        )

    # Sprawdzenie dostępności cech
    if not transformers:

        raise ValueError(
            "Brak cech do przetworzenia."
        )

    # Połączenie transformacji liczbowych i kategorycznych
    return ColumnTransformer(
        transformers=transformers,
        remainder="drop"
    )


# Budowanie kompletnego Pipeline klasyfikacyjnego
def build_pipeline(
    prepared_data: PreparedData,
    estimator,
    scale_numeric=False
):

    # Przygotowanie transformacji danych
    preprocessor = build_preprocessor(
        prepared_data,
        scale_numeric=scale_numeric
    )

    # Połączenie przetwarzania danych z klasyfikatorem
    return Pipeline([
        (
            "preprocessor",
            preprocessor
        ),
        (
            "model",
            estimator
        )
    ])
