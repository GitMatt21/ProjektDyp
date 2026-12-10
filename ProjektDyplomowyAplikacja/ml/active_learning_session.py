from dataclasses import dataclass, replace

import pandas as pd  # type: ignore

from ml.data_preprocessor import prepare_data
from ml.data_splitter import DataSplit, split_data
from ml.active_learning import generate_oof_predictions
from ml.query_strategies import calculate_strategy_scores
from ml.query_selector import SelectionResult, select_records


class ActiveLearningSession:

    def __init__(
        self,
        dataframe,
        target_column,
        rules,
        *,
        _initial_split=None
    ):

        if _initial_split is None:

            prepared = prepare_data(
                dataframe,
                target_column,
                rules
            )

            split = split_data(prepared)

        else:

            split = _initial_split

        # Utrwalenie kolumny docelowej i dostępnych klas
        self.target_column = target_column

        self.classes = tuple(
            sorted(split.y_train.unique())
        )

        # Utrwalenie podziału i kopii testu
        self.train_indices = (
            split.X_train.index.sort_values()
        )

        self.test_frame = dataframe.loc[
            split.X_test.index
        ].copy(deep=True)

    # Inicjalizacja sesji bez ponownego przygotowania tych samych danych
    @classmethod
    def create_with_split(
        cls,
        dataframe,
        target_column,
        rules
    ):

        prepared = prepare_data(
            dataframe,
            target_column,
            rules
        )

        split = split_data(prepared)

        session = cls(
            dataframe,
            target_column,
            rules,
            _initial_split=split
        )

        # Zachowanie kolejności rekordów z dotychczasowego prepare_split
        order = session.train_indices.append(
            session.test_indices
        )

        prepared = replace(
            prepared,
            X=prepared.X.loc[order],
            y=prepared.y.loc[order],
            excluded_rows=[]
        )

        # Uporządkowanie zbioru uczącego bez ponownej konwersji wartości
        split = replace(
            split,
            X_train=prepared.X.loc[
                session.train_indices
            ],
            y_train=prepared.y.loc[
                session.train_indices
            ]
        )

        return session, prepared, split

    @property
    def test_indices(self):

        return self.test_frame.index

    # Przygotowanie danych z zachowaniem stałego podziału
    def prepare_split(
        self,
        dataframe,
        target_column,
        rules
    ):

        if target_column != self.target_column:

            raise ValueError(
                "Sesja ma inną kolumnę docelową. "
                "Wczytaj zbiór ponownie."
            )

        # Kontrola integralności niezmiennego testu
        if (
            not self.test_indices.isin(dataframe.index).all()
            or not dataframe.loc[self.test_indices].equals(
                self.test_frame
            )
        ):

            raise ValueError(
                "Zbiór testowy został zmieniony."
            )

        # Uwzględnianie bieżących wartości i usunięć w treningu
        available = self.train_indices[
            self.train_indices.isin(dataframe.index)
        ]

        working = pd.concat([
            dataframe.loc[available],
            self.test_frame
        ])

        prepared = prepare_data(
            working,
            target_column,
            rules
        )

        # Odtwarzanie zbioru uczącego
        X_train = prepared.X.loc[
            prepared.X.index.isin(available)
        ]

        y_train = prepared.y.loc[X_train.index]

        # Odtwarzanie niezmiennego zbioru testowego
        X_test = prepared.X.loc[self.test_indices]

        y_test = prepared.y.loc[self.test_indices]

        # Sprawdzenie obecności obu klas
        if set(y_train.unique()) != set(y_test.unique()):

            raise ValueError(
                "Obie klasy muszą występować "
                "w treningu i teście."
            )

        # Wykrywanie identycznych wektorów cech
        overlap = X_test.merge(
            X_train.drop_duplicates(),
            on=list(X_train.columns),
            how="inner"
        )

        return prepared, DataSplit(
            X_train=X_train,
            X_test=X_test,
            y_train=y_train,
            y_test=y_test,
            overlapping_test_rows=len(overlap)
        )


@dataclass
class CandidateBatch:

    selection: SelectionResult
    table: pd.DataFrame
    n_splits: int
    model_name: str
    target_column: str


# Generowanie kandydatów wyłącznie ze zbioru uczącego
def build_candidates(
    prepared,
    split,
    model_name,
    target_column,
    strategy,
    budget_percent,
    excluded_indices=None,
    *,
    progress=None
):

    if not split.X_train.index.intersection(
        split.X_test.index
    ).empty:

        raise ValueError(
            "Trening i test nie mogą się nakładać."
        )

    # Generowanie predykcji OOF
    if progress is not None:

        progress("Generowanie predykcji OOF...")

    oof = generate_oof_predictions(
        prepared,
        split.X_train,
        split.y_train,
        model_name=model_name
    )

    # Obliczanie miar strategii
    if progress is not None:

        progress("Obliczanie miar strategii...")

    scores = calculate_strategy_scores(
        oof.probabilities,
        split.y_train
    )

    # Wybieranie rekordów według budżetu
    if progress is not None:

        progress("Tworzenie rankingu i wybór kandydatów...")

    selection = select_records(
        scores,
        strategy,
        budget_percent,
        excluded_indices
    )

    indices = selection.selected.index

    probabilities = oof.probabilities.loc[indices]

    # Przygotowanie tabeli w kolejności rankingu
    if progress is not None:

        progress("Przygotowanie tabeli kandydatów...")

    table = pd.DataFrame(index=indices)

    table["Pozycja"] = selection.selected["rank"]

    table["Rekord"] = [
        int(i) + 1 for i in indices
    ]

    table["Zapisana etykieta"] = (
        split.y_train.loc[indices]
    )

    table["Predykcja OOF"] = (
        probabilities.idxmax(axis=1)
    )

    # Dodawanie prawdopodobieństw poszczególnych klas
    for label in probabilities.columns:

        table[f"P({label})"] = probabilities[label]

    table["Wartość miary"] = (
        selection.selected["score"]
    )

    table["Podzbiór OOF"] = oof.fold_ids.loc[indices]

    return CandidateBatch(
        selection,
        table,
        oof.n_splits,
        model_name,
        target_column
    )
