# Analiza i wykrywanie błędów w zbiorach danych uczących z wykorzystaniem metod aktywnego uczenia maszynowego

## 1. Informacje o projekcie

Projekt stanowi część pracy inżynierskiej poświęconej analizie jakości zbiorów danych wykorzystywanych w procesie uczenia maszynowego.

Celem projektu jest opracowanie aplikacji umożliwiającej wykrywanie, analizowanie oraz korygowanie błędów występujących w zbiorach danych uczących z wykorzystaniem walidacji regułowej, metod wykrywania anomalii oraz strategii aktywnego uczenia maszynowego (Active Learning).

Aplikacja posiada graficzny interfejs użytkownika, który umożliwia przeprowadzenie procesu analizy danych bez konieczności bezpośredniej ingerencji w kod źródłowy.

**Nazwa aplikacji:** System Walidacji Danych

**Wersja projektu:** V0.7 – System Integration

## 2. Funkcjonalności aplikacji

### 2.1. Zarządzanie zbiorami danych

- Wczytywanie danych z plików CSV, DATA oraz TXT.
- Obsługa separatorów: przecinek, średnik i tabulator.
- Obsługa plików z nagłówkami oraz bez nagłówków.
- Importowanie plików do katalogu danych aplikacji.
- Wyświetlanie danych w postaci tabelarycznej.
- Wybór kolumny docelowej.
- Zapisywanie zmodyfikowanych danych do nowego pliku CSV.
- Ochrona pliku źródłowego przed nadpisaniem podczas zapisu danych.

### 2.2. Walidacja regułowa

- Wykrywanie brakujących wartości.
- Wykrywanie zduplikowanych rekordów.
- Weryfikacja typów danych liczbowych.
- Weryfikacja dopuszczalnych zakresów wartości.
- Konfigurowanie indywidualnych reguł walidacji dla poszczególnych kolumn.

### 2.3. Wykrywanie anomalii

Wykrywanie nietypowych rekordów z wykorzystaniem algorytmu Isolation Forest.

Użytkownik może przeanalizować wskazane rekordy, zaakceptować ich wartości, skorygować dane lub usunąć rekord.

Wykryta anomalia stanowi wskazanie potencjalnego błędu i wymaga weryfikacji przez użytkownika.

### 2.4. Klasyfikacja danych

Aplikacja wykorzystuje dwa modele klasyfikacyjne:

- Random Forest,
- Logistic Regression.

Proces przygotowania danych obejmuje:

- rozpoznawanie cech liczbowych na podstawie reguł walidacji;
- przetwarzanie cech kategorycznych;
- uzupełnianie brakujących wartości na potrzeby modelu;
- kodowanie cech kategorycznych metodą One-Hot Encoding;
- standaryzację cech liczbowych dla Logistic Regression;
- stratyfikowany podział danych na zbiór uczący i testowy w proporcji 70:30.

Transformacje wymagające dopasowania do danych są wykonywane w ramach mechanizmu Pipeline biblioteki scikit-learn.

Jakość klasyfikacji oceniana jest za pomocą następujących metryk:

- Accuracy,
- Precision macro,
- Recall macro,
- F1-score macro.

### 2.5. Aktywne uczenie maszynowe

Moduł Active Learning umożliwia wybór rekordów uczących przeznaczonych do weryfikacji etykiet przez użytkownika.

Dostępne strategie wyboru:

| Strategia | Kryterium wyboru |
| --- | --- |
| Random sampling | Losowy wybór rekordów |
| Least confidence | Najniższa pewność przewidywanej klasy |
| Margin sampling | Najmniejsza różnica prawdopodobieństw klas |
| Entropy sampling | Największa entropia rozkładu prawdopodobieństw |
| Self-confidence | Najniższe prawdopodobieństwo zapisanej etykiety |

Dostępne budżety weryfikacji:

- 1%,
- 2%,
- 5%,
- 10%.

