"""Die Texte der App. Zahlen aus der Messreihe werden aus ldl_tabelle.json eingesetzt, nie hier abgetippt."""

import ldl_constants as C
import ldl_evaluation as E

ORG = "https://github.com/sebastianhanisch-net"
NAECHSTE_DEMO = f"{ORG}/abdeckungsluecke-demo"
DATENQUALITAET = f"{ORG}/datenqualitaet-offline-demo"
KLONEN = f"{ORG}/verhaltensklonen-demo"
OFF_POLICY = "https://sebastianhanisch-off-policy-demo.streamlit.app/"
Q_LEARNING = "https://sebastianhanisch-q-learning-demo.streamlit.app/"

INTRO = """
Ein Lagerroboter soll **den Weg zum Ziel** lernen, darf dafür aber **nicht selbst fahren**: Er bekommt nur ein **Fahrtenbuch** (Logdaten) früherer Fahrten
und lernt daraus eine **Policy**, also in jeder Zelle eine Richtung. **Was lernt er aus diesem Buch, und wo lernt er nichts?**

Weiter unten: der **🔬 Fachteil**, **🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""


def aufbau():
    beschreibungen = "\n".join(f"   * **{C.ART_NAMEN[a]}:** {C.ART_BESCHREIBUNG[a]}" for a in C.ARTEN)
    return f"""
1. **Die Welt:** ein Raster von 8 × 8 Zellen mit Regalen. Der Roboter startet unten links, das Ziel liegt oben rechts. Jeder Schritt kostet 1, das Ziel bringt 10
   (Abzinsung 0,99). Mit 10 % Wahrscheinlichkeit rutscht er quer zur gewählten Richtung ab. Eine Fahrt endet im Ziel oder nach 64 Schritten.
2. **Das Fahrtenbuch:** Jeder Eintrag ist ein **Übergang**: Zelle, gewählte Richtung, Belohnung, nächste Zelle. Geschrieben hat es eine von vier **Verhaltenspolitiken**:
{beschreibungen}
3. **Lernen:** Aus den Einträgen wird gezählt, wohin jede Richtung führte. Darauf läuft **Fitted Q Iteration** (hier **Batch-Q**): der Wert jeder Richtung wird immer wieder
   aus den Einträgen neu berechnet, bis sich nichts ändert. Ein Paar aus Zelle und Richtung **ohne Eintrag behält den Startwert 0**.
4. **Messen:** Wie gut die gelernte Policy wirklich ist, prüft die Demo mit dem wahren Labyrinth, das der Roboter nie sieht. **Rückstand** 0 = so gut wie der beste Weg,
   1 = so schlecht wie zufällige Fahrten, über 1 noch schlechter.
