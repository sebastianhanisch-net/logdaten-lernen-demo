# Aus Logdaten lernen: wo die Daten fehlen, fehlt auch das Urteil

Ein Lagerroboter soll den Weg zum Ziel lernen, darf dafür aber nicht selbst fahren: Er bekommt nur ein **Fahrtenbuch** (Logdaten) früherer Fahrten und lernt daraus eine Policy. Was lernt er aus diesem Buch, und wo lernt er nichts?

**[→ Demo live ausprobieren](https://sebastianhanisch-logdaten-lernen-demo.streamlit.app/)** · [GitHub](https://github.com/sebastianhanisch-net/logdaten-lernen-demo)

Teil der Reihe „Offline-Reinforcement-Learning“: [Die Lücke in den Logdaten](https://github.com/sebastianhanisch-net/abdeckungsluecke-demo), [Misstrauen gegen Lücken](https://github.com/sebastianhanisch-net/pessimismus-offline-demo), [Eine Politik prüfen, ohne sie zu fahren](https://github.com/sebastianhanisch-net/politik-ohne-test-demo) und [Kopieren oder die Belohnung lesen?](https://github.com/sebastianhanisch-net/datenqualitaet-offline-demo).

## Was man sieht

1. **Das Fahrtenbuch:** ein Labyrinth (8 × 8), jede Zelle in vier Dreiecke geteilt; gefüllt, wenn die Richtung im Buch steht. Dazu Übergänge, Fahrten, Abdeckung (Anteil belegter Paare) und Dichte (Übergänge je Paar).
2. **Was daraus gelernt wird:** die gelernten Richtungen als Pfeile, rot ohne Beleg, mit dem Weg ohne Rutschen und drei Kennzahlen (Rückstand, Lückenanteil L, Austrittswahrscheinlichkeit X). Ein Schalter lässt jede Richtung ohne Beleg −100 zählen (den schlechtestmöglichen Ausgang).
3. **Sechzig Labyrinthe:** dieselbe Rechnung vorgerechnet für vier Datenarten und sieben Mengen, wahlweise gegen Dichte, Abdeckung oder X.

Vier Datenarten: **Zufallsfahrer** (jede Richtung gleich), **Experte** (bester Weg, 20 % Zufall), **Mischung** (je Fahrt Münzwurf zwischen beiden), **Experte mit Fehlern** (in etwa einem Viertel der Zellen eine angewöhnte Zufallsrichtung, dazu 20 % Zufall). Gelernt wird mit **Fitted Q Iteration** im Zählmodell („Batch-Q“) und Startwert 0.

## Kernaussage

Gleich viele Übergänge können sehr verschieden viel taugen: Über verschiedene Datenarten hinweg ordnet die Frage, ob die Daten dort Belege haben, wohin die gelernte Policy tritt, den Erfolg von Batch-Q besser als die mittlere Zahl je Paar.

Voraussetzungen: Batch-Q mit Startwert 0, Schrittkosten 1, Lagerroboter 8 × 8, die vier Datenarten oben.

## Messreihe

60 Labyrinthe (Zufalls-Seeds 100 bis 159), Fahrten-Seed 7 × Labyrinth + 1, vier Datenarten, N = 500 / 1 000 / 2 000 / 5 000 / 10 000 / 20 000 / 50 000, Rutschen 0 %, 10 % und 20 %: 5 040 Datensätze. Der **Rückstand** ist exakt aus der Bewertung der Policy: 0 = so gut wie der beste Weg, 1 = so schlecht wie zufällige Fahrten. In den anderen Demos der Reihe heißt dieses Maß „gap“.

Mittlerer Rückstand bei 10 % Rutschen (Mittel über 60 Labyrinthe):

| Datenart | N = 500 | 2 000 | 10 000 | 50 000 |
|---|---|---|---|---|
| Zufallsfahrer | 0,96 | 0,46 | 0,03 | 0,00 |
| Experte | 1,03 | 0,98 | 0,74 | 0,42 |
| Mischung | 0,63 | 0,09 | 0,00 | 0,00 |
| Experte mit Fehlern | 1,08 | 1,01 | 0,75 | 0,48 |

Rangkorrelation (Spearman) mit dem Rückstand bei 10 % Rutschen, je Labyrinth über 28 Datensätze, gemittelt über 60 Labyrinthe; rechts nur innerhalb einer Datenart über die sieben Mengen:

| Kennzahl | alle Datenarten | innerhalb einer Datenart |
|---|---|---|
| Dichte | −0,539 | −0,706 |
| Abdeckung | −0,785 | −0,696 |
| Lückenanteil L | 0,857 | 0,690 |
| Austrittswahrscheinlichkeit X | 0,849 | 0,650 |

Alle folgenden Zahlen gelten bei 10 % Rutschen; Zählungen sind Datensätze, nicht Labyrinthe.

* Innerhalb derselben Klasse liegen die Datenarten im mittleren Rückstand auseinander um 0,72 (Klassen nach Dichte), 0,41 (nach Abdeckung), 0,16 (nach L) und 0,13 (nach X).
* L und X ordnen vor allem **über die Datenarten hinweg** besser. Innerhalb einer Datenart ordnen sie bei 10 % und 20 % Rutschen **im Mittel der vier Datenarten** nicht besser als Abdeckung und Dichte (bei den beiden Experten teils doch, bei Zufallsfahrer und Mischung nicht).
* **X = 0 ist keine Garantie:** 602 von 655 Datensätzen mit X = 0 haben einen Rückstand unter 0,05, 53 nicht; der größte ist 0,51.
* Liegt mehr als die Hälfte der Besuche auf unbelegten Paaren (L > 0,5), ist nur 1 von 841 Datensätzen unter 0,05.
* Mit dem Schalter „Unbelegtes zählt −100“ liegen 1 303 von 1 680 Datensätzen unter 0,05. Das ist keine harte Sperre: Führt aus einer Zelle auch keine belegte Richtung ins Ziel, stehen alle Richtungen bei −100, und eine unbelegte kann gewählt werden.

Die Grenze 0,05 für „gut“ ist eine eigene Setzung, kein Literaturwert.

**Das Labyrinth der App** (Zufalls-Seed 908, Fahrten-Seed 3001) wurde nach seinem Ergebnis ausgesucht und ist ein Beispiel, keine Messung: Unter 30 Vergleichslabyrinthen (900 bis 929) liegt es, vom kleinsten Rückstand an gezählt, beim Experten mit 20 000 Übergängen auf Rang 23 und beim Zufallsfahrer mit 2 000 auf Rang 26.

## Von Hand mitrechnen

Ein Gang mit drei Zellen und dem Ziel dahinter (ohne Rutschen, Abzinsung 0,9, jeder Schritt −1, der Schritt ins Ziel +1), fünf Einträge: Abdeckung 5/12. Batch-Q mit Startwert 0 lässt den Roboter in der ersten Zelle an der Wand stehen (Rückstand 3457/2457 ≈ 1,41). Zählen unbelegte Richtungen wie der schlechtestmögliche Ausgang (in diesem Gang −10), fährt er dreimal nach Osten (Rückstand 0). Die Brüche stehen in `tests/test_hand.py`.

## Grenzen

Ein Lerner (Batch-Q, Startwert 0), eine Belohnung, ein Vehikel, feste Datenschreiber; einzelne Höhen hängen an Labyrinth und Datenziehung; von L, X und Rückstand lässt sich nur X ohne das wahre Labyrinth berechnen. Die Rangkorrelationen sind Rangordnungen, keine Wirkungen (L und X messen die gelernte Policy mit). Die Ursache der Fälle mit X = 0 und großem Rückstand ist nicht untersucht.

Literatur: Ernst, Geurts, Wehenkel (2005, JMLR 6, Abschnitt 3: Fitted Q Iteration); Fujimoto, Meger, Precup (2019, ICML, Abschnitt 4.1: Extrapolationsfehler); Levine, Kumar, Tucker, Fu (2020, Abschnitt 2.4: distributional shift); Jin, Yang, Wang (2021, Korollar 4.5: Abdeckung der Fahrten der optimalen Policy, lineare MDPs); Rashidinejad und Ko-Autoren (2021, Definition 1: Konzentrierbarkeit).

## Lokal starten

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests und Neurechnen

```bash
pip install -r requirements-dev.txt
pytest tests/ -q
```

Die Suite hat 237 Tests (Handrechnung, zweite Rechenwege, Eigenschaften, App mit AppTest, Zahlen dieser README gegen `ldl_tabelle.json`).

Messreihe neu rechnen (etwa 3 Minuten je Rutschen-Wert auf dem Entwicklungsrechner):

```bash
python tools/ldl_messen.py roh 0.0
python tools/ldl_messen.py roh 0.1
python tools/ldl_messen.py roh 0.2
python tools/ldl_messen.py tabelle
```

## Aufbau

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit-Oberfläche |
| `rw_rng.py`, `rw_welt.py`, `rw_loeser.py`, `rw_logdaten.py` | gemeinsamer Kern der Reihe (Zufall, Labyrinth, exakte Löser, Logdaten und Zählmodell) |
| `ldl_evaluation.py` | Auswertung eines Datensatzes und die Sätze dazu |
| `ldl_auswertung.py`, `ldl_tabelle.json`, `daten/ldl_roh.csv` | Messreihe: Tabellen und Rohzeilen |
| `ldl_plots.py`, `ldl_texte.py`, `ldl_presets.py`, `ldl_layout.py`, `ldl_constants.py` | Bilder, Texte, Schnellstart und Permalink, Layout, feste Werte |

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
