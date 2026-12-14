# Analiza i wykrywanie błędów w zbiorach danych uczących z wykorzystaniem metod aktywnego uczenia maszynowego

## 1. Informacje o projekcie

Projekt stanowi część pracy inżynierskiej poświęconej analizie jakości zbiorów danych wykorzystywanych w procesie uczenia maszynowego.

Celem projektu jest opracowanie aplikacji umożliwiającej wykrywanie, analizowanie oraz korygowanie błędów występujących w zbiorach danych uczących z wykorzystaniem walidacji regułowej, metod wykrywania anomalii oraz strategii aktywnego uczenia maszynowego (Active Learning).

Aplikacja posiada graficzny interfejs użytkownika, który umożliwia przeprowadzenie procesu analizy danych bez konieczności bezpośredniej ingerencji w kod źródłowy.

Projekt obejmuje również niezależny moduł badawczy przeznaczony do przygotowywania referencyjnych zbiorów danych oraz generowania kontrolowanych błędów na potrzeby eksperymentów.

**Nazwa aplikacji:** System Walidacji Danych

**Wersja projektu:** V0.8 – Experiments & Evaluation (w trakcie realizacji)

**Aktualny stan:** zakończono przygotowanie danych badawczych, implementację generatora błędów oraz jego szczegółowe testowanie.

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

W klasyfikacji binarnej strategie Least confidence, Margin sampling oraz Entropy sampling prowadzą do równoważnego rankingu niepewności predykcji. W planowanych eksperymentach badawczych będą traktowane jako jedna grupa strategii opartych na niepewności predykcji.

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

### 2.9. Przygotowanie danych eksperymentalnych

Niezależny moduł badawczy umożliwia:

- przygotowanie referencyjnych zbiorów danych;
- usuwanie brakujących wartości, duplikatów i rekordów o sprzecznych etykietach podczas przygotowania danych referencyjnych;
- tworzenie stałych, stratyfikowanych podziałów danych;
- zachowanie identyfikatorów rekordów źródłowych i referencyjnych;
- generowanie kontrolowanych błędów wartości;
- generowanie syntetycznych anomalii;
- generowanie błędnych etykiet klas;
- konfigurowanie scenariuszy eksperymentalnych;
- odtwarzanie wyników generowania przy wykorzystaniu ustalonych ziaren losowości;
- tworzenie rejestru celowo wprowadzonych błędów (Ground Truth);
- kontrolowanie integralności danych za pomocą sum kontrolnych SHA256.

Moduł badawczy działa niezależnie od graficznego interfejsu użytkownika i nie modyfikuje oryginalnych plików danych podczas generowania błędów.

## 3. Zastosowane technologie

| Technologia | Zastosowanie |
| --- | --- |
| Python | Główny język programowania |
| PyQt6 | Graficzny interfejs użytkownika i wielowątkowość |
| pandas | Przetwarzanie i zarządzanie danymi tabelarycznymi |
| NumPy | Obliczenia numeryczne i kontrolowane generowanie błędów |
| scikit-learn | Algorytmy uczenia maszynowego i ocena klasyfikacji |
| Pillow | Narzędzie pomocnicze do generowania ikony aplikacji |
| Git | Kontrola wersji projektu |
| GitHub | Przechowywanie repozytorium projektu |

## 4. Wymagania środowiskowe

Środowisko wykorzystane podczas implementacji i testowania:

- System operacyjny: Windows.
- Python 3.11.9.
- PyQt6 6.10.2.
- pandas 2.3.3.
- NumPy 2.4.0.
- scikit-learn 1.8.0.
- Pillow 12.1.0.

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

### 7.4. Referencyjne zbiory badawcze

Na potrzeby kontrolowanych eksperymentów przygotowano referencyjne wersje zbiorów Adult oraz Bank Marketing.

Zbiory referencyjne przechowywane są w katalogu `experiments/reference_data/`, niezależnie od danych bazowych.

#### Adult

Przygotowanie zbioru referencyjnego obejmowało usunięcie rekordów zawierających brakujące wartości, dodatkowych kopii rekordów oraz rekordów posiadających identyczne cechy wejściowe i sprzeczne etykiety klas.