"""


def beispiel_hinweis(welt_tab):
    typ = welt_tab["einordnung"]
    e, z = typ["experte_20000"], typ["zufall_2000"]
    return (f"Gezeigt wird immer dasselbe Labyrinth (Zufalls-Seed {welt_tab['seed']}, Fahrten-Seed {welt_tab['daten_seed']}). Es wurde **nach seinem Ergebnis ausgesucht** "
            f"und ist ein Beispiel, keine Messung. Von {e['welten']} Vergleichslabyrinthen (Zufalls-Seeds 900 bis 929) liegt es, vom kleinsten Rückstand an gezählt, "
            f"beim Experten (20 000 Übergänge) auf Rang {e['rang_908']} und beim Zufallsfahrer (2 000) auf Rang {z['rang_908']}.")


def kernsatz(tab_p):
    """Die Aussage des dritten Reiters samt der beiden Rangkorrelationen, auf die sie sich stützt."""
    x, d = abs(tab_p["rang"]["x0"]["je_labyrinth"]), abs(tab_p["rang"]["dichte"]["je_labyrinth"])
    return ("**Gleich viele Übergänge können sehr verschieden viel taugen:** Über verschiedene Datenarten hinweg ordnet die Frage, ob die Daten dort Belege haben, wohin "
            f"die gelernte Policy tritt, den Erfolg von Batch-Q besser als die mittlere Zahl je Paar (Rangkorrelation mit dem Rückstand je Labyrinth: "
            f"Austrittswahrscheinlichkeit X {E.zahl(x)}, Dichte {E.zahl(d)}).")


def kurven_hinweis(x_achse, tab_p, p):
    """Erklärt, was man beim Umschalten der x-Achse sieht; Zahlen aus der Tabelle."""
    sp = tab_p["spannweiten"]
    rang = tab_p["rang"]
    if x_achse == "dichte":
        return (f"**Dichte** ist die mittlere Zahl der Übergänge je Paar und bei gleichem N für alle Datenarten gleich. Sie erklärt deshalb nicht, warum die Datenarten "
                f"so verschieden abschneiden: Innerhalb derselben Dichteklasse liegen ihre mittleren Rückstände im Schnitt {E.zahl(sp['dichte']['a'])} auseinander.")
    if x_achse == "abdeckung":
        return (f"**Abdeckung** ist der Anteil der Paare mit mindestens einem Eintrag. Die Kurven rücken näher zusammen, fallen aber nicht zusammen: "
                f"Innerhalb derselben Abdeckungsklasse liegen die Datenarten im Schnitt {E.zahl(sp['abdeckung']['a'])} auseinander.")
    in_art_x, in_art_abd = abs(rang["x0"]["in_art"]), abs(rang["abdeckung"]["in_art"])
    if in_art_x > in_art_abd + 0.05:
        innerhalb = "Ohne Rutschen ordnet X auch bei ein und derselben Datenart besser als die Abdeckung." if p == 0 else \
            "Hier ordnet X auch bei ein und derselben Datenart besser als die Abdeckung."
    else:
        innerhalb = "Innerhalb einer Datenart ordnet X aber **im Mittel der vier Datenarten** nicht besser als Abdeckung und Dichte."
    return (f"**X** (Austrittswahrscheinlichkeit): Wie wahrscheinlich tut die gelernte Policy nach dem geschätzten Modell etwas, wofür es keinen Eintrag gibt? Die Kurven liegen "
            f"näher beieinander als bei Dichte und Abdeckung: Innerhalb derselben X-Klasse liegen die Datenarten im Schnitt {E.zahl(sp['x0']['a'])} auseinander. "
            f"X beschreibt die gelernte Policy mit, ist also eine Diagnose und keine Ursache. {innerhalb}")


GRENZEN = f"""
* **Ein Lerner, eine Belohnung:** Alles gilt für Batch-Q mit **Startwert 0** und Schrittkosten von 1. Ohne Schrittkosten wäre 0 die kleinstmögliche Bewertung:
  Ein nie probiertes Paar sähe dann nie besser aus als ein probiertes, höchstens gleich gut.
* **Ein Vehikel:** der Lagerroboter auf 8 × 8 mit Rutschen 0, 0,1 und 0,2. Andere Rastergrößen, Gefahrzellen und ein anderes Vehikel sind nicht gemessen.
* **Feste Datenschreiber:** Experte mit 20 % Zufall, Experte mit Fehlern mit angewöhnten Zufallsrichtungen in etwa einem Viertel der Zellen. Andere sind nicht gemessen.
* **Einzelne Höhen hängen an Labyrinth und Datenziehung.** Die Kurven sind Mittel über 60 Labyrinthe; ein einzelnes Labyrinth kann deutlich abweichen.
* **L und X ordnen vor allem über die Datenarten hinweg besser** als Abdeckung und Dichte. Innerhalb einer Datenart ordnen sie bei 10 % und 20 % Rutschen
  **im Mittel der vier Datenarten** nicht besser (bei den beiden Experten teils doch, bei Zufallsfahrer und Mischung deutlich nicht).
