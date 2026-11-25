from datetime import datetime

REPORT_FILE = "raport.txt"

def init_report():
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("========================\n")
        f.write("Raport\n")
        f.write("========================\n")
        f.write("Znalezione błędy:\n")
        f.write("========================\n")
        f.write("Wprowadzone zmiany:\n")
        f.write("========================\n")

def log_error(error_text):
    if not error_text.strip():
        return
    time = datetime.now().strftime("%H:%M:%S")
    with open(REPORT_FILE, "r+", encoding="utf-8") as f:
        content = f.read()
        # podział na sekcję błędów i resztę
        parts = content.split("Wprowadzone zmiany:\n")
        errors_section = parts[0]
        rest = "Wprowadzone zmiany:\n" + parts[1] if len(parts) > 1 else ""
        # dopisywanie błędu po sekcji błędów
        errors_section += f"{time} | Błąd: {error_text}\n"
        # zapis
        f.seek(0)
        f.write(errors_section + rest)
        f.truncate()

def save_changes(*changes):
    if not changes:
        return
    time = datetime.now().strftime("%H:%M:%S")
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        for change in changes:
            if change.strip():
                f.write(f"{time} | Wprowadzono zmianę: {change}\n")