| Parametr | Liczba rekordów |
| --- | ---: |
| Zbiór bazowy | 48 842 |
| Usunięte rekordy z brakującymi wartościami | 3 620 |
| Usunięte dodatkowe kopie rekordów | 47 |
| Usunięte rekordy ze sprzecznymi etykietami | 10 |
| Łącznie usunięte rekordy | 3 677 |
| Zbiór referencyjny | 45 165 |

#### Bank Marketing

Zbiór Bank Marketing poddano kontroli brakujących wartości, duplikatów, zgodności z regułami walidacji oraz poprawności struktury etykiet klas.

Wszystkie rekordy spełniły przyjęte kryteria przygotowania zbioru referencyjnego.

| Parametr | Liczba rekordów |
| --- | ---: |
| Zbiór bazowy | 45 211 |
| Usunięte rekordy | 0 |
| Zbiór referencyjny | 45 211 |

Wartości `unknown` zachowano jako kategorie danych, zgodnie z przyjętą metodyką.

#### Dokumentacja przygotowania zbiorów referencyjnych

| Plik | Przeznaczenie |
| --- | --- |
| `adult_clean.csv` | Referencyjny zbiór Adult |
| `adult_reference_audit.csv` | Rejestr przygotowania zbioru Adult |
| `adult_reference_summary.json` | Podsumowanie przygotowania zbioru Adult |
| `bank_marketing_clean.csv` | Referencyjny zbiór Bank Marketing |
| `bank_marketing_reference_audit.csv` | Rejestr przygotowania zbioru Bank Marketing |
| `bank_marketing_reference_summary.json` | Podsumowanie przygotowania zbioru Bank Marketing |

Rejestry przygotowania danych umożliwiają identyfikację pochodzenia rekordów oraz odtworzenie decyzji podjętych podczas przygotowywania zbiorów referencyjnych.

Dane referencyjne stanowią punkt odniesienia dla kontrolowanych eksperymentów. Nie oznacza to niezależnego potwierdzenia rzeczywistej poprawności wszystkich pierwotnych etykiet klas.

### 7.5. Stałe podziały danych

Zbiory referencyjne podzielono metodą stratyfikowaną na zbiór uczący i testowy w proporcji około 70:30.

Parametry podziału:

- udział zbioru testowego: 30%;
- ziarno losowości: 42;
- stratyfikacja względem etykiet klas.

| Zbiór | Referencyjny | Uczący | Testowy |
| --- | ---: | ---: | ---: |
| Adult | 45 165 | 31 615 | 13 550 |
| Bank Marketing | 45 211 | 31 647 | 13 564 |

#### Rozkład klas

| Zbiór | Klasa | Uczący | Testowy |
| --- | --- | ---: | ---: |
| Adult | `<=50K` | 23 777 | 10 191 |
| Adult | `>50K` | 7 838 | 3 359 |
| Bank Marketing | `no` | 27 945 | 11 977 |
| Bank Marketing | `yes` | 3 702 | 1 587 |

Podziały zapisano w katalogach:

- `experiments/splits/adult/`;
- `experiments/splits/bank_marketing/`.

Każdy katalog zawiera:

| Plik | Przeznaczenie |
| --- | --- |
| `train.csv` | Referencyjny zbiór uczący |
| `test.csv` | Referencyjny zbiór testowy |
| `split_audit.csv` | Rejestr identyfikatorów rekordów |
| `split_summary.json` | Podsumowanie podziału danych |

Podczas przygotowania podziałów zweryfikowano rozłączność rekordów uczących i testowych oraz brak identycznych wektorów cech pomiędzy podzbiorami referencyjnymi.

Generator błędów modyfikuje wyłącznie kopie zbiorów uczących. Zbiory testowe pozostają niezmienione i będą wykorzystywane do oceny jakości klasyfikacji w planowanych eksperymentach.

Stałe podziały umożliwią porównywanie wyników uzyskanych dla różnych mechanizmów generowania błędów oraz strategii aktywnego uczenia.

Integralność przygotowanych plików kontrolowana jest za pomocą sum kontrolnych SHA256.

### 7.6. Generator kontrolowanych błędów

Generator błędów został zaimplementowany w module `experiments/error_generator.py`.

Parametry eksperymentalne przechowywane są w pliku `experiments/config.py`.

Generator tworzy kopie referencyjnych zbiorów uczących zawierające celowo wprowadzone błędy o znanej lokalizacji, rodzaju oraz liczebności.