Prawdopodobieństwa wykorzystywane do wyboru kandydatów generowane są metodą Out-of-Fold (OOF), z zastosowaniem maksymalnie pięciu stratyfikowanych podzbiorów.

Użytkownik może zaakceptować istniejącą etykietę lub zastąpić ją inną etykietą należącą do dostępnego zbioru klas.

Kolejne iteracje obejmują ponowne trenowanie modelu na aktualnych danych uczących oraz wybór następnych kandydatów do weryfikacji.

W ramach sesji Active Learning zachowywany jest stały zbiór testowy. Rekordy testowe nie uczestniczą w procesie wyboru kandydatów ani korekty etykiet w module Active Learning.

### 2.6. Korekta danych i raportowanie

- Ręczna korekta niepoprawnych wartości.
- Usuwanie zduplikowanych rekordów.
- Weryfikacja rekordów wskazanych jako anomalie.
- Akceptowanie zgłoszeń bez modyfikowania danych.
- Prowadzenie historii zgłoszeń i weryfikacji etykiet.
- Filtrowanie zaakceptowanych zgłoszeń.
- Eksport raportu błędów do pliku CSV.
- Eksport statystyk klasyfikacji do plików TXT oraz CSV.
- Porównywanie bieżących i poprzednich wyników klasyfikacji.

### 2.7. Integracja systemu

- Wykonywanie analizy w osobnym wątku roboczym.
- Informowanie użytkownika o aktualnym etapie obliczeń.
- Zabezpieczenie interfejsu przed równoczesnym uruchomieniem analiz.
- Równoległy trening Random Forest z ograniczoną liczbą zadań.
- Obsługa błędów wczytywania, zapisywania i przetwarzania danych.
- Przywracanie dostępności interfejsu po zakończeniu lub niepowodzeniu analizy.

### 2.8. Personalizacja interfejsu

- Obsługa jasnego i ciemnego motywu aplikacji.
- Przełączanie motywów za pomocą przycisku z symbolem słońca lub księżyca.
- Zachowanie natywnego stylu kontrolek systemowych.
- Zmiana motywu bez konieczności ponownego uruchamiania aplikacji.
- Zapamiętywanie wybranego motywu za pomocą mechanizmu QSettings.
- Powiększony obszar klikalności pól wyboru.

## 3. Zastosowane technologie

| Technologia | Zastosowanie |
| --- | --- |
| Python | Główny język programowania |
| PyQt6 | Graficzny interfejs użytkownika i wielowątkowość |
| pandas | Przetwarzanie i zarządzanie danymi tabelarycznymi |
| NumPy | Obliczenia numeryczne |
| scikit-learn | Algorytmy uczenia maszynowego i ocena klasyfikacji |
| Pillow | Narzędzie pomocnicze do generowania ikony aplikacji |
| Git | Kontrola wersji projektu |
| GitHub | Przechowywanie repozytorium projektu |

## 4. Wymagania środowiskowe

Środowisko wykorzystane podczas implementacji i testowania:

- System operacyjny: Windows.
- Python 3.11.9.
- pandas 2.3.3.
- scikit-learn 1.8.0.

Kompletna lista wymaganych bibliotek wraz z wersjami znajduje się w pliku `ProjektDyplomowyAplikacja/requirements.txt`.

Zalecane jest uruchamianie aplikacji w odrębnym środowisku wirtualnym Pythona.

## 5. Instalacja i uruchomienie

### 5.1. Pobranie projektu

Pobierz repozytorium za pomocą GitHub Desktop, polecenia Git lub opcji Download ZIP dostępnej w serwisie GitHub.

W przypadku pobrania archiwum ZIP rozpakuj jego zawartość.

Otwórz terminal PowerShell w głównym katalogu pobranego repozytorium.

### 5.2. Przejście do katalogu aplikacji

```powershell
cd ProjektDyplomowyAplikacja
```

### 5.3. Utworzenie środowiska wirtualnego

```powershell
py -3.11 -m venv .venv
```

### 5.4. Instalacja zależności

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 5.5. Sprawdzenie zależności

