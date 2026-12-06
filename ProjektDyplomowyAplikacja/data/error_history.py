import json

from data.data_correction import get_row_position, format_record
from data.data_validator import create_error


PENDING = "Oczekuje na weryfikację"
MODIFIED = "Zmodyfikowano"
ACCEPTED = "Zaakceptowano"
STALE = "Nieaktualne (brak w bieżących wynikach)"
INACTIVE = "Nieaktywne (detektor nieuruchomiony)"


# Rozpoznawanie anomalii całego rekordu
def is_anomaly(error):

    return (
        error["column"] is None
        and error["error_text"].startswith("Podejrzenie anomalii")
    )


# Tworzenie identyfikatora rodzaju zgłoszenia i konfiguracji
def make_scope(error, rules, target_column):

    description = error["error_text"]
    column = error["column"]
    context = rules.get(column)

    if is_anomaly(error):

        description = "Podejrzenie anomalii (Isolation Forest)"

        context = {
            "rules": rules,
            "target": target_column
        }

    return json.dumps(
        [description, error["row"], column, context],
        ensure_ascii=False,
        sort_keys=True,
        default=str
    )


# Pobieranie ostatniej wartości zgłoszenia
def effective_value(error):

    if error.get("new_value") is not None:

        return error["new_value"]

    return error["current_value"]


# Pobieranie aktualnej wartości ze zbioru roboczego
def current_snapshot(dataframe, error):

    row = error["row"]
    column = error["column"]

    row_index = get_row_position(dataframe, row)

    if column is None:

        return format_record(dataframe, row)

    if column not in dataframe.columns:

        raise ValueError("Kolumna nie istnieje w zbiorze.")

    return create_error(
        error["error_text"],
        row,
        column,
        dataframe.iloc[row_index][column]
    )["current_value"]


# Łączenie historii z bieżącymi wynikami
def merge_history(
    previous,
    detected,
    dataframe,
    rules,
    target_column,
    anomaly_ran
):

    history = [
        error.copy()
        for error in previous
    ]

    accepted = set()
    pending = {}

    for error in history:

        key = (
            error["history_scope"],
            effective_value(error)
        )

        status = error["status"]

        # Weryfikacja aktualności wcześniejszej akceptacji
        if status == ACCEPTED and error.get(
            "acceptance_active", False
        ):

            try:

                unchanged = (
                    error["history_scope"]
                    == make_scope(
                        error,
                        rules,
                        target_column
                    )
                    and current_snapshot(dataframe, error)
                    == effective_value(error)
                )

            except ValueError:

                unchanged = False

            error["acceptance_active"] = unchanged

            if unchanged:

                accepted.add(key)

        elif status == PENDING:

            pending[key] = error

        elif status == MODIFIED:

            error["active"] = False

    seen = set()
    matched_ids = set()

    new_count = 0
    accepted_count = 0

    for error in detected:

        scope = make_scope(
            error,
            rules,
            target_column
        )

        key = (
            scope,
            error["current_value"]
        )

        if key in seen:

            continue

        seen.add(key)

        if key in accepted:

            accepted_count += 1
            continue

        existing = pending.get(key)

        if existing is not None:

            existing["error_text"] = error["error_text"]
            existing["active"] = True

            matched_ids.add(
                existing["history_id"]
            )

            continue

        # Dodawanie nowych zgłoszeń na końcu historii
        entry = {
            **error,
            "history_scope": scope,
            "history_id": len(history) + 1,
            "new_value": None,
            "status": PENDING,
            "active": True,
            "acceptance_active": False
        }

        history.append(entry)

        matched_ids.add(
            entry["history_id"]
        )

        new_count += 1

    # Zamykanie zgłoszeń nieobecnych w aktualnych wynikach
    for error in history:

        if (
            error["status"] == PENDING
            and error["history_id"] not in matched_ids
        ):

            error["status"] = (
                INACTIVE
                if is_anomaly(error) and not anomaly_ran
                else STALE
            )

            error["active"] = False

    return history, new_count, accepted_count