* **Von L, X und Rückstand lässt sich nur X ohne das wahre Labyrinth berechnen.**
* **Die Rangkorrelationen sind Rangordnungen, keine Wirkungen:** L und X messen die gelernte Policy mit.
* **Nichts ist abgestimmt.** Die Ursache der Fälle mit X = 0 und großem Rückstand ist nicht untersucht (Vermutung: wenige Einträge je belegtem Paar verzerren das
  Zählmodell). Warum die Einstellung „{E.SCHALTER_NAME}“ scheitern kann, ist nur zum Teil geklärt: In einem Teil der Fälle führt auch keine belegte Richtung im
  Zählmodell ins Ziel, und der Zufallsschlüssel wählt unbelegte; die übrigen Fälle sind nicht untersucht.
* **Nicht verwechseln:** „Off-policy“ heißt in der [Demo zur Auswertung aus Logdaten]({OFF_POLICY}), eine **vorgegebene** Regel zu bewerten; hier wird eine Regel **gelernt**.
  Und [Q-Learning]({Q_LEARNING}) heißt auch „off-policy“, sammelt aber seine Daten selbst, während es lernt; hier ist das Fahrtenbuch fest.
"""


def _z3(x):
    return E.zahl(x, 3)


def rang_tabelle(je_p):
    namen = (("abdeckung", "Abdeckung"), ("dichte", "Dichte"), ("opt_abdeckung", "Abdeckung optimaler Richtungen"), ("l0", "Lückenanteil L"),
             ("x0", "Austrittswahrscheinlichkeit X"), ("luni0", "Lückenanteil je Zelle gleich gewichtet"))
    zeilen = ["| Kennzahl | Rutschen 0 | 0,1 | 0,2 |", "|---|---|---|---|"]
    for k, name in namen:
        werte = [f"{_z3(je_p[str(p)]['rang'][k]['je_labyrinth'])} ({E.zahl(je_p[str(p)]['rang'][k]['in_art'])})" for p in C.P_WERTE]
        zeilen.append(f"| {name} | " + " | ".join(werte) + " |")
    return "\n".join(zeilen) + "\n\n" + RANG_ERKLAERUNG


RANG_ERKLAERUNG = ("*Abdeckung optimaler Richtungen:* Anteil der Zellen mit mindestens einem Eintrag zu einer besten Richtung (braucht das wahre Labyrinth). "
                   "*Lückenanteil je Zelle:* Anteil der Zellen, in denen die gewählte Richtung keinen Eintrag hat. Ist eine Größe in einem Labyrinth für eine "
                   "Datenart konstant, fehlt diese Datenart dort im Klammerwert; ohne Rutschen ist das häufig.")


def warn_tabelle(je_p):
    zeilen = ["| Bedingung | Rutschen 0 | 0,1 | 0,2 |", "|---|---|---|---|"]
    for name in ("L = 0", "L > 0", "X = 0", "X <= 0,05", "X > 0,05"):
        werte = []
        for p in C.P_WERTE:
            b = je_p[str(p)]["warnung"]["bedingungen"][name]
            werte.append(f"{E.tausend(b['gut'])} von {E.tausend(b['datensaetze'])}")
        zeilen.append(f"| {name.replace('<=', '≤')} | " + " | ".join(werte) + " |")
    return "\n".join(zeilen)


def klassen_tabelle(tab_p):
    zeilen = ["| Abdeckung | " + " | ".join(C.ART_NAMEN[a] for a in C.ARTEN) + " |", "|---|" + "---|" * len(C.ARTEN)]
    for e in tab_p["abdeckungsklassen"]:
        werte = []
        for a in C.ARTEN:
            w = e["art"][a]
            werte.append("–" if w["gap"] is None else f"{E.zahl(w['gap'])} ({w['datensaetze']})")
        zeilen.append(f"| {E.zahl(e['von'])} bis {E.zahl(e['bis'])} | " + " | ".join(werte) + " |")
    return "\n".join(zeilen)


def spann_tabelle(je_p):
    zeilen = ["| Klassen nach | Rutschen 0: A / B / C | 0,1: A / B / C | 0,2: A / B / C |", "|---|---|---|---|"]
    for k, name in (("dichte", "Dichte"), ("abdeckung", "Abdeckung"), ("l0", "Lückenanteil L"), ("x0", "Austrittswahrscheinlichkeit X")):
        werte = []
        for p in C.P_WERTE:
            s = je_p[str(p)]["spannweiten"][k]
            c = E.zahl(s["c"]) if s["c"] is not None else "–"
            werte.append(f"{E.zahl(s['a'])} / {E.zahl(s['b']) if s['b'] is not None else '–'} / {c}" + (" (nur eine Klasse)" if s["c_klassen"] <= 1 else ""))
        zeilen.append(f"| {name} | " + " | ".join(werte) + " |")
    return "\n".join(zeilen)


def fachteil_rechnung():
    return """
