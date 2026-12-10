from os import cpu_count

import pandas as pd  # type: ignore

from sklearn.ensemble import RandomForestClassifier  # type: ignore
from sklearn.linear_model import LogisticRegression  # type: ignore

from ml.data_preprocessor import PreparedData
from ml.model_pipeline import build_pipeline


# Równoległy trening drzew z zachowaniem kolejności predykcji
class ParallelTrainingRandomForest(RandomForestClassifier):

    def fit(self, X, y, sample_weight=None):

        previous_jobs = self.n_jobs

        # Ograniczenie liczby wątków podczas treningu
        self.n_jobs = min(4, cpu_count() or 1)

        try:

            return super().fit(
                X,
                y,
                sample_weight=sample_weight
            )

        finally:

            # Przywrócenie sekwencyjnych predykcji także po wyjątku
            self.n_jobs = previous_jobs


class ModelManager:

    def __init__(
        self,
        prepared_data: PreparedData,
        model_name="Random Forest",
        random_state=42
    ):

        # Przechowywanie konfiguracji modelu
        self.model_name = model_name

        self.feature_columns = list(
            prepared_data.X.columns
        )

        # Inicjalizacja Random Forest
        if model_name == "Random Forest":

            estimator = ParallelTrainingRandomForest(
                n_estimators=100,
                random_state=random_state,
                n_jobs=1
            )

            scale_numeric = False

        # Inicjalizacja Logistic Regression
        elif model_name == "Logistic Regression":

            estimator = LogisticRegression(
                max_iter=1000,
                random_state=random_state
            )

            scale_numeric = True

        else:

            raise ValueError(
                f"Nieobsługiwany klasyfikator: {model_name}."
            )

        # Budowanie kompletnego Pipeline
        self.model = build_pipeline(
            prepared_data,
            estimator,
            scale_numeric=scale_numeric
        )

        # Informacja o stanie wytrenowania modelu
        self.is_trained = False

    # Sprawdzanie zgodności cech wejściowych
    def check_features(self, X):

        if (
            X.empty
            or list(X.columns) != self.feature_columns
        ):

            raise ValueError(
                "Niepoprawny zestaw cech wejściowych."
            )

    # Trenowanie modelu klasyfikacyjnego
    def train(self, X, y):

        # Sprawdzenie cech wejściowych
        self.check_features(X)

        # Sprawdzenie zgodności indeksów
        if (
            not X.index.equals(y.index)
            or not X.index.is_unique
        ):

            raise ValueError(
                "Indeksy cech i etykiet muszą być "
                "zgodne i unikalne."
            )

        # Sprawdzenie klas docelowych
        if y.isna().any() or y.nunique() != 2:

            raise ValueError(
                "Trening wymaga dwóch klas "
                "bez brakujących etykiet."
            )

        # Trenowanie Pipeline
        self.is_trained = False

        self.model.fit(X, y)

        self.is_trained = True

    # Sprawdzenie stanu wytrenowania modelu
    def check_trained(self):

        if not self.is_trained:

            raise ValueError(
                "Najpierw wytrenuj model."
            )

    # Przewidywanie klas
    def predict(self, X):

        self.check_trained()
        self.check_features(X)

        predictions = self.model.predict(X)

        # Zachowanie indeksów analizowanych rekordów
        return pd.Series(
            predictions,
            index=X.index,
            name="prediction"
        )

    # Wyznaczanie prawdopodobieństw klas
    def predict_proba(self, X):

        self.check_trained()
        self.check_features(X)

        probabilities = self.model.predict_proba(X)

        # Zachowanie indeksów rekordów i nazw klas
        return pd.DataFrame(
            probabilities,
            index=X.index,
            columns=self.model.classes_
        )
