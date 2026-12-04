import csv
from datetime import datetime
from pathlib import Path


# Definicja pól statystyk
STATISTICS_FIELDS = [
    ("Model:", "model"),
    ("Zbiór danych:", "dataset"),
    ("Accuracy:", "accuracy"),
    ("Precision (macro):", "precision"),
    ("Recall (macro):", "recall"),
    ("F1-score (macro):", "f1"),
    ("Wykryte błędy:", "detected_errors")
]


# Klucze metryk modelu
METRIC_KEYS = ("accuracy", "precision", "recall", "f1")


# Formatowanie wartości statystyk
def format_statistics_value(key, value):
    if value is None:
        return "—"

    if key in METRIC_KEYS:
        return f"{value:.4f}"

    return str(value)


# Eksport statystyk do TXT
def export_statistics_report(
    path,
    previous_statistics,
    latest_statistics
):
    if not previous_statistics and not latest_statistics:
        raise ValueError("Brak wyników do eksportu.")

    lines = [
        "RAPORT STATYSTYK MODELU",
        f"Data eksportu: {datetime.now():%Y-%m-%d %H:%M:%S}",
        ""
    ]

    for title, statistics in (
        ("Ostatnie statystyki", previous_statistics),
        ("Najnowsze statystyki", latest_statistics)
    ):
        lines.extend([title, "=" * len(title)])

        if not statistics:
            lines.append("Brak wyników analizy")
        else:
            for label, key in STATISTICS_FIELDS:
                value = format_statistics_value(
                    key, statistics.get(key)
                )

                lines.append(f"{label} {value}")

        lines.append("")

    Path(path).write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


# Eksport statystyk do CSV
def export_statistics_csv(
    path,
    previous_statistics,
    latest_statistics
):
    if not previous_statistics and not latest_statistics:
        raise ValueError("Brak wyników do eksportu.")

    with open(path, "w", newline="", encoding="utf-8-sig") as file:

        writer = csv.writer(file, delimiter=";")

        # Zapis nagłówków
        headers = ["Statystyki"]

        for label, key in STATISTICS_FIELDS:
            headers.append(label.rstrip(":"))

        writer.writerow(headers)

        # Zapis obu zestawów statystyk
        for title, statistics in (
            ("Ostatnie", previous_statistics),
            ("Najnowsze", latest_statistics)
        ):

            if not statistics:
                continue

            row = [title]

            for label, key in STATISTICS_FIELDS:
                value = statistics.get(key)

                if value is None:
                    value = ""

                elif key in METRIC_KEYS:
                    value = f"{value:.4f}".replace(".", ",")

                row.append(value)

            writer.writerow(row)
