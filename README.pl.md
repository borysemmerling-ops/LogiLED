# LogiLED v1.0.1

[English](README.md) · [Pobierz v1.0.1](https://github.com/borysemmerling-ops/LogiLED/releases/tag/v1.0.1) · [Licencja MIT](LICENSE)

LogiLED pozwala włączyć na stałe małą diodę pod rolką myszy **Logitech G PRO X SUPERLIGHT 2 SE**. Możesz wybrać kolor piątego gniazda i nadal grać na 800 DPI. Program działa w tle.

## Wybierz jeden plik

| Jak korzystasz z myszy? | Plik | Ustawienia |
| --- | --- | --- |
| Z włączonym G HUB-em | [LogiLED-GHUB.pyw](LogiLED-GHUB.pyw) | Zostaw G HUB włączony i wyłącz tryb pamięci wewnętrznej myszy. LogiLED poczeka, aż G HUB przejmie sterowanie. |
| Bez G HUB-a | [LogiLED-Tray.pyw](LogiLED-Tray.pyw) | Zamknij G HUB z zasobnika obok zegara. W razie potrzeby zezwól na tymczasowe przełączenie na tryb komputera. |

## Pierwsze uruchomienie

1. Rozpakuj **LogiLED-v1.0.1.zip** do stałego folderu. Potrzebujesz Windows i [Pythona 3.10 lub nowszego](https://www.python.org/downloads/windows/) z Tkinterem. Nie musisz instalować dodatkowych bibliotek.
2. Wybudź mysz i kliknij dwukrotnie wybrany plik. Jeśli się nie otwiera, w terminalu w tym folderze wpisz `py -3 LogiLED-GHUB.pyw` lub `py -3 LogiLED-Tray.pyw`.
3. Kliknij **Test 1–5**, żeby zobaczyć każdy kolor przez dwie sekundy. Sprawdź czułość i działanie przycisków.
4. Aby uzyskać stałe różowofioletowe światło, wybierz **5 Fuchsia → Solid**, ustaw **Turn off after** na **Never** i kliknij **Turn on**. W aktywnym oknie **Esc** zatrzymuje świecenie.

### Gdy dioda gaśnie przy włączonym G HUB-ie

Licznik **ACK** pokazuje, kiedy mysz ostatnio potwierdziła komendę. Program nie wykrywa bezpośrednio, czy dioda świeci. Gdy licznik rośnie, a dioda jest ciemna, kliknij raz **Relight** w trybie **Solid**. Jeśli program czeka na połączenie, porusz myszą i sprawdź, czy steruje nią G HUB.

## Aktualizacja lub zmiana wersji

1. Kliknij prawym przyciskiem ikonę obok zegara i wybierz **Quit LogiLED** lub **Zakończ LogiLED** w wersji 4.0. Krzyżyk tylko chowa panel.
2. Podmień używany plik w tym samym folderze, żeby zachować wpis Autostartu, lub uruchom drugi plik, żeby zmienić wersję. Wariant G HUB przy pierwszym uruchomieniu wczyta ustawienia z wersji testowej lub samodzielnej.
3. Po zmianie pliku lub folderu włącz światło i kliknij **Update startup**, jeśli chcesz przenieść dotychczasowy Autostart.

## Kolory i działanie w tle

Panel jest po angielsku. Poniżej znajdziesz nazwy najważniejszych opcji.

| Opcja | Działanie |
| --- | --- |
| Allow temporary host mode | Pozwala komputerowi tymczasowo sterować myszą w wersji samodzielnej |
| Solid / Cycle / Shuffle | Jeden kolor, kolory po kolei lub losowo |
| Blink / Two colors | Miganie lub dwa kolory na zmianę |
| Interval / Second / Turn off after | Odstęp między zmianami, drugi kolor i czas wyłączenia |
| Turn on / Stop | Włączenie i zatrzymanie światła |

Mysz udostępnia pięć gniazd. Na ekranie odpowiadają im biel, pomarańcz, zieleń, żółć i fuksja. Odcień diody może się różnić od podglądu. Możesz wybrać stałe światło, kolejne lub losowe kolory, miganie albo dwa kolory na zmianę. Ustawisz też tempo i czas wyłączenia. Dowolny odcień RGB i regulacja jasności są niedostępne.

- **Hide** lub **×** ukrywa panel. Kliknij fioletową ikonę obok zegara, aby go przywrócić. Ikona może być pod strzałką.
- Prawym przyciskiem myszy otworzysz menu ikony. Możesz tam zatrzymać światło lub zakończyć program.
- Po udanym połączeniu kliknij **Enable startup**, aby uruchamiać oświetlenie po zalogowaniu. **Update startup** podmienia rozpoznany wpis wcześniejszej wersji po potwierdzeniu. Pozostaw plik w tym samym folderze.
- **Quit** gasi diodę i zamyka program. Wersja samodzielna próbuje też przywrócić poprzedni tryb myszy.

## Co sprawdziliśmy

Na odbiorniku LIGHTSPEED `046D:C547` dioda piątego gniazda zaświeciła się podczas testu trwającego 12 sekund. Mysz przyjęła komendy włączenia i wyłączenia. Wróciła do trybu pamięci wewnętrznej i zgłosiła 800 × 800 DPI przed testem i po nim. Po kablu `046D:C09B` potwierdziliśmy rozpoznawanie myszy i odczyt funkcji. Pełne działanie oświetlenia po kablu wymaga dalszych testów.

Program sprawdza model, wersję HID++ i układ funkcji. Wysyła [polecenie wyświetlania poziomu DPI](https://openlogi.org/hidpp/features/x2202-extended-adjustable-dpi) i przy stałym świetle ponawia je co 3 sekundy w wariancie G HUB lub co 10 sekund w wersji samodzielnej. Nie ustawia DPI ani nie zapisuje profili w pamięci myszy. Podświetlenie i regularne odpytywanie mogą skrócić czas pracy na baterii.

**Tryb komputera może tymczasowo zmienić działanie przycisków.** Wersja samodzielna zatrzymuje się po zmianie DPI. Wariant G HUB ponawia połączenie po zmianie DPI między odświeżeniami i zatrzymuje się po zmianie DPI w trakcie komendy LED. Krótki test bezczynności na jednej myszy wypadł pomyślnie. Dłuższe sesje wymagają dalszych testów. Jeśli mysz zachowuje się inaczej, kliknij **Stop**, zakończ program, wyłącz i włącz mysz oraz sprawdź profil. Odłączenie urządzenia lub wymuszenie zamknięcia może przerwać przywracanie trybu.

## Dane i usuwanie programu

LogiLED działa lokalnie i nie wysyła danych do sieci. Ustawienia zapisuje w folderze `%LOCALAPPDATA%\LogiLED` w pliku `ghub.json` lub `paleta.json` (wersja samodzielna). Opcjonalny Autostart używa wpisu `LogiLED-Superlight2SE` w `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` na Twoim koncie.

Aby usunąć program, wybierz **Disable startup**, jeśli jest aktywny, a potem **Quit**. Usuń plik programu i ewentualnie plik ustawień.

Błędy możesz zgłaszać w zakładce **Issues**. Podaj model, typ połączenia, wersję Windows i Pythona oraz komunikat błędu. Usuń numery seryjne i prywatne ścieżki z raportu.

LogiLED to niezależny projekt społecznościowy. Logitech nie jest jego sponsorem.