#### Scenariusze eksperymentu P1

| Scenariusz | Mechanizm | Intensywność |
| --- | --- | --- |
| Clean | Zbiór bez celowo wprowadzonych błędów | 0% |
| Missing Values | Wprowadzenie brakujących wartości | 5% komórek cech wejściowych |
| Duplicates | Dodanie kopii istniejących rekordów | 2% początkowej liczby rekordów |
| Out of Range | Przekroczenie zakresów walidacji | 1,5% rekordów |
| Invalid Type | Wprowadzenie niepoprawnych typów danych | 1,5% rekordów |
| Synthetic Anomalies | Wprowadzenie nietypowych wartości | 1% rekordów |

Poszczególne rodzaje błędów generowane są w osobnych scenariuszach.

Brakujące wartości reprezentowane są symbolem `?`, natomiast błędy typów danych wprowadzane są przez zastąpienie wybranych wartości liczbowych wartością `abc`.

Syntetyczne anomalie generowane są przez wprowadzenie wartości 120 w kolumnie `age`. Wartość ta mieści się w dopuszczalnym zakresie walidacji, ale jest nietypowa względem rozkładu danych.

Wykrywanie syntetycznych anomalii nie jest utożsamiane z wykrywaniem naruszeń reguł walidacji.

Generator zabezpiecza przed powstawaniem niezamierzonych duplikatów wektorów cech wewnątrz zbioru uczącego, z wyjątkiem scenariusza przeznaczonego do celowego generowania duplikatów.

#### Liczebności generowanych błędów P1

| Scenariusz | Adult | Bank Marketing |
| --- | ---: | ---: |
| Clean | 0 | 0 |
| Missing Values | 22 131 | 25 318 |
| Duplicates | 632 | 633 |
| Out of Range | 474 | 475 |
| Invalid Type | 474 | 475 |
| Synthetic Anomalies | 316 | 316 |

W przypadku brakujących wartości liczebność oznacza liczbę zmodyfikowanych komórek. W pozostałych scenariuszach odpowiada liczbie zmodyfikowanych lub dodatkowo utworzonych rekordów.

#### Scenariusze eksperymentów P2 i P3

Generator obsługuje dwa mechanizmy wprowadzania błędnych etykiet klas:

| Mechanizm | Opis |
| --- | --- |
| Random Label Noise | Losowa zmiana etykiet z jednakowym prawdopodobieństwem wyboru rekordów |
| Class-dependent Label Noise | Zmiana etykiet z około dwukrotnie większym prawdopodobieństwem dla klasy mniejszościowej |

Dostępne poziomy szumu etykiet:

- 5%;
- 10%;
- 20%.

| Poziom szumu | Adult | Bank Marketing |
| --- | ---: | ---: |
| 5% | 1 581 | 1 582 |
| 10% | 3 162 | 3 165 |
| 20% | 6 323 | 6 329 |

Zmianie podlegają wyłącznie etykiety klas. Cechy wejściowe, liczba rekordów oraz identyfikatory pozostają niezmienione.

W obu mechanizmach rekordy wybierane są bez zwracania. W przypadku szumu zależnego od klasy całkowita liczba błędnych etykiet pozostaje zgodna z przyjętą intensywnością.

Liczebności błędów wyznaczane są z wykorzystaniem zaokrąglania metodą ROUND_HALF_UP.

#### Powtarzalność generowania

Na potrzeby eksperymentów przyjęto następujące ziarna losowości:

- 42;
- 43;
- 44;
- 45;
- 46.

Identyczna konfiguracja i ziarno losowości umożliwiają odtworzenie identycznych danych oraz rejestrów Ground Truth w tym samym środowisku programistycznym.

#### Rejestr Ground Truth

Każda celowo wprowadzona modyfikacja zapisywana jest w rejestrze Ground Truth.

| Pole | Znaczenie |
| --- | --- |
| `error_id` | Identyfikator błędu |
| `error_type` | Rodzaj wprowadzonego błędu |
| `row` | Numer rekordu w wygenerowanym zbiorze |
| `reference_row` | Identyfikator rekordu referencyjnego |
| `source_row` | Identyfikator rekordu źródłowego |
| `column` | Zmodyfikowana kolumna |
| `old_value` | Wartość przed modyfikacją |
| `new_value` | Wartość po modyfikacji |

