# LogiLED v1.0.0

[English](README.md) · [Pobierz v1.0.0](https://github.com/borysemmerling-ops/LogiLED/releases/tag/v1.0.0) · [Licencja MIT](LICENSE)

LogiLED pozwala włączyć na stałe małą diodę pod rolką myszy **Logitech G PRO X SUPERLIGHT 2 SE**. Możesz wybrać kolor piątego gniazda i nadal grać na 800 DPI. Program działa w tle bez G HUB-a.

## Pierwsze uruchomienie

1. Pobierz plik ZIP ze strony wydania. Rozpakuj archiwum do folderu, który zostawisz na komputerze. Do działania wystarczy plik [LogiLED-Tray.pyw](LogiLED-Tray.pyw).
2. Potrzebujesz Windows i [Pythona 3.10 lub nowszego](https://www.python.org/downloads/windows/) z Tkinterem. Nie trzeba instalować dodatkowych bibliotek.
3. Zamknij G HUB z zasobnika obok zegara i wyłącz inne programy konfigurujące mysz. Porusz myszą, żeby ją wybudzić.
4. Kliknij dwukrotnie plik programu. Jeśli się nie otwiera, uruchom terminal w jego folderze i wpisz `py -3 LogiLED-Tray.pyw`.
5. Kliknij **Test 1–5**. Jeśli mysz korzysta z pamięci wewnętrznej, potwierdź przełączenie na tryb komputera. Każdy kolor pojawi się na dwie sekundy. Sprawdź czułość i działanie przycisków.
6. Jeśli chcesz mieć stałe różowofioletowe światło, wybierz **5 Fuchsia → Solid → Turn on**. W aktywnym oknie **Esc** zatrzymuje świecenie.

## Aktualizacja z 4.0

**v1.0.0 to pierwsze wydanie oznaczone na GitHubie.** Wcześniejsze wersje miały osobną numerację. Wszystkie funkcje z 4.0 zostały zachowane.

1. Kliknij prawym przyciskiem poprzednią ikonę obok zegara i wybierz **Zakończ LogiLED**.
2. Zastąp plik `LogiLED-Tray.pyw` w tym samym folderze i uruchom go. Program odczyta dotychczasowe ustawienia, a wpis Autostartu pozostanie aktualny.
3. Jeśli korzystasz z innego folderu, po włączeniu światła kliknij **Update startup**.

## Kolory i działanie w tle

Panel jest po angielsku. Poniżej znajdziesz nazwy najważniejszych opcji.

| Opcja | Działanie |
| --- | --- |
| Allow temporary host mode | Pozwala komputerowi tymczasowo sterować myszą |
| Solid / Cycle / Shuffle | Jeden kolor, kolory po kolei lub losowo |
| Blink / Two colors | Miganie lub dwa kolory na zmianę |
| Interval / Second / Turn off after | Odstęp między zmianami, drugi kolor i czas wyłączenia |
| Turn on / Stop | Włączenie i zatrzymanie światła |

Mysz udostępnia pięć gniazd. Na ekranie odpowiadają im biel, pomarańcz, zieleń, żółć i fuksja. Odcień diody może się różnić od podglądu. Możesz wybrać stałe światło, kolejne lub losowe kolory, miganie albo dwa kolory na zmianę. Ustawisz też tempo i czas wyłączenia. Dowolny odcień RGB i regulacja jasności są niedostępne.

- **Hide** lub **×** ukrywa panel. Kliknij fioletową ikonę obok zegara, aby go przywrócić. Ikona może być pod strzałką.
- Prawym przyciskiem myszy otworzysz menu ikony. Możesz tam zatrzymać światło lub zakończyć program.
- Po udanym połączeniu kliknij **Enable startup**, aby uruchamiać oświetlenie po zalogowaniu. **Update startup** podmienia rozpoznany wpis wcześniejszej wersji po potwierdzeniu. Pozostaw plik w tym samym folderze.
- **Quit** gasi diodę i próbuje przywrócić poprzedni tryb myszy.

## Co sprawdziliśmy

Na odbiorniku LIGHTSPEED `046D:C547` dioda piątego gniazda zaświeciła się podczas testu trwającego 12 sekund. Mysz przyjęła komendy włączenia i wyłączenia. Wróciła do trybu pamięci wewnętrznej i zgłosiła 800 × 800 DPI przed testem i po nim. Po kablu `046D:C09B` potwierdziliśmy rozpoznawanie myszy i odczyt funkcji. Pełne działanie oświetlenia po kablu wymaga dalszych testów.

Program sprawdza model, wersję HID++ i układ funkcji. Wysyła [polecenie wyświetlania poziomu DPI](https://openlogi.org/hidpp/features/x2202-extended-adjustable-dpi) i przy stałym świetle ponawia je co 10 sekund. Nie ustawia DPI ani nie zapisuje profili w pamięci myszy. Podświetlenie i regularne odpytywanie mogą skrócić czas pracy na baterii.

**Tryb komputera może tymczasowo zmienić działanie przycisków.** Aplikacja kontroluje DPI i przerywa pracę po wykryciu różnicy. Jeśli mysz zachowuje się inaczej, kliknij **Stop**, zakończ program, wyłącz i włącz mysz oraz sprawdź profil. Odłączenie urządzenia lub wymuszenie zamknięcia może przerwać przywracanie trybu.

## Dane i usuwanie programu

LogiLED działa lokalnie i nie wysyła danych do sieci. Ustawienia zapisuje w `%LOCALAPPDATA%\LogiLED\paleta.json`. Opcjonalny Autostart używa wpisu `LogiLED-Superlight2SE` w `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` na Twoim koncie.

Aby usunąć program, wybierz **Disable startup**, jeśli jest aktywny, a potem **Quit**. Usuń plik programu i ewentualnie plik ustawień.

Błędy możesz zgłaszać w zakładce **Issues**. Podaj model, typ połączenia, wersję Windows i Pythona oraz komunikat błędu. Usuń numery seryjne i prywatne ścieżki z raportu.

LogiLED to niezależny projekt społecznościowy. Logitech nie jest jego sponsorem.
