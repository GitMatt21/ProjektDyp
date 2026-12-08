import numpy as np  # type: ignore
import pandas as pd  # type: ignore


# Kierunki sortowania miar poszczególnych strategii
STRATEGY_ASCENDING = {
    "Random sampling": False,
    "Least confidence": False,
    "Margin sampling": True,
    "Entropy sampling": False,
    "Self-confidence": True
}


# Obliczanie miar dla wszystkich rekordów
def calculate_strategy_scores(
    probabilities,
    y,
    random_state=42
):

    # Sprawdzenie wymiarów i zgodności indeksów
    if probabilities.empty or probabilities.shape[1] != 2:

        raise ValueError(
            "Wymagana jest macierz prawdopodobieństw dwóch klas."
        )

    if (
        not probabilities.index.equals(y.index)
        or not probabilities.index.is_unique
        or not probabilities.columns.is_unique
        or probabilities.columns.hasnans
    ):

        raise ValueError(
            "Niepoprawne indeksy lub nazwy klas."
        )

    # Sprawdzenie zapisanych etykiet
    if (
        y.isna().any()
        or not y.isin(probabilities.columns).all()
    ):

        raise ValueError(
            "Etykiety zawierają braki lub nieznane klasy."
        )

    # Sprawdzenie prawdopodobieństw
    try:

        values = probabilities.to_numpy(dtype=float)

    except (TypeError, ValueError) as error:

        raise ValueError(
            "Prawdopodobieństwa muszą być liczbami."
        ) from error

    if (
        not np.isfinite(values).all()
        or (values < 0).any()
        or (values > 1).any()
        or not np.allclose(
            values.sum(axis=1),
            1.0,
            rtol=0,
            atol=1e-10
        )
    ):

        raise ValueError(
            "Niepoprawne wartości prawdopodobieństw."
        )

    # Random sampling
    rng = np.random.default_rng(random_state)
    random_scores = rng.random(len(y))

    # Least confidence
    least_confidence = 1.0 - values.max(axis=1)

    # Margin sampling dla dwóch klas
    margin = np.abs(
        values[:, 0] - values[:, 1]
    )

    # Entropy sampling z uwzględnieniem prawdopodobieństwa zerowego
    log_values = np.zeros_like(values)

    np.log2(
        values,
        out=log_values,
        where=values > 0
    )

    entropy = -(values * log_values).sum(axis=1)

    # Self-confidence na podstawie zapisanych etykiet
    label_positions = probabilities.columns.get_indexer(y)

    self_confidence = values[
        np.arange(len(y)),
        label_positions
    ]

    # Zachowanie indeksów rekordów i wartości miar
    return pd.DataFrame({
        "Random sampling": random_scores,
        "Least confidence": least_confidence,
        "Margin sampling": margin,
        "Entropy sampling": entropy,
        "Self-confidence": self_confidence
    }, index=probabilities.index)
