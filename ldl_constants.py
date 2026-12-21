"""Feste Werte der Demo: Aufgabe, Datenarten, Presets, Messaufbau und Farben."""

APP_TITLE = "Aus Logdaten lernen: wo die Daten fehlen, fehlt auch das Urteil"
KURZ_TITEL = "Aus Logdaten lernen"

# Aufgabe der Live-Welt: Lagerroboter 8 x 8, Rutschen 0,1, Labyrinth-Seed 908, Daten-Seed 3001.
# Das Labyrinth wurde nach seinem Ergebnis ausgesucht: ein Beispiel, keine Messung.
ZEILEN = 8
SEED_WELT = 908
SEED_DATEN = 3001
P_LIVE = 0.1

ARTEN = ("zufall", "experte", "mix", "schlecht")
ART_NAMEN = {"zufall": "Zufallsfahrer", "experte": "Experte", "mix": "Mischung", "schlecht": "Experte mit Fehlern"}
ART_BESCHREIBUNG = {
    "zufall": "wählt in jedem Schritt eine zufällige Richtung.",
    "experte": "fährt den besten Weg, nimmt aber in 20 % der Schritte eine zufällige Richtung.",
    "mix": "je Fahrt entscheidet eine Münze: die Hälfte der Fahrten macht der Experte, die andere der Zufallsfahrer.",
    "schlecht": "ein Experte, der sich in etwa einem Viertel der Zellen eine feste, zufällig gezogene Richtung angewöhnt hat "
                "(sie kann zufällig richtig sein); dazu 20 % Zufall.",
}

N_STUFEN = (500, 1000, 2000, 5000, 10000, 20000, 50000)
DEFAULT_ART = "experte"
DEFAULT_N = 20000

PRESETS = {
    "Nur der Experte": {"art": "experte", "n": 20000},
    "Wenige Zufallsfahrten": {"art": "zufall", "n": 2000},
    "Viele Zufallsfahrten": {"art": "zufall", "n": 10000},
    "Mischung": {"art": "mix", "n": 5000},
    "Experte mit Fehlern": {"art": "schlecht", "n": 20000},
}
PRESET_HELP = {
    "Nur der Experte": "20 000 Übergänge vom Experten. Im Beispiel-Labyrinth läuft die gelernte Policy in eine Schleife.",
    "Wenige Zufallsfahrten": "2 000 Übergänge vom Zufallsfahrer. Im Beispiel-Labyrinth erreicht darin keine Fahrt das Ziel.",
    "Viele Zufallsfahrten": "10 000 Übergänge vom Zufallsfahrer. Im Beispiel-Labyrinth findet die Policy den besten Weg.",
    "Mischung": "5 000 Übergänge, halb Experte, halb Zufall. Im Beispiel-Labyrinth findet die Policy den besten Weg.",
    "Experte mit Fehlern": "20 000 Übergänge vom Experten mit Fehlern. Im Beispiel-Labyrinth läuft die gelernte Policy in eine Schleife.",
}

# Messreihe der vorgerechneten Ergebnisse (ldl_tabelle.json)
MESS_WELTEN = tuple(range(100, 160))
P_WERTE = (0.0, 0.1, 0.2)
P_HAUPT = 0.1
SCHWELLE_GUT = 0.05                     # Rückstand unter 0,05 zählt als "gut"
TYP_WELTEN = tuple(range(900, 930))     # Vergleichswelten für die Einordnung des Beispiel-Labyrinths
PRUEF_SEEDS = (3001, 3002, 3003, 3004, 3005)


def daten_seed(labyrinth):
    """Daten-Seed der Messreihe."""
    return 7 * labyrinth + 1


X_ACHSEN = ("dichte", "abdeckung", "x")
X_NAMEN = {"dichte": "Dichte (Übergänge je Paar)", "abdeckung": "Abdeckung (Anteil belegter Paare)", "x": "Austrittswahrscheinlichkeit X"}
DEFAULT_X = "dichte"

# Farben (auch für Rot-Grün-Sehschwäche unterscheidbar); jede Datenart hat zusätzlich ein eigenes Symbol.
ART_FARBE = {"zufall": "#0072B2", "experte": "#D55E00", "mix": "#009E73", "schlecht": "#CC79A7"}
ART_SYMBOL = {"zufall": "circle", "experte": "square", "mix": "diamond", "schlecht": "triangle-up"}