**Was gerechnet wird.** Aus den Einträgen wird je Paar (Zelle, Richtung) gezählt: wie oft, wohin, mit welcher Belohnung. **Fitted Q Iteration** im Tabellenfall ist das wiederholte
Bellman-Update auf diesem Zählmodell: jeder belegte Wert wird zum Mittel aus Belohnung plus 0,99 mal dem besten Wert der Folgezelle; unbelegte Paare behalten den Startwert.
Weil das Update kontrahiert, konvergiert es, egal wie man anfängt. Anders gesagt: Batch-Q löst exakt das **Ersatz-Labyrinth aus den Zählungen**, in dem ein unbelegtes Paar
die Fahrt mit dem Startwert beendet (in der App wird dieses Ersatzproblem direkt gelöst). Gleichstände entscheidet ein fester Zufallsschlüssel je Paar, nie die Reihenfolge.

**Größen.** *Abdeckung*: Anteil der Paare der Zellen ohne das Ziel mit mindestens einem Eintrag. *Dichte*: N durch die Zahl dieser Paare (nominell, N ist die eingestellte Menge).
*gap* (Rückstand): (V\\*(Start) − V(Start)) / (V\\*(Start) − V_Zufall(Start)), exakt aus der Policy-Bewertung. *L* (Lückenanteil auf dem eigenen Weg): Anteil der Besuche der gelernten
Policy im **wahren** Labyrinth (400 Schritte) auf unbelegten Paaren. *X* (Austrittswahrscheinlichkeit): Wahrscheinlichkeit, dass die Policy **im Zählmodell** vom Start aus ein
unbelegtes Paar wählt, bevor sie das Ziel erreicht; sie lässt sich ohne das wahre Labyrinth berechnen.

**Von Hand mitrechnen.** Ein Gang mit drei Zellen und dem Ziel dahinter, ohne Rutschen, Abzinsung 0,9, jeder Schritt −1, der Schritt ins Ziel +1. Fünf Einträge: Osten aus Zelle 0, 1
und 2, Westen aus Zelle 1, Norden aus Zelle 2 (bleibt stehen): Abdeckung 5 von 12. Mit Startwert 0 sehen die nie probierten Richtungen besser aus als die belegten: die Policy bleibt
in Zelle 0 an der Wand stehen, ihr Rückstand ist 3457/2457 = 1,41. Zählen unbelegte Richtungen wie der schlechtestmögliche Ausgang (in diesem Gang −10, in der App −100), fährt sie dreimal nach Osten: Rückstand 0.
"""


LITERATUR = """
**Einordnung in die Literatur:**

