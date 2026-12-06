import csv
from pathlib import Path
import pandas as pd  # type: ignore


# Zapisywanie zbioru danych do nowego pliku CSV
def save_csv(
    dataframe,
    path,
    separator=",",
    has_header=True,
    source_path=None
):

    path = Path(path)

    # Sprawdzenie rozszerzenia pliku
    if path.suffix.lower() != ".csv":

        raise ValueError(
            "Plik docelowy musi mieć rozszerzenie .csv."
        )

    # Sprawdzenie separatora
    if separator not in (",", ";", "\t"):

        raise ValueError(
            "Nieobsługiwany separator."
        )

    # Sprawdzenie zawartości zbioru
    if dataframe.empty:

        raise ValueError(
            "Zbiór danych jest pusty."
        )

    # Zabezpieczenie oryginalnego pliku
    if (
        source_path is not None
        and path.resolve() == Path(source_path).resolve()
    ):

        raise ValueError(
            "Nie można nadpisać pliku źródłowego."
        )

    # Utworzenie pliku bez możliwości nadpisania
    file = path.open(
        "x",
        encoding="utf-8-sig",
        newline=""
    )

    try:

        with file:

            writer = csv.writer(
                file,
                delimiter=separator
            )

            # Zapisywanie nagłówków kolumn
            if has_header:

                writer.writerow(
                    dataframe.columns
                )

            # Zapisywanie rekordów bez indeksów
            for record in dataframe.itertuples(
                index=False,
                name=None
            ):

                writer.writerow(
                    "" if pd.isna(value)
                    else str(value)
                    for value in record
                )

    except Exception:

        # Próba usunięcia niekompletnego pliku
        try:

            path.unlink()

        except OSError:

            pass

        raise
