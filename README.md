# 3D-Druck Preisrechner

Kleines GTK-Programm, das aus Filament, Druckzeit, Strom, Verschleiß, Arbeitszeit, Fehldruck-Reserve und Aufschlag den Verkaufspreis berechnet.

## Starten

```bash
python3 preisrechner.py
```

Braucht Python 3 mit GTK 3 (`python3-gi`, `gir1.2-gtk-3.0`). Unter Linux Mint meist schon installiert.

## Hinweise

- Die Startwerte sind Platzhalter. Trage deine echten Werte ein.
- Preise und Einstellungen werden beim Schließen in `~/.config/druckpreis.json` gespeichert.
