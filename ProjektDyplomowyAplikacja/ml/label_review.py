from dataclasses import dataclass

import pandas as pd  # type: ignore

from data.data_correction import correct_cell
from ml.data_preprocessor import prepare_category


@dataclass
class ReviewEntry:

    review_id: int
    index: int
    target_column: str
    old_label: str
    new_label: str
    decision: str
    model_name: str
    strategy: str
    snapshot: pd.DataFrame


class LabelReviewHistory:

    def __init__(self):

        self.entries = []
        self.latest = {}

    # Sprawdzenie aktualności ostatniej decyzji
    def is_current(
        self,
        entry,
        dataframe,
        target_column
    ):

        return (
            dataframe is not None
            and entry.target_column == target_column
            and self.latest.get(
                (entry.target_column, entry.index)
            ) is entry
            and entry.index in dataframe.index
            and dataframe.loc[
                [entry.index]
            ].equals(entry.snapshot)
        )

    # Pobieranie indeksów rekordów nadal zweryfikowanych
    def reviewed_indices(
        self,
        dataframe,
        target_column
    ):

        return {
            entry.index
            for entry in self.latest.values()
            if self.is_current(
                entry,
                dataframe,
                target_column
            )
        }

    # Pobieranie aktualnej decyzji dla pojedynczego rekordu
    def current_entry(
        self,
        index,
        dataframe,
        target_column
    ):

        entry = self.latest.get(
            (target_column, index)
        )

        if entry is not None and self.is_current(
            entry,
            dataframe,
            target_column
        ):

            return entry

        return None

    # Zapis decyzji i ewentualna korekta etykiety
    def review(
        self,
        dataframe,
        session,
        batch,
        index,
        new_label,
        rules,
        expected_snapshot
    ):

        target = session.target_column

        # Sprawdzenie zgodności kolumny docelowej
        if batch.target_column != target:

            raise ValueError(
                "Niezgodna kolumna docelowa."
            )

        # Ochrona zbioru testowego i kontrola kandydatów
        if (
            index not in session.train_indices
            or index in session.test_indices
            or index not in batch.selection.selected.index
            or index not in dataframe.index
        ):

            raise ValueError(
                "Rekord nie jest dostępnym kandydatem uczącym."
            )

        # Sprawdzenie aktualności danych
        if (
            expected_snapshot is None
            or not dataframe.equals(expected_snapshot)
        ):

            raise ValueError(
                "Dane uległy zmianie. "
                "Rozpocznij ponowną analizę."
            )

        # Ochrona przed ponowną weryfikacją
        if self.current_entry(
            index,
            dataframe,
            target
        ) is not None:

            raise ValueError(
                "Rekord został już zweryfikowany."
            )

        # Pobieranie aktualnej etykiety
        old_label = prepare_category(
            dataframe.at[index, target]
        )

        if (
            old_label not in session.classes
            or old_label != batch.table.at[
                index,
                "Zapisana etykieta"
            ]
        ):

            raise ValueError(
                "Etykieta uległa zmianie. "
                "Rozpocznij ponowną analizę."
            )

        # Akceptacja nie zmienia surowej wartości w zbiorze
        if new_label is None:

            final_label = old_label
            decision = "Zaakceptowano"

        else:

            # Sprawdzenie nowej etykiety
            if (
                new_label not in session.classes
                or new_label == old_label
            ):

                raise ValueError(
                    "Wybierz inną klasę "
                    "z listy dostępnych etykiet."
                )

            # Bezpieczna korekta kolumny docelowej
            correct_cell(
                dataframe,
                int(index) + 1,
                target,
                new_label,
                rules
            )

            final_label = new_label
            decision = "Zmodyfikowano"

        # Utworzenie wpisu historii weryfikacji
        entry = ReviewEntry(
            review_id=len(self.entries) + 1,
            index=int(index),
            target_column=target,
            old_label=old_label,
            new_label=final_label,
            decision=decision,
            model_name=batch.model_name,
            strategy=batch.selection.strategy,
            snapshot=dataframe.loc[
                [index]
            ].copy(deep=True)
        )

        self.entries.append(entry)

        self.latest[
            (target, int(index))
        ] = entry

        return entry
