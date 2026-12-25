# LogiLED v1.0.1

**Keep the DPI indicator lit on a Logitech G PRO X SUPERLIGHT 2 SE without changing your DPI setting.**

[Download v1.0.1](https://github.com/borysemmerling-ops/LogiLED/releases/tag/v1.0.1) · [Instrukcja po polsku](README.pl.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

LogiLED runs in the Windows notification area. Pick a steady color, cycle through the five indicator slots, shuffle them, blink, or alternate between two colors. You can set a timer or opt in to starting at sign-in. The interface is in English.

## Choose one script

| If you… | Open | Setup |
| --- | --- | --- |
| Keep G HUB running | [LogiLED-GHUB.pyw](LogiLED-GHUB.pyw) | Leave G HUB open with onboard memory mode off. LogiLED waits for G HUB to control the mouse. |
| Use LogiLED on its own | [LogiLED-Tray.pyw](LogiLED-Tray.pyw) | Quit G HUB from the tray. Allow temporary host mode if prompted. |

## Quick start

1. Extract **LogiLED-v1.0.1.zip** to a folder you plan to keep. Use Windows with [Python 3.10 or later](https://www.python.org/downloads/windows/) and Tkinter. No pip packages are needed.
2. Wake the mouse and double-click your chosen script. If Windows doesn't open it, run `py -3 LogiLED-GHUB.pyw` or `py -3 LogiLED-Tray.pyw` from that folder.
3. Choose **Test 1–5** for a two-second preview of each color. Check pointer speed and buttons before playing.
4. For continuous light, select **5 Fuchsia → Solid**, set **Turn off after** to **Never**, then click **Turn on**. Press **Esc** in the panel to stop.

### If the light goes dark with G HUB open

Check **ACK** in the panel. The counter and time show when the mouse last accepted a display request. They cannot confirm that the LED is visibly lit. If the count keeps increasing, try **Relight** once in Solid mode. It briefly sends off and then on. If LogiLED is waiting, wake the mouse and check that G HUB has control.

| Control | What it does |
| --- | --- |
| 1–5 | Select white, orange, green, yellow or fuchsia. Actual shades may vary. |
| Solid / Cycle / Shuffle | Hold one color, cycle in order or shuffle |
| Blink / Two colors | Blink or alternate between two slots |
| Interval / Second / Turn off after | Set the interval, alternate color and sleep timer |
| Hide / × | Hide the panel and keep the light running |
| Enable startup | Start in the tray at sign-in with your saved settings |
| Quit | Stop and exit. The standalone script also attempts to restore any mode it changed. |

Click the purple tray icon to reopen the panel. Right-click it to toggle the light or exit. If the icon is hidden, expand the notification area.

## Upgrading or switching editions

1. Right-click the tray icon and choose **Quit LogiLED** (**Zakończ LogiLED** in 4.0). Both scripts use the same tray instance. Closing the window only hides it.
2. Replace the same script in the same folder to preserve its startup entry, or open the other script to switch editions. The G HUB edition imports settings from the G HUB preview or the standalone edition on first use.
3. If you switched editions or moved the file, turn on the light and click **Update startup** to move an existing entry. Choose **Enable startup** if you have no entry yet.

## Compatibility and limits

The supported model is **PRO X SUPERLIGHT 2 SE**. LogiLED checks the model name, HID++ version, feature indexes and slot count before sending a lighting command. Other models or firmware layouts may be rejected.

| Connection | USB ID | Evidence |
| --- | --- | --- |
| LIGHTSPEED receiver | `046D:C547` | On a real mouse, slot 5 lit during a 12-second test. The mouse acknowledged both on and off, returned to onboard mode and reported 800 × 800 DPI before and after. |
| USB cable | `046D:C09B` | Device identification and feature discovery confirmed. Full lighting behavior still needs hardware testing. |

The five colors come from the mouse firmware. There is no custom RGB or brightness picker. The app uses [HID++ feature 0x2202, function 7](https://openlogi.org/hidpp/features/x2202-extended-adjustable-dpi) to show a DPI slot. It never sends the DPI setter or writes profile sectors. Solid refreshes every three seconds with G HUB and every ten seconds in standalone mode. Keeping the LED on and polling the mouse can reduce battery life.

**Host mode can temporarily change how onboard button mappings behave.** The standalone app stops on a DPI mismatch. The G HUB edition retries if DPI changes between refreshes and stops if it changes during an LED command. A brief idle check succeeded on one mouse. Longer sessions and other firmware versions need further testing. If anything feels off, press **Stop**, exit the app and power-cycle the mouse. Check your original profile before continuing. Unplugging or forcibly terminating the app can interrupt restoration.

## Local settings and removal

The app makes no network requests. Preferences live in `%LOCALAPPDATA%\LogiLED` as `ghub.json` or `paleta.json` (standalone). Optional sign-in launch uses the current user's `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` value `LogiLED-Superlight2SE`. Enable it after the first successful connection. **Update startup** moves a recognized earlier LogiLED startup entry to the new script after confirmation.

To remove the app, choose **Disable startup** if enabled, select **Quit**, then delete the script and optionally the settings file.

## Testing and feedback

Run `python -m unittest discover -s tests -v` from the project folder. Tests use a simulated device and require Python with Tkinter. They do not connect to your mouse or modify the registry.

For bug reports, include the model, connection type, Windows and Python versions, steps to reproduce and the error message. Remove serial numbers and personal file paths first.

Independent community project. Logitech does not sponsor or endorse LogiLED.
