from data.data_validator import validate_data


# Pobieranie aktualnej pozycji rekordu
def get_row_position(dataframe, row):

    if (
        not isinstance(row, int)
        or row < 1
        or row - 1 not in dataframe.index
    ):
        raise ValueError(
            "Niepoprawny numer rekordu lub rekord został usunięty."
        )

    return int(dataframe.index.get_loc(row - 1))


# Korekta pojedynczej komórki
def correct_cell(
    dataframe,
    row,
    column,
    new_value,
    rules
):

    # Pobieranie aktualnej pozycji rekordu
    row_index = get_row_position(dataframe, row)

    # Sprawdzenie kolumny
    if column not in dataframe.columns:
        raise ValueError("Niepoprawna kolumna.")

    column_index = dataframe.columns.get_loc(column)

    # Sprawdzenie, czy wartość została zmieniona
    if str(dataframe.iat[row_index, column_index]) == new_value:
        raise ValueError(
            "Nowa wartość jest identyczna z obecną."
        )

    # Utworzenie tymczasowej kopii komórki
    candidate = dataframe.iloc[
        [row_index],
        [column_index]
    ].copy(deep=True)

    candidate.iat[0, 0] = new_value

    # Pobranie reguł dla poprawianej kolumny
    column_rules = (
        {column: rules[column]}
        if column in rules
        else {}
    )

    # Walidacja nowej wartości
    errors = validate_data(
        candidate,
        column_rules
    )

    if errors:
        raise ValueError(errors[0]["error_text"])

    # Zapis poprawnej wartości
    dataframe.iat[
        row_index,
        column_index
    ] = new_value

    return row_index, column_index


# Usuwanie zduplikowanego rekordu
def remove_duplicate(dataframe, row):

    # Pobieranie aktualnej pozycji rekordu
    row_index = get_row_position(dataframe, row)

    # Ponowne sprawdzenie, czy rekord jest duplikatem
    duplicate_mask = dataframe.duplicated(keep="first")

    if not duplicate_mask.iloc[row_index]:
        raise ValueError(
            "Rekord nie jest już duplikatem."
        )

    # Usunięcie rekordu z zachowaniem indeksów
    return dataframe.drop(index=row - 1)
