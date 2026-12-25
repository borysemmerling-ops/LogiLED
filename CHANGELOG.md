# Changelog

## v1.0.1

- Added `LogiLED-GHUB.pyw` for people who keep G HUB running. It waits for host mode and leaves profile selection and DPI to G HUB.
- In this edition, Solid refreshes every three seconds. The app retries after a disconnect or a DPI change between commands. A DPI change during an LED command still stops the light.
- Added a timestamped acknowledgement counter and a **Relight** button for Solid in the G HUB edition.
- Kept the standalone edition and its ten-second refresh interval. Both editions recognize each other's startup entries and share a single tray instance.

## v1.0.0

First tagged release. Public version numbers start at v1.0.0. The earlier 4.0 build remains in the Git history.

- Translated the Windows panel, tray menu, startup prompts and application errors into English.
- Updated both setup guides with the English control names and an upgrade guide.
- Kept the same script name, settings format, sign-in command and HID++ commands.

## 4.0

Earlier Polish build with five lighting modes, a timer, a notification area icon and optional launch at sign-in.
