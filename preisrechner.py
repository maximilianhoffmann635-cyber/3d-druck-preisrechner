#!/usr/bin/env python3
"""Preisrechner für 3D-Druck: Material, Strom, Verschleiß, Arbeit, Ausschuss, Aufschlag."""
import json
import os

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

SETTINGS = os.path.expanduser("~/.config/druckpreis.json")
FILAMENTS = 4

# key, label, default value. The defaults are placeholders: adjust them to your printer.
FIELDS = [
    ("hours", "Druckzeit Stunden", "0"),
    ("minutes", "Druckzeit Minuten", "0"),
    ("watts", "Drucker-Verbrauch (Watt)", "120"),
    ("kwh", "Strompreis (€ pro kWh)", "0,35"),
    ("wear", "Verschleiß (€ pro Druckstunde)", "0,20"),
    ("work", "Eigene Arbeit (Minuten)", "0"),
    ("wage", "Stundenlohn (€)", "0"),
    ("fail", "Fehldruck-Reserve (%)", "5"),
    ("markup", "Aufschlag (%)", "30"),
]
# These describe the order, so they are not remembered for the next start.
PER_ORDER = {"hours", "minutes", "work"}


def number(text):
    """Accept '1,5' and '1.5'; empty means 0."""
    value = float(text.strip().replace(",", ".") or 0)
    if not 0 <= value < float("inf"):
        raise ValueError(text)
    return value


def calculate(filaments, v):
    """filaments: list of (grams, roll_price, roll_grams). v: dict of floats."""
    material = 0.0
    for grams, price, roll in filaments:
        if grams:
            if not roll:
                raise ValueError("Rollengewicht fehlt")
            material += grams / roll * price
    hours = v["hours"] + v["minutes"] / 60
    result = {
        "Material": material,
        "Strom": hours * v["watts"] / 1000 * v["kwh"],
        "Verschleiß": hours * v["wear"],
        "Arbeit": v["work"] / 60 * v["wage"],
    }
    base = sum(result.values())
    result["Fehldruck-Reserve"] = base * v["fail"] / 100
    cost = base + result["Fehldruck-Reserve"]
    result["Selbstkosten"] = cost
    result["Aufschlag"] = cost * v["markup"] / 100
    result["Verkaufspreis"] = cost + result["Aufschlag"]
    return result


def euro(value):
    return f"{value:.2f} €".replace(".", ",")


class App(Gtk.Window):
    def __init__(self):
        super().__init__(title="3D-Druck Preisrechner", resizable=False)
        saved = self.load()
        grid = Gtk.Grid(row_spacing=4, column_spacing=6, margin=12)
        self.add(grid)

        for col, title in enumerate(["Filament", "Gramm", "Rolle (€)", "Rolle (g)"]):
            grid.attach(Gtk.Label(label=title, xalign=0), col, 0, 1, 1)
        self.filaments = []
        rolls = saved.get("rolls", [])
        for i in range(FILAMENTS):
            price, roll = rolls[i] if i < len(rolls) else ("20", "1000")
            grid.attach(Gtk.Label(label=f"Farbe {i + 1}", xalign=0), 0, i + 1, 1, 1)
            row = [self.entry(x) for x in ("0", price, roll)]
            for col, widget in enumerate(row, start=1):
                grid.attach(widget, col, i + 1, 1, 1)
            self.filaments.append(row)

        self.values = {}
        start = FILAMENTS + 1
        for n, (key, label, default) in enumerate(FIELDS):
            widget = self.entry(default if key in PER_ORDER else saved.get(key, default))
            grid.attach(Gtk.Label(label=label, xalign=0), 0, start + n, 3, 1)
            grid.attach(widget, 3, start + n, 1, 1)
            self.values[key] = widget

        end = start + len(FIELDS)
        self.output = Gtk.Label(xalign=0)
        self.price = Gtk.Label()
        grid.attach(Gtk.Separator(), 0, end, 4, 1)
        grid.attach(self.output, 0, end + 1, 4, 1)
        grid.attach(self.price, 0, end + 2, 4, 1)

        for widget in [*self.values.values(), *(w for row in self.filaments for w in row)]:
            widget.connect("changed", lambda *_: self.update())
        self.connect("delete-event", lambda *_: self.save())
        self.update()

    def entry(self, text):
        return Gtk.Entry(text=text, width_chars=9, xalign=1)

    def update(self):
        try:
            filaments = [tuple(number(w.get_text()) for w in row) for row in self.filaments]
            result = calculate(filaments, {k: number(w.get_text()) for k, w in self.values.items()})
        except ValueError:
            self.output.set_text("Bitte nur Zahlen ab 0 eingeben\n(Rollengewicht nicht 0).")
            self.price.set_text("")
            return
        price = euro(result.pop("Verkaufspreis"))
        self.price.set_markup(f"<span size='x-large' weight='bold'>Verkaufspreis: {price}</span>")
        lines = "\n".join(f"{k:<18}{euro(v):>12}" for k, v in result.items())
        self.output.set_markup(f"<tt>{lines}</tt>")

    def load(self):
        try:
            with open(SETTINGS, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def save(self):
        data = {k: w.get_text() for k, w in self.values.items() if k not in PER_ORDER}
        data["rolls"] = [[row[1].get_text(), row[2].get_text()] for row in self.filaments]
        try:
            os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
            with open(SETTINGS, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError as error:
            print("Einstellungen nicht gespeichert:", error)
        return False


if __name__ == "__main__":
    window = App()
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    Gtk.main()