```powershell
.\.venv\Scripts\python.exe -m pip check
```

### 5.6. Uruchomienie aplikacji

```powershell
.\.venv\Scripts\python.exe -B main.py
```

Powyższe polecenia nie wymagają aktywowania środowiska wirtualnego.

## 6. Instrukcja obsługi

### 6.1. Wczytanie danych

1. Uruchom aplikację.
2. Wybierz plik w eksploratorze danych lub skorzystaj z przycisku „Importuj”.
3. Ustaw odpowiedni separator.
4. Określ, czy pierwszy wiersz zawiera nagłówki.
5. Kliknij przycisk „Wczytaj”.
6. Sprawdź poprawność danych w panelu podglądu.

### 6.2. Konfiguracja analizy

1. Wybierz kolumnę docelową w panelu podglądu danych.
2. Otwórz okno „Reguły walidacji”.
3. Określ typy danych oraz dopuszczalne zakresy wartości liczbowych.
4. Zapisz reguły.
5. Wybierz model z listy dostępnych modeli.
6. Opcjonalnie skonfiguruj Active Learning.
7. Kliknij przycisk „Rozpocznij”.

### 6.3. Analiza wyników

Po zakończeniu obliczeń aplikacja prezentuje informacje o wykrytych błędach, anomaliach lub wynikach klasyfikacji, zależnie od wybranego modelu.

Dwukrotne kliknięcie zgłoszenia w panelu błędów umożliwia jego szczegółową weryfikację.

Przycisk „Statystyki” pozwala wyświetlić wyniki klasyfikacji.

Jeżeli włączono Active Learning i wygenerowano ranking rekordów uczących, przycisk „Kandydaci” umożliwia wyświetlenie tabeli kandydatów do weryfikacji etykiet.

### 6.4. Zapisywanie wyników

Zmodyfikowany zbiór danych można zapisać za pomocą przycisku „Zapisz”.

Aplikacja nie pozwala nadpisać pliku źródłowego ani istniejącego pliku docelowego podczas zapisywania zbioru danych.

Raport błędów oraz raport statystyk można wyeksportować za pomocą odpowiednich przycisków dostępnych w interfejsie.

### 6.5. Zmiana motywu aplikacji

Przycisk zmiany motywu znajduje się na pasku narzędzi pomiędzy przyciskami „Statystyki” i „Wyjdź”.

Symbol księżyca umożliwia przełączenie na motyw ciemny, natomiast symbol słońca umożliwia przełączenie na motyw jasny.

Zmiana motywu nie wymaga ponownego uruchomienia aplikacji. Wybrany motyw jest zapamiętywany i przywracany przy kolejnym uruchomieniu programu.

## 7. Zbiory danych

W projekcie wykorzystano dwa rzeczywiste zbiory danych pochodzące z UCI Machine Learning Repository.

### 7.1. Adult

| Parametr | Wartość |
| --- | --- |
| Plik | `datasets/adult.csv` |
| Liczba rekordów | 48 842 |
| Liczba cech wejściowych | 14 |
| Liczba cech liczbowych | 6 |
| Liczba cech kategorycznych | 8 |
| Kolumna docelowa | `income` |
| Klasy | `<=50K`, `>50K` |
| Rola | Główny zbiór badawczy |

Zbiór przygotowano przez połączenie oryginalnych plików `adult.data` oraz `adult.test` i ujednolicenie formatu etykiet oraz wartości.

Oryginalne brakujące wartości pozostawiono na potrzeby analizy jakości danych.

Źródło:

- Becker, B., Kohavi, R. (1996). Adult. UCI Machine Learning Repository.
- https://archive.ics.uci.edu/dataset/2/adult
- https://doi.org/10.24432/C5XW20
- Licencja zbioru: CC BY 4.0.

#### Reguły walidacji Adult