* Ernst, Geurts und Wehenkel (2005, *JMLR* 6, 503–556; Abschnitt 3) beschreiben **Fitted Q Iteration** als Folge überwachter Regressionsaufgaben auf gespeicherten Übergängen.
* Fujimoto, Meger und Precup (2019, *ICML*; Abschnitt 4.1, Satz 1) zeigen den **Extrapolationsfehler**: auch im Tabellenfall lernt Q-Learning auf festen Daten den Wert eines Ersatz-MDP aus den Zählungen (hier: eines Ersatz-Labyrinths).
* Levine, Kumar, Tucker und Fu (2020, Übersichtsarbeit; Abschnitt 2.4) nennen die **Verteilungsverschiebung** (distributional shift) als eine zentrale Schwierigkeit des Lernens aus festen Daten.
* Jin, Yang und Wang (2021; Korollar 4.5) begrenzen den Verlust eines **pessimistischen** Verfahrens durch die Abdeckung der Fahrten der **optimalen** Policy (lineare MDPs). Das ist verwandt mit,
  aber nicht dasselbe wie die Lücke auf dem Weg der **gelernten** Policy, die hier gemessen wird.
* Rashidinejad und Ko-Autoren (2021; Definition 1) benutzen als Maß der Abdeckung eine **Konzentrierbarkeit**; „Abdeckung“ heißt hier dagegen nur der Anteil belegter Paare.
"""


MATHE = r"""
**Lesehilfe.** Gegeben: Logdaten $D$ aus Übergängen $(s, a, r, s')$. Gesucht: eine Policy $\pi$, die vom Start aus möglichst viel Belohnung sammelt, obwohl man das Labyrinth nicht kennt.

| Symbol | Bedeutung |
|---|---|
| $s, a$ | Zelle und Richtung (ein **Paar**) |
| $n(s,a)$ | Zahl der Einträge zum Paar |
| $\hat P(s' \mid s,a),\ \hat r(s,a)$ | Anteil der Folgezellen und mittlere Belohnung aus den Einträgen |
| $\gamma = 0{,}99$ | Abzinsung |
| $q_0 = 0$ | Startwert der Paare ohne Eintrag |
| $V^*, V^\pi$ | exakter bester Wert und Wert der Policy am Start |

**Lernen (Fitted Q Iteration im Zählmodell):**

$$Q_{k+1}(s,a) = \begin{cases} \hat r(s,a) + \gamma \sum_{s'} \hat P(s' \mid s,a)\, \max_{a'} Q_k(s',a') & \text{falls } n(s,a) > 0 \\ q_0 & \text{falls } n(s,a) = 0 \end{cases}$$

mit $Q_0 = q_0$ und dem Wert 0 in der Zielzelle. $\pi(s) \in \arg\max_a Q_\infty(s,a)$.

**Unbelegtes zählt −100:** Paare mit $n(s,a) = 0$ erhalten den kleinstmöglichen Wert $-1/(1-\gamma) = -100$ statt $q_0$. Belegte Paare ohne Weg ins Ziel haben denselben Wert; unter gleichauf liegenden Paaren entscheidet ein fester Zufallsschlüssel, auch zugunsten eines unbelegten.

**Rückstand:** $\mathrm{gap}(\pi) = \dfrac{V^*(\text{Start}) - V^\pi(\text{Start})}{V^*(\text{Start}) - V^{\text{Zufall}}(\text{Start})}$.

**Austrittswahrscheinlichkeit:** Mit $G = \{s \ne \text{Ziel} : n(s, \pi(s)) = 0\}$ ist $X = \Pr_{\hat P, \pi}(\text{Start} \to G \text{ vor dem Ziel})$. $x$ ist die kleinste nichtnegative Lösung von
$x(s) = \sum_{s' \in G} \hat P(s' \mid s,\pi(s)) + \sum_{s' \notin G} \hat P(s' \mid s,\pi(s))\, x(s')$ für $s \notin G \cup \{\text{Ziel}\}$, mit $x(\text{Ziel}) = 0$ und $X = 1$, falls der Start in $G$ liegt.
"""
