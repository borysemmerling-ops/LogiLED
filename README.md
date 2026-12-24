# LogiLED 4.0

**Keep the DPI indicator lit on a Logitech G PRO X SUPERLIGHT 2 SE without changing your DPI setting.**

[Instrukcja po polsku](README.pl.md) · [Windows app](LogiLED-Tray.pyw) · [MIT license](LICENSE)

LogiLED runs in the Windows notification area. Pick a steady color, cycle through the five indicator slots, shuffle them, blink, or alternate between two colors. You can set a timer or opt in to starting at sign-in. The interface is in Polish.

## Try it in 30 seconds if you have Python

1. Download the project with **Code → Download ZIP** and extract it to a folder you plan to keep. You only need [LogiLED-Tray.pyw](LogiLED-Tray.pyw) to run the app.
2. Use Windows with [Python 3.10 or later](https://www.python.org/downloads/windows/) and Tkinter. No pip packages are needed. Exit G HUB from the system tray and close other mouse configuration tools.
3. Wake the mouse and double-click the script. If file associations are missing, open a terminal in the extracted folder and run `py -3 LogiLED-Tray.pyw`.
4. Choose **Test 1–5**. If prompted, allow temporary host control. Each slot appears for two seconds. Check your buttons and pointer speed before using it in a game.
5. For a steady pink-purple light, pick **5 Fuksja → Stały → Włącz**. Press **Esc** in the panel to stop.

| Control | What it does |
| --- | --- |
| 1–5 | Select white, orange, green, yellow or fuchsia. Actual shades may vary. |
| Stały / Po kolei / Losowo | Hold one color, cycle in order or shuffle |
| Miganie / Dwa kolory | Blink or alternate between two slots |
| Zmiana co / Drugi / Wyłącz po | Set the interval, alternate color and sleep timer |
| Schowaj / × | Hide the panel and keep the light running |
| Włącz Autostart | Start in the tray at sign-in with your saved settings |
| Zakończ | Turn off the light, attempt to restore the previous mode and exit |

Click the purple tray icon to reopen the panel. Right-click it to toggle the light or exit. If the icon is hidden, expand the notification area.

## Compatibility and limits

The supported model is **PRO X SUPERLIGHT 2 SE**. LogiLED checks the model name, HID++ version, feature indexes and slot count before sending a lighting command. Other models or firmware layouts may be rejected.

| Connection | USB ID | Evidence |
| --- | --- | --- |
| LIGHTSPEED receiver | `046D:C547` | On a real mouse, slot 5 lit during a 12-second test. The mouse acknowledged both on and off, returned to onboard mode and reported 800 × 800 DPI before and after. |
| USB cable | `046D:C09B` | Device identification and feature discovery confirmed. Full lighting behavior still needs hardware testing. |

The five colors come from the mouse firmware. There is no custom RGB or brightness picker. The app uses [HID++ feature 0x2202, function 7](https://openlogi.org/hidpp/features/x2202-extended-adjustable-dpi) to show a DPI slot. It never sends the DPI setter or writes profile sectors. For a steady light it repeats the display request every ten seconds. Keeping the LED on and polling the mouse can reduce battery life.

**Host mode can temporarily change how onboard button mappings behave.** LogiLED checks DPI during use and stops on a mismatch. If anything feels off, press **Stop**, exit the app and power-cycle the mouse. Check your original profile before continuing. Unplugging or forcibly terminating the app can interrupt restoration.

## Local settings and removal

The app makes no network requests. Preferences are stored in `%LOCALAPPDATA%\LogiLED\paleta.json`. Optional sign-in launch uses the current user's `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` value `LogiLED-Superlight2SE`. Enable it after the first successful connection. **Przenieś Autostart** moves a recognized earlier LogiLED startup entry to the new script after confirmation.

To remove the app, choose **Wyłącz Autostart** if enabled, select **Zakończ**, then delete the script and optionally the settings file.

## Testing and feedback

Run `python -m unittest discover -s tests -v` from the project folder. Tests use a simulated device and require Python with Tkinter. They do not connect to your mouse or modify the registry.

For bug reports, include the model, connection type, Windows and Python versions, steps to reproduce and the error message. Remove serial numbers and personal file paths first.

Independent community project. Logitech does not sponsor or endorse LogiLED.