| Kolumna | Typ | Minimum | Maksimum |
| --- | --- | --- | --- |
| age | Liczba całkowita | 17 | 120 |
| fnlwgt | Liczba całkowita | 1 | — |
| education-num | Liczba całkowita | 1 | 16 |
| capital-gain | Liczba całkowita | 0 | — |
| capital-loss | Liczba całkowita | 0 | — |
| hours-per-week | Liczba całkowita | 1 | 168 |

Dla pozostałych kolumn należy wybrać opcję „Bez reguły”.

### 7.2. Bank Marketing

| Parametr | Wartość |
| --- | --- |
| Plik | `datasets/bank_marketing.csv` |
| Liczba rekordów | 45 211 |
| Liczba cech wejściowych | 16 |
| Liczba cech liczbowych | 7 |
| Liczba cech kategorycznych | 9 |
| Kolumna docelowa | `y` |
| Klasy | `no`, `yes` |
| Rola | Uzupełniający zbiór badawczy |

Zbiór przygotowano na podstawie oryginalnego pliku `bank-full.csv`.

Wartości `unknown` zachowano jako kategorie występujące w danych źródłowych.

Źródło:

- Moro, S., Rita, P., Cortez, P. (2014). Bank Marketing. UCI Machine Learning Repository.
- https://archive.ics.uci.edu/dataset/222/bank+marketing
- https://doi.org/10.24432/C5K306
- Licencja zbioru: CC BY 4.0.

#### Reguły walidacji Bank Marketing

| Kolumna | Typ | Minimum | Maksimum |
| --- | --- | --- | --- |
| age | Liczba całkowita | 18 | 120 |
| balance | Liczba całkowita | — | — |
| day | Liczba całkowita | 1 | 31 |
| duration | Liczba całkowita | 0 | — |
| campaign | Liczba całkowita | 1 | — |
| pdays | Liczba całkowita | -1 | — |
| previous | Liczba całkowita | 0 | — |

Dla pozostałych kolumn należy wybrać opcję „Bez reguły”.

Wartość „—” oznacza brak ograniczenia zakresu.

### 7.3. Ponowne przygotowanie zbiorów

W przypadku braku przygotowanych plików CSV można odtworzyć je na podstawie oficjalnych archiwów pobranych z UCI Machine Learning Repository.

Polecenia należy wykonać z katalogu `ProjektDyplomowyAplikacja`.

Przykład dla archiwów znajdujących się w katalogu Downloads:

```powershell
.\.venv\Scripts\python.exe -B prepare_adult.py "$HOME\Downloads\adult.zip"

.\.venv\Scripts\python.exe -B prepare_bank_marketing.py "$HOME\Downloads\bank+marketing.zip"
```

Skrypty przygotowują pliki w katalogu `datasets/` i nie nadpisują istniejących plików docelowych.

Przygotowane zbiory CSV stanowią dane bazowe projektu. Nie należy utożsamiać ich z oczyszczonymi zbiorami referencyjnymi przeznaczonymi do właściwych eksperymentów badawczych.

## 8. Architektura projektu

Aplikacja posiada strukturę modułową, oddzielającą interfejs użytkownika, zarządzanie danymi, logikę analizy oraz mechanizmy uczenia maszynowego.

```text
ProjektDyp/
├── ProjektDyplomowyAplikacja/
│   ├── assets/
│   ├── data/
│   ├── datasets/
│   ├── gui/
│   ├── ml/
│   ├── test_fixtures/
│   ├── tests/
│   ├── utils/
│   ├── analysis_service.py
│   ├── generate_active_learning_test_data.py
│   ├── main.py
│   ├── prepare_adult.py
│   ├── prepare_bank_marketing.py
│   └── requirements.txt
├── .gitignore
└── README.md
```

