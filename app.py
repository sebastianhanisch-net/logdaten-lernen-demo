"""Aus Logdaten lernen: wo die Daten fehlen, fehlt auch das Urteil - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Erste Demo der Reihe „Offline-Reinforcement-Learning“. Ein Lagerroboter lernt aus einem festen Fahrtenbuch (Logdaten), ohne selbst zu fahren.
Was lernt er daraus, und wo lernt er nichts?

Lauffähig mit: streamlit run app.py
"""

import os

# BLAS auf einen Thread: muss vor dem ersten numpy-Import stehen (np.linalg.solve ist bei überbuchten Kernen sehr langsam).
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import streamlit as st  # noqa: E402

import ldl_constants as C  # noqa: E402
import ldl_evaluation as E  # noqa: E402
import ldl_plots as V  # noqa: E402
import ldl_texte as T  # noqa: E402
from ldl_layout import dunkles_design, kopf_css  # noqa: E402
from ldl_presets import (  # noqa: E402
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)

st.set_page_config(page_title="Aus Logdaten lernen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tabelle():
    return json.loads((Path(__file__).resolve().parent / "ldl_tabelle.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False, max_entries=40)
def _rechne(art, n):
    """Ein Datensatz im Beispiel-Labyrinth: (Ergebnis, Weg ohne Rutschen mit Ausgang für beide Policies)."""
    inst, erg = E.berechne(art, n)
    return erg, E.weg_ohne_rutschen(inst, erg.pi0), E.weg_ohne_rutschen(inst, erg.pi1)


@st.cache_resource(show_spinner=False)
def _welt():
    return E.welt()


TAB = _tabelle()

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in ldl_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📒 Aus Logdaten lernen: wo die Daten fehlen, fehlt auch das Urteil")
st.markdown(T.INTRO)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/logdaten-lernen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Lagerroboter soll den Weg zum Ziel lernen, darf aber nicht selbst fahren. Er hat nur das Fahrtenbuch früherer Fahrten und zählt darin, wohin jede Richtung geführt hat.

Für Richtungen, die nie im Buch stehen, weiß er nichts. Er setzt dort eine Null an, und das kann besser aussehen als alles, was er kennt.

Deshalb zählt nicht nur, wie dick das Buch ist, sondern wer es geschrieben hat: Wichtig ist, ob es die Stellen beschreibt, an die der Roboter später selbst gerät.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/logdaten-lernen-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Demo", expanded=True):
    st.markdown(T.aufbau())

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Beispiel zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    art = st.radio("Wer hat das Fahrtenbuch geschrieben?", list(C.ARTEN), format_func=C.ART_NAMEN.get, key="art",
                   help="Die Verhaltenspolitik, von der die Einträge stammen. Sie steht oben in „So funktioniert die Demo“.")
    n = st.select_slider("Menge (Übergänge N)", options=list(C.N_STUFEN), format_func=E.tausend, key="n",
                         help="Wie viele Einträge das Fahrtenbuch mindestens hat. Es besteht aus ganzen Fahrten, deshalb sind es meist etwas mehr.")

erg, weg0, weg1 = _rechne(art, int(n))
inst = _welt()
welt = inst.welt
paare = 4 * int(inst.nz.sum())
belegt = int((erg.belege[inst.nz] > 0).sum())

st.subheader("Was lernt der Roboter aus einem Fahrtenbuch, und wo lernt er nichts?")
st.caption(T.beispiel_hinweis(TAB["beispielwelt"]))

tab1, tab2, tab3 = st.tabs(["1 · Das Fahrtenbuch", "2 · Was daraus gelernt wird", "3 · Sechzig Labyrinthe"])

# --- Reiter 1 ---------------------------------------------------------------------------------------------------------------------------------
with tab1:
    st.markdown(f"**{C.ART_NAMEN[art]}:** {C.ART_BESCHREIBUNG[art]} Jede Zelle ist in vier Dreiecke geteilt, eines je Richtung; **gefüllt** heißt, "
                "es gibt mindestens einen Eintrag, **weiß** heißt, die Richtung steht nirgends im Buch.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Übergänge", E.tausend(erg.n_ist), help="Einträge im Fahrtenbuch.")
    m2.metric("Fahrten", E.tausend(erg.fahrten), help="Ganze Fahrten vom Start; jede endet im Ziel oder nach 64 Schritten.")
    m3.metric("Abdeckung", E.zahl(erg.abdeckung), help="Anteil der Paare aus Zelle und Richtung mit mindestens einem Eintrag (ohne die Zielzelle).")
    m4.metric("Dichte", E.zahl(erg.dichte, 1), help="Die eingestellte Menge N geteilt durch die Zahl der Paare: so viele Einträge je Paar wären es, wenn sie gleichmäßig verteilt wären.")
    st.plotly_chart(V.fahrtenbuch(welt, erg.belege), width="stretch", key="bild_fahrtenbuch", config={"displayModeBar": False})
    st.caption(f"{E.tausend(belegt)} von {E.tausend(paare)} Paaren sind belegt, {E.tausend(paare - belegt)} stehen nirgends im Buch. "
               "Mit der Maus über ein Dreieck sieht man die Zahl der Einträge.")

# --- Reiter 2 ---------------------------------------------------------------------------------------------------------------------------------
with tab2:
    st.markdown("Aus den Einträgen wird gezählt und **Fitted Q Iteration** gerechnet. Jeder Pfeil ist die gelernte Richtung; **rot** heißt, "
                "für genau diese Richtung in dieser Zelle gibt es keinen Eintrag.")
    nur = st.toggle(E.SCHALTER_NAME, key="nur_gesehen",
                    help="Jede Richtung ohne Eintrag zählt −100, so viel wie der schlechtestmögliche Ausgang. Das ist keine Sperre: Führt aus einer Zelle im Zählmodell "
                         "auch mit den belegten Richtungen kein Weg ins Ziel, stehen alle bei −100; dann entscheidet der Zufallsschlüssel und kann auch eine unbelegte wählen.")
    pi, (weg, ausgang) = (erg.pi1, weg1) if nur else (erg.pi0, weg0)
    gap, lueck, x = (erg.gap1, erg.l1, erg.x1) if nur else (erg.gap0, erg.l0, erg.x0)
    m1, m2, m3 = st.columns(3)
    m1.metric("Rückstand auf den besten Weg", E.zahl(gap, 3), help="0 = so gut wie der beste Weg, 1 = so schlecht wie zufällige Fahrten, über 1 noch schlechter. Mit Rutschen gerechnet. In den anderen Demos der Reihe heißt dieses Maß „gap“.")
    m2.metric("Lückenanteil auf dem Weg L", E.anteil_text(lueck), help="Anteil der Besuche der gelernten Policy im wahren Labyrinth, die auf ein Paar ohne Eintrag fallen. Das kennt nur die Demo.")
    m3.metric("Austrittswahrscheinlichkeit X", E.anteil_text(x), help="Wie wahrscheinlich tut die Policy nach dem aus den Logdaten geschätzten Modell etwas ohne Eintrag? Ohne das wahre Labyrinth berechenbar.")
    st.caption("X ist die Wahrscheinlichkeit, dass der Roboter nach dem aus den Logdaten geschätzten Modell etwas tut, wofür es keinen Beleg gibt; "
               "0 ist keine Garantie für einen guten Weg.")
    st.plotly_chart(V.politik(welt, erg.belege, pi, weg, ausgang), width="stretch", key="bild_politik", config={"displayModeBar": False})
    getattr(st, E.verdict_rueckstand(gap, ausgang)[0])(E.verdict_rueckstand(gap, ausgang)[1])
    art_satz, text_satz = E.verdict_luecke(lueck, x, erg.ziel1 if nur else erg.ziel0)
    getattr(st, art_satz)(text_satz)
    hinweise = ["Die grüne Linie ist der Weg der Policy vom Start, wenn kein Schritt abrutscht; der Rückstand dagegen ist mit 10 % Rutschen gerechnet."]
    if nur:
        rot = (erg.belege[np.arange(inst.S), pi] == 0) & inst.nz
        leere = int(((erg.belege.sum(axis=1) == 0) & inst.nz).sum())
        hinweise.append(E.satz_rote_pfeile(int(rot.sum()), leere))
        hinweise.append(f"Ohne den Schalter: Rückstand {E.zahl(erg.gap0, 3)}.")
    st.caption(" ".join(hinweise))

# --- Reiter 3 ---------------------------------------------------------------------------------------------------------------------------------
with tab3:
    st.markdown("Ein Labyrinth ist eine Anekdote. Hier dieselbe Rechnung für **60 Labyrinthe**, vier Datenarten und sieben Mengen, vorgerechnet. "
                "Jeder Punkt ist ein Mittel über die 60 Labyrinthe (Balken: Standardfehler), je Datenart eine Linie mit einem Punkt je Menge N.")
    c1, c2 = st.columns(2)
    x_achse = c1.radio("Aufgetragen gegen", list(C.X_ACHSEN), format_func=C.X_NAMEN.get, key="x_achse", horizontal=True)
    p_mess = c2.radio("Rutschen", list(C.P_WERTE), format_func=lambda v: f"{100 * v:.0f} %", key="p_mess", horizontal=True,
                      help="Die Messreihe gibt es für 0 %, 10 % und 20 % Rutschen. Die Reiter 1 und 2 rechnen mit 10 %.")
    tab_p = TAB["je_p"][str(float(p_mess))]
    zeilen = {a: next(e["gap"] for e in tab_p["zellen"][a] if e["n"] == 2000) for a in C.ARTEN}
    art_satz, text_satz = E.verdict_hook(zeilen)
    getattr(st, art_satz)(f"Gleich viele Übergänge (je 2 000, Rutschen {100 * p_mess:.0f} %), sehr verschiedene Ergebnisse. " + text_satz)
    st.plotly_chart(V.kurven(tab_p, x_achse), width="stretch", key="bild_kurven", config={"displayModeBar": False})
    st.markdown(T.kurven_hinweis(x_achse, tab_p, float(p_mess)))
    st.markdown(T.kernsatz(tab_p))

sync_query_params({"art": art, "n": int(n), "nur_gesehen": nur, "x_achse": x_achse, "p_mess": float(p_mess)})

st.markdown("---")
st.markdown(f"**Und warum ist die Lücke so teuer?** Was der Roboter über Paare ohne Eintrag annimmt, bestimmt der Startwert. Darum geht es in der Demo "
            f"[Die Lücke in den Logdaten]({T.NAECHSTE_DEMO}). Einfach die häufigste Richtung je Zelle nachzuahmen, ist eine andere Antwort: Sie steht in der Demo "
            f"[Verhaltensklonen]({T.KLONEN}) und im Vergleich der Demo [Kopieren oder die Belohnung lesen?]({T.DATENQUALITAET}).")

with st.expander("🔬 Fachteil: Rechnung, Messreihe, Literatur"):
    st.markdown(T.fachteil_rechnung())
    st.markdown("**Rangkorrelation (Spearman) mit dem Rückstand**, je Labyrinth über 28 Datensätze (vier Datenarten, sieben Mengen), Mittel über 60 Labyrinthe; "
                "in Klammern: nur innerhalb einer Datenart über die sieben Mengen.")
    st.markdown(T.rang_tabelle(TAB["je_p"]))
    w = TAB["je_p"]["0.1"]["warnung"]["bedingungen"]["X = 0"]
    st.markdown(f"**Warnzahlen** (Datensätze mit Rückstand unter 0,05 von allen Datensätzen, die die Bedingung erfüllen; Einheit Datensatz, nicht Labyrinth). Die Grenze 0,05 für "
                f"„gut“ ist eine eigene Setzung, kein Literaturwert. Die Warnschwelle X ≤ 0,05 in der Tabelle wurde nachträglich an einer früheren Messung mit anderen "
                f"Labyrinthen gewählt und hier an neuen Daten geprüft. **X = 0 ist keine Garantie:** bei Rutschen 10 % haben {w['datensaetze'] - w['gut']} von "
                f"{w['datensaetze']} Datensätzen mit X = 0 trotzdem einen Rückstand ab 0,05.")
    st.markdown(T.warn_tabelle(TAB["je_p"]))
    st.markdown("**Rückstand nach Abdeckungsklasse und Datenart** (Rutschen 10 %; Mittel über Datensätze, in Klammern deren Zahl):")
    st.markdown(T.klassen_tabelle(TAB["je_p"]["0.1"]))
    st.markdown("**Wie weit liegen die Datenarten innerhalb einer Klasse auseinander?** Mittlere Spannweite des mittleren Rückstands über die Datenarten; "
                "A: feste Klassen, ab zwei Datenarten; B: dieselben, nur Klassen mit allen vier; C: bis zu vier Klassen nach Rang, gleiche Werte bleiben zusammen "
                "(bei L sind es deshalb drei, bei X zwei, ohne Rutschen eine). In jeder Klasse zählt eine Datenart erst ab 5 Datensätzen.")
    st.markdown(T.spann_tabelle(TAB["je_p"]))
    t = TAB["je_p"]["0.1"]["tau1"]
    st.markdown(f"**{E.SCHALTER_NAME}** (Rutschen 10 %): Rückstand unter 0,05 in {E.tausend(t['gut'])} von {E.tausend(t['datensaetze'])} Datensätzen. "
                f"X ist dort fast immer 0 ({E.tausend(t['x_null'])} Datensätze); das sagt nichts über die Güte, weil unbelegte Richtungen −100 zählen.")
    st.markdown(T.LITERATUR)

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(T.GRENZEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/logdaten-lernen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Logdaten $D$ aus Übergängen: Zelle, Richtung, Belohnung, nächste Zelle. Gesucht ist eine Policy, also je Zelle eine Richtung, die vom Start aus möglichst viel Belohnung sammelt.

| Symbol | Bedeutung |
|---|---|
| $n(s,a)$ | Zahl der Einträge zur Richtung $a$ in Zelle $s$ |
| $\hat P, \hat r$ | Anteil der Folgezellen und mittlere Belohnung aus den Einträgen |
| $q_0 = 0$ | Startwert der Paare ohne Eintrag |
| gap | 0 = so gut wie der beste Weg, 1 = so schlecht wie zufällige Fahrten |
| $X$ | Wahrscheinlichkeit im Zählmodell, dass die Policy ein Paar ohne Eintrag wählt, bevor sie das Ziel erreicht |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/logdaten-lernen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.MATHE)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
