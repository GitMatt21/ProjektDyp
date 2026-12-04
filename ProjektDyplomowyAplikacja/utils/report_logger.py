import csv

# Eksport raportu znalezionych błędów do CSV
def export_errors_report(path, errors):
    if not errors:
        raise ValueError("Brak błędów do eksportu.")

    with open(path, "w", newline="", encoding="utf-8-sig") as file:

        writer = csv.writer(file, delimiter=";")

        # Zapis nagłówków
        writer.writerow([
            "ID",
            "Informacje o błędzie",
            "Rekord",
            "Kolumna",
            "Obecna wartość",
            "Nowa wartość",
            "Status"
        ])

        # Zapis informacji o błędach
        for number, error in enumerate(errors, start=1):
            writer.writerow([
                number,
                error.get("error_text"),
                error.get("row"),
                error.get("column"),
                error.get("current_value"),
                error.get("new_value"),
                error.get("status")
            ])