| Element | Odpowiedzialność |
| --- | --- |
| `assets/` | Zasoby graficzne aplikacji |
| `data/` | Wczytywanie, walidacja, korekta i zapis danych |
| `datasets/` | Zbiory badawcze i testowe |
| `gui/` | Interfejs użytkownika oraz wątek roboczy |
| `ml/` | Przygotowanie danych, klasyfikacja i Active Learning |
| `test_fixtures/` | Dane referencyjne wykorzystywane w testach |
| `tests/` | Skrypty testowe |
| `utils/` | Funkcje pomocnicze i eksport raportów |
| `analysis_service.py` | Koordynacja procesu analizy |
| `main.py` | Punkt wejścia aplikacji |
| `prepare_adult.py` | Przygotowanie zbioru Adult |
| `prepare_bank_marketing.py` | Przygotowanie zbioru Bank Marketing |
| `requirements.txt` | Lista zależności projektu |

## 9. Testowanie aplikacji

W ramach implementacji projektu przeprowadzono testy modułów, testy integracyjne, testy regresyjne, testy wydajności oraz testy obsługi sytuacji wyjątkowych.

Dostępne skrypty testowe:

| Plik | Zakres testowania |
| --- | --- |
| test_preprocessor.py | Przygotowanie danych |
| test_pipeline.py | Transformacja cech |
| test_models.py | Modele klasyfikacyjne |
| test_evaluator.py | Metryki klasyfikacyjne |
| test_active_learning.py | Predykcje OOF |
| test_query_strategies.py | Strategie wyboru kandydatów |
| test_query_selector.py | Ranking i budżet weryfikacji |
| test_active_learning_session.py | Zarządzanie sesją Active Learning |
| test_label_review.py | Weryfikacja etykiet |
| test_active_learning_cycle.py | Pełny cykl aktywnego uczenia |

Testy należy uruchamiać z katalogu `ProjektDyplomowyAplikacja`.

Przykład uruchomienia pojedynczego testu:

```powershell
$env:PYTHONPATH = (Get-Location).Path

.\.venv\Scripts\python.exe -X utf8 -B tests\test_models.py
```

Uruchomienie wszystkich dziesięciu skryptów testowych:

```powershell
$previousPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = (Get-Location).Path

try {
    foreach ($test in Get-ChildItem tests -Filter "test_*.py" | Sort-Object Name) {
        Write-Host "TEST: $($test.Name)"

        .\.venv\Scripts\python.exe -X utf8 -B $test.FullName

        if ($LASTEXITCODE -ne 0) {
            throw "Test failed: $($test.Name)"
        }
    }

    Write-Host "ALL REGRESSION TESTS PASSED"
}
finally {
    $env:PYTHONPATH = $previousPythonPath
}
```

## 10. Ograniczenia aplikacji

- Moduł klasyfikacji i Active Learning obsługuje klasyfikację binarną.
- Active Learning jest dostępny dla Random Forest oraz Logistic Regression.
- Isolation Forest wykorzystuje dostępne cechy liczbowe.
- Wskazanie potencjalnego błędu lub anomalii nie stanowi jednoznacznego potwierdzenia niepoprawności danych.
- Korekta etykiet wymaga decyzji użytkownika.
- Historia zgłoszeń i weryfikacji przechowywana jest w pamięci aplikacji.
- Ponowne wczytanie zbioru rozpoczyna nową sesję analizy.
- Czas wykonywania obliczeń zależy od rozmiaru danych, wybranego modelu i konfiguracji sprzętowej.

## 11. Etapy rozwoju projektu

| Wersja | Zakres |
| --- | --- |
| V0.1 | GUI Cleanup & Redesign |
| V0.2 | Data Management |
| V0.3 | Data Validation |
| V0.4 | Data Correction |
| V0.5 | Machine Learning |
| V0.6 | Active Learning |
| V0.7 | System Integration |
| V0.8 | Experiments & Evaluation |
| V1.0 | Final Release |

Wersje V0.8 oraz V1.0 stanowią kolejne planowane etapy rozwoju projektu.

## 12. Przeznaczenie projektu

Aplikacja została opracowana na potrzeby pracy inżynierskiej dotyczącej jakości danych uczących oraz zastosowania metod aktywnego uczenia maszynowego w procesie wykrywania i korygowania błędów.

Projekt ma charakter badawczo-edukacyjny.