Numery rekordów zapisywane w rejestrze rozpoczynają się od 1.

W przypadku celowo utworzonych duplikatów rejestr wskazuje pochodzenie skopiowanego rekordu.

Ground Truth będzie wykorzystywany do oceny skuteczności wykrywania celowo wprowadzonych błędów oraz weryfikacji poprawności przeprowadzanych eksperymentów.

### 7.7. Uruchomienie generatora błędów

Generator dostępny jest z poziomu kodu Python i działa niezależnie od graficznego interfejsu użytkownika.

Polecenia należy wykonywać w terminalu PowerShell z katalogu `ProjektDyplomowyAplikacja`, po zainstalowaniu zależności zgodnie z sekcją 5.

Do działania generatora wymagane są przygotowane pliki znajdujące się w katalogu `experiments/splits/`. Pliki muszą zachowywać zgodność z zatwierdzonymi sumami kontrolnymi.

#### Generowanie błędów wartości

Przykład wygenerowania błędów zakresu wartości w zbiorze Adult:

```powershell
@'
from experiments.error_generator import generate_p1

result = generate_p1(
    dataset="adult",
    scenario="out_of_range",
    seed=42
)

print("Records:", len(result.dataframe))
print("Injected errors:", len(result.ground_truth))
print(result.ground_truth.head())
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
```

Oczekiwany wynik:

- liczba rekordów: 31 615;
- liczba wprowadzonych błędów: 474.

Dostępne identyfikatory zbiorów:

- `adult`;
- `bank`.

Dostępne identyfikatory scenariuszy:

- `clean`;
- `missing_values`;
- `duplicates`;
- `out_of_range`;
- `invalid_type`;
- `synthetic_anomalies`.

#### Generowanie błędnych etykiet klas

Przykład wygenerowania losowego szumu etykiet o intensywności 10%:

```powershell
@'
from experiments.error_generator import generate_label_noise

result = generate_label_noise(
    dataset="adult",
    noise_type="random_label_noise",
    rate=0.10,
    seed=42
)

print("Records:", len(result.dataframe))
print("Changed labels:", len(result.ground_truth))
print(result.ground_truth.head())
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
```

Oczekiwany wynik:

- liczba rekordów: 31 615;
- liczba zmienionych etykiet: 3 162.

Dostępne mechanizmy:

- `random_label_noise`;
- `class_dependent_label_noise`.

Dostępne intensywności szumu:

- `0.05`;
- `0.10`;
- `0.20`.

Obie funkcje zwracają obiekt zawierający dwa elementy:

| Element | Przeznaczenie |
| --- | --- |
| `dataframe` | Wygenerowany zbiór danych |
| `ground_truth` | Rejestr celowo wprowadzonych błędów |

Wygenerowane dane przechowywane są w pamięci. Generator nie zapisuje ich automatycznie na dysku i nie nadpisuje plików źródłowych, referencyjnych ani przygotowanych podziałów danych.

Pełna automatyzacja eksperymentów badawczych stanowi kolejny etap rozwoju projektu.

## 8. Architektura projektu

Aplikacja posiada strukturę modułową, oddzielającą interfejs użytkownika, zarządzanie danymi, logikę analizy oraz mechanizmy uczenia maszynowego.

Moduł badawczy został wydzielony do niezależnego katalogu `experiments/`.

