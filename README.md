# MURZX

MURZX ist ein Desktop-Widget-System, das Systemwerte, Wetterdaten und ein Hintergrundbild auf dem Desktop anzeigt.
TURZX nutzt spezielle USB-Monitore mit eigenen USB-Treibern, waehrend MURZX ueber normale Display-Treiber der Grafikkarte arbeitet.

## Module

- `MURZX.py`: Starter fuer alle Widgets.
- `MURZXBackPic.py`: Hintergrundbild auf dem Desktop.
- `MURZXSpeed.py`: CPU/GPU/RAM/VRAM Auslastung.
- `MURZXHarddisk.py`: Laufwerksdaten und Speicherbelegung.
- `MURZXWeather.py`: Uhrzeit und Wetterdaten.
- `MURZXConfigurator.py`: GUI zur Erstellung und Pflege der Konfiguration.

## Konfiguration

Die zentrale Konfiguration liegt in `MURZXconfig.json`. Jedes Modul liest seinen eigenen Abschnitt und schreibt nichts zurueck.

Wichtige Felder (Auszug):

- `display`: Monitor 1 bis 4.
- `position`: Position im 3x3 Raster (z.B. `top_left`, `middle_center`, `bottom_right`).
- `size`: Breite/Hoehe des Fensters.
- `image_path`: Bilddatei fuer `MURZXBackPic`.
- `alpha`: Transparenz fuer `MURZXBackPic` (0.0 bis 1.0).

## Configurator

Der Configurator (`MURZXConfigurator.py`) ist die empfohlene Methode, um `MURZXconfig.json` zu bearbeiten.

Funktionen:

- Einfache Eingabe aller Werte fuer alle Module.
- Bildauswahl per Dateidialog.
- Validierung fuer numerische Felder.
- Speichern der Konfiguration in `MURZXconfig.json`.

## Start

- Alle Widgets starten: `python MURZX.py`
- Einzelnes Widget starten: `python MURZXSpeed.py` (oder ein anderes Modul)
- Configurator starten: `python MURZXConfigurator.py`