```text
ProjektDyp/
├── ProjektDyplomowyAplikacja/
│   ├── assets/
│   ├── data/
│   ├── datasets/
│   ├── experiments/
│   │   ├── reference_data/
│   │   ├── splits/
│   │   │   ├── adult/
│   │   │   └── bank_marketing/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── error_generator.py
│   │   ├── prepare_reference.py
│   │   └── prepare_splits.py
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
| `experiments/` | Przygotowanie danych eksperymentalnych i generowanie kontrolowanych błędów |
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

### 8.1. Struktura modułu badawczego

| Element | Odpowiedzialność |
| --- | --- |
| `__init__.py` | Inicjalizacja pakietu Python |
| `config.py` | Wspólna konfiguracja eksperymentów |
| `prepare_reference.py` | Przygotowanie referencyjnych zbiorów danych |
| `prepare_splits.py` | Przygotowanie stałych podziałów danych |
| `error_generator.py` | Generowanie kontrolowanych błędów i rejestrów Ground Truth |
| `reference_data/` | Zbiory referencyjne i dokumentacja ich przygotowania |
| `splits/` | Stałe zbiory uczące, testowe oraz rejestry podziałów |

Wydzielenie modułu badawczego umożliwia dalsze rozwijanie eksperymentów bez konieczności bezpośredniej ingerencji w interfejs graficzny aplikacji.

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

### 9.1. Testowanie generatora błędów

Generator kontrolowanych błędów poddano podstawowym testom uruchomieniowym oraz szczegółowym testom poprawności działania.

| Grupa testów | Wynik końcowy |
| --- | ---: |
| Podstawowe testy uruchomieniowe | 24/24 |
| Weryfikacja Ground Truth dla P1 | 52/52 |
| Integracja generatora P1 z walidatorem | 52/52 |
| Weryfikacja Ground Truth i rozkładu szumu P2/P3 | 60/60 |
| Powtarzalność i wpływ ziaren losowości | 136/136 |
| Przypadki brzegowe | 35/35 |
| Globalna kontrola integralności danych | 21/21 |
| **Łącznie** | **380/380** |

Przeprowadzone testy potwierdziły:

- zgodność liczebności generowanych błędów z przyjętą konfiguracją;
- zgodność rejestru Ground Truth z rzeczywistymi modyfikacjami danych;
- współpracę generatora z mechanizmem walidacji regułowej;
- poprawny rozkład szumu zależnego od klasy;
- zachowanie niezmienności cech wejściowych podczas generowania błędnych etykiet;
- powtarzalność generowania przy wykorzystaniu identycznych ziaren losowości;
- zróżnicowanie zestawów modyfikacji dla różnych ziaren losowości;
- obsługę testowanych niepoprawnych parametrów;
- zachowanie integralności plików danych.

Podczas testów integracyjnych potwierdzono wykrywanie wszystkich celowo wprowadzonych brakujących wartości, dodatkowych kopii rekordów, przekroczeń zakresów oraz niepoprawnych typów danych przez walidator regułowy.

Syntetyczne anomalie nie powodowały zgłoszeń błędów regułowych, co jest zgodne z przyjętą definicją tego scenariusza.

Wyniki przedstawiają końcowy stan testowania po rozwiązaniu problemu rozpoznawania polskich znaków w skrypcie testowym. Poprawka nie wymagała modyfikacji generatora ani walidatora aplikacji.

Szczegółowe testy generatora wykonywano za pomocą skryptów uruchamianych bezpośrednio w terminalu. Nie stanowią one obecnie dodatkowych plików testowych w katalogu `tests/`.

Podana liczba oznacza sumę zaliczonych konfiguracji i kontroli w poszczególnych grupach testów, a nie liczbę niezależnych automatycznych testów jednostkowych.

### 9.2. Kontrola integralności danych eksperymentalnych

Kontrolę integralności przeprowadzono na podstawie zatwierdzonych sum kontrolnych SHA256 oraz porównania stanu plików przed generowaniem błędów i po jego zakończeniu.

| Grupa plików | Liczba sprawdzonych plików |
| --- | ---: |
| Dane bazowe | 2 |
| Dane referencyjne i dokumentacja przygotowania | 6 |
| Stałe podziały danych i dokumentacja podziałów | 8 |
| **Łącznie** | **16** |

Wszystkie sprawdzane pliki zachowały niezmienioną zawartość.

Testy generatora stanowią techniczną weryfikację poprawności przygotowania scenariuszy badawczych. Nie są wynikami właściwych eksperymentów ani oceną skuteczności strategii aktywnego uczenia maszynowego.

## 10. Ograniczenia aplikacji

- Moduł klasyfikacji i Active Learning obsługuje klasyfikację binarną.
- Active Learning jest dostępny dla Random Forest oraz Logistic Regression.
- Isolation Forest wykorzystuje dostępne cechy liczbowe.
- Wskazanie potencjalnego błędu lub anomalii nie stanowi jednoznacznego potwierdzenia niepoprawności danych.
- Korekta etykiet wymaga decyzji użytkownika.
- Historia zgłoszeń i weryfikacji przechowywana jest w pamięci aplikacji.
- Ponowne wczytanie zbioru rozpoczyna nową sesję analizy.
- Czas wykonywania obliczeń zależy od rozmiaru danych, wybranego modelu i konfiguracji sprzętowej.
- Generator kontrolowanych błędów działa niezależnie od graficznego interfejsu użytkownika.
- Syntetycznie wprowadzane błędy nie odwzorowują wszystkich możliwych błędów występujących w rzeczywistych danych.
- Zbiory referencyjne nie gwarantują rzeczywistej poprawności wszystkich pierwotnych etykiet klas.
- Powtarzalność generatora potwierdzono w określonym środowisku programistycznym.
- Stały podział danych umożliwia porównywanie scenariuszy, ale nie uwzględnia zmienności wynikającej z różnych podziałów uczących i testowych.
- Zbiór Bank Marketing zawiera cechę `duration`, dostępną po zakończeniu rozmowy telefonicznej. Należy uwzględnić to ograniczenie przy interpretowaniu przyszłych wyników klasyfikacji w kontekście przewidywania wyniku rozmowy przed jej rozpoczęciem.
- Automatyczna symulacja weryfikacji etykiet, porównanie z metodą Confident Learning (Cleanlab) oraz pełna automatyzacja eksperymentów badawczych stanowią kolejne etapy realizacji projektu.

## 11. Etapy rozwoju projektu

| Wersja | Zakres | Status |
| --- | --- | --- |
| V0.1 | GUI Cleanup & Redesign | Zakończono |
| V0.2 | Data Management | Zakończono |
| V0.3 | Data Validation | Zakończono |
| V0.4 | Data Correction | Zakończono |
| V0.5 | Machine Learning | Zakończono |
| V0.6 | Active Learning | Zakończono |
| V0.7 | System Integration | Zakończono |
| V0.8 | Experiments & Evaluation | W trakcie realizacji |
| V1.0 | Final Release | Planowany |

### 11.1. Aktualny stan realizacji V0.8

| Etap | Zakres | Status |
| ---: | --- | --- |
| 1 | Ustalenie metodyki eksperymentów | Zakończono |
| 2 | Przygotowanie referencyjnego zbioru Adult | Zakończono |
| 3 | Przygotowanie referencyjnego zbioru Bank Marketing | Zakończono |
| 4 | Przygotowanie stałych podziałów danych | Zakończono |
| 5 | Implementacja generatora błędów | Zakończono |
| 6 | Szczegółowe testowanie generatora błędów | Zakończono |
| 7 | Implementacja Oracle | Planowany |
| 8 | Implementacja eksperymentu P1 | Planowany |
| 9 | Implementacja eksperymentu P2 | Planowany |
| 10 | Implementacja eksperymentu P3 | Planowany |
| 11 | Eksperymenty pilotażowe | Planowany |
| 12 | Przeprowadzenie właściwych eksperymentów | Planowany |
| 13 | Analiza i wizualizacja wyników | Planowany |
| 14 | Dokumentacja i testy końcowe | Planowany |

Aktualna wersja projektu obejmuje działającą aplikację desktopową, przygotowane dane badawcze, stałe podziały danych oraz przetestowany generator kontrolowanych błędów.

### 11.2. Planowane eksperymenty badawcze

| Eksperyment | Zakres |
| --- | --- |
| P1 | Ocena skuteczności walidacji regułowej i wykrywania anomalii w kontrolowanych scenariuszach błędów |
| P2 | Porównanie strategii wyboru rekordów przeznaczonych do weryfikacji błędnych etykiet |
| P3 | Ocena wpływu korekty błędnych etykiet na jakość klasyfikacji |

W ramach eksperymentu P2 planowane jest porównanie następujących metod:

- losowy wybór rekordów;
- niepewność predykcji;
- niska wartość Self-confidence;
- Confident Learning (Cleanlab) jako metoda odniesienia.

W ramach eksperymentu P3 planowana jest ocena jakości klasyfikacji przed korektą etykiet oraz po kolejnych etapach ich weryfikacji.

Właściwe wyniki eksperymentów zostaną opracowane w dalszej części realizacji projektu.

## 12. Przeznaczenie projektu

Aplikacja została opracowana na potrzeby pracy inżynierskiej dotyczącej jakości danych uczących oraz zastosowania metod aktywnego uczenia maszynowego w procesie wykrywania i korygowania błędów.

Projekt ma charakter badawczo-edukacyjny.
