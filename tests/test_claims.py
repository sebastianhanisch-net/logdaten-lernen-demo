"""Die Zahlen der README stehen in ldl_tabelle.json, die Tabellen folgen aus den Rohzeilen, die Rohzeilen aus dem Kern."""

import json
import math
from pathlib import Path

import pytest

import ldl_auswertung as A
import ldl_constants as C
import ldl_evaluation as E
import ldl_texte as T
import rw_logdaten as L

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
TAB = json.loads((ROOT / "ldl_tabelle.json").read_text(encoding="utf-8"))
P01 = TAB["je_p"]["0.1"]


def _zahl(x, stellen=2):
    return E.zahl(x, stellen)


def _n(x):
    return f"{x:,}".replace(",", " ")


def _norm(text):
    return text.replace(" ", " ")


def _in_readme(teil):
    assert _norm(teil) in _norm(README), teil


@pytest.mark.parametrize("art", C.ARTEN)
def test_tabelle_der_rueckstaende(art):
    werte = {e["n"]: e["gap"] for e in P01["zellen"][art]}
    _in_readme(f"| {C.ART_NAMEN[art]} | " + " | ".join(_zahl(werte[n]) for n in (500, 2000, 10000, 50000)) + " |")


@pytest.mark.parametrize("name,key", [("Dichte", "dichte"), ("Abdeckung", "abdeckung"), ("Lückenanteil L", "l0"), ("Austrittswahrscheinlichkeit X", "x0")])
def test_tabelle_der_rangkorrelationen(name, key):
    r = P01["rang"][key]
    _in_readme(f"| {name} | {_zahl(r['je_labyrinth'], 3)} | {_zahl(r['in_art'], 3)} |")


def test_spannweiten_warnzahlen_und_beschraenkung():
    s = P01["spannweiten"]
    _in_readme(f"um {_zahl(s['dichte']['a'])} (Klassen nach Dichte), {_zahl(s['abdeckung']['a'])} (nach Abdeckung), {_zahl(s['l0']['a'])} (nach L) "
               f"und {_zahl(s['x0']['a'])} (nach X)")
    x = P01["warnung"]["bedingungen"]["X = 0"]
    _in_readme(f"{_n(x['gut'])} von {_n(x['datensaetze'])} Datensätzen mit X = 0 haben einen Rückstand unter 0,05, {x['datensaetze'] - x['gut']} nicht; "
               f"der größte ist {_zahl(x['groesster_gap'])}.")
    l = P01["warnung"]["bedingungen"]["L > 0,5"]
    _in_readme(f"ist nur {l['gut']} von {l['datensaetze']} Datensätzen unter 0,05")
    t = P01["tau1"]
    _in_readme(f"liegen {_n(t['gut'])} von {_n(t['datensaetze'])} Datensätzen unter 0,05")


def test_aufbau_der_messreihe():
    _in_readme("60 Labyrinthe (Zufalls-Seeds 100 bis 159)")
    assert C.MESS_WELTEN == tuple(range(100, 160)) and C.daten_seed(100) == 701
    assert sum(TAB["je_p"][str(p)]["datensaetze"] for p in C.P_WERTE) == 5040
    _in_readme("5 040 Datensätze")


def test_beispiel_labyrinth_einordnung():
    typ = TAB["beispielwelt"]["einordnung"]
    _in_readme(f"auf Rang {typ['experte_20000']['rang_908']} und beim Zufallsfahrer mit 2 000 auf Rang {typ['zufall_2000']['rang_908']}")
    assert typ["experte_20000"]["welten"] == 30


def test_kernsatz_stimmt_mit_den_korrelationen_ueberein():
    """'Belege auf dem Weg ordnen über die Datenarten hinweg besser als die Dichte': bei jedem Rutschen; innerhalb einer Datenart nicht (10 und 20 %)."""
    for p in C.P_WERTE:
        r = TAB["je_p"][str(p)]["rang"]
        for k in ("l0", "x0"):
            assert abs(r[k]["je_labyrinth"]) > abs(r["dichte"]["je_labyrinth"]) + 0.2
            assert abs(r[k]["je_labyrinth"]) > abs(r["abdeckung"]["je_labyrinth"])
    for p in (0.1, 0.2):
        r = TAB["je_p"][str(p)]["rang"]
        for k in ("l0", "x0"):
            assert abs(r[k]["in_art"]) < max(abs(r["dichte"]["in_art"]), abs(r["abdeckung"]["in_art"]))
    assert _norm("besser als die mittlere Zahl je Paar") in _norm(T.kernsatz(P01))
    _in_readme("besser als die mittlere Zahl je Paar")


def test_texte_der_achsen_folgen_den_zahlen():
    assert "nicht besser" in T.kurven_hinweis("x", P01, 0.1)
    assert "Ohne Rutschen ordnet X auch" in T.kurven_hinweis("x", TAB["je_p"]["0.0"], 0.0)
    assert "nicht besser" in T.kurven_hinweis("x", TAB["je_p"]["0.2"], 0.2)


def test_je_datenart_experten_teils_besser_zufall_und_mischung_nicht():
    """'Im Mittel der vier Datenarten nicht besser; bei den Experten teils doch, bei Zufallsfahrer und Mischung nicht' (10 und 20 % Rutschen)."""
    zeilen = A.lese_csv(ROOT / "daten" / "ldl_roh.csv")

    def rang(p, art, k):
        werte = []
        for lab in C.MESS_WELTEN:
            z = [x for x in zeilen if x["p"] == p and x["art"] == art and x["labyrinth"] == lab]
            werte.append(abs(A.spearman([x[k] for x in z], [x["gap0"] for x in z])))
        return sum(w for w in werte if w == w) / sum(1 for w in werte if w == w)

    for p in (0.1, 0.2):
        teils_doch = []
        for art in C.ARTEN:
            andere = max(rang(p, art, "abdeckung"), rang(p, art, "dichte"))
            besser = [rang(p, art, k) > andere for k in ("l0", "x0")]
            if art in ("zufall", "mix"):
                assert not any(besser), (p, art)
            else:
                teils_doch += besser
        assert any(teils_doch) and not all(teils_doch), p


def test_klassen_c_wie_im_text_beschrieben():
    """'bei L sind es drei Klassen, bei X zwei (ohne Rutschen eine)'."""
    for p in C.P_WERTE:
        s = TAB["je_p"][str(p)]["spannweiten"]
        assert s["l0"]["c_klassen"] == 3
        assert s["x0"]["c_klassen"] == (1 if p == 0 else 2)


def test_beispiel_labyrinth_wie_vorgerechnet():
    """Die Live-Rechnung trifft die vorgerechneten Werte der Schnellstart-Einstellungen (Fahrten-Seed 3001)."""
    for name, p in TAB["beispielwelt"]["presets"].items():
        _, erg = E.berechne(p["art"], p["n"])
        assert p["seeds"][0] == 3001
        assert erg.gap0 == pytest.approx(p["gap"][0], abs=1e-6), name
        assert erg.abdeckung == pytest.approx(p["abdeckung"][0], abs=1e-12), name


def _vergleiche(a, b, pfad="je_p"):
    """Zwei verschachtelte Ergebnisse mit Toleranz vergleichen (Gleitkomma)."""
    if isinstance(a, dict):
        assert a.keys() == b.keys(), pfad
        for k in a:
            _vergleiche(a[k], b[k], f"{pfad}/{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), pfad
        for i, (x, y) in enumerate(zip(a, b)):
            _vergleiche(x, y, f"{pfad}/{i}")
    elif isinstance(a, float) and isinstance(b, float):
        assert (math.isnan(a) and math.isnan(b)) or a == pytest.approx(b, rel=1e-9, abs=1e-9), (pfad, a, b)
    else:
        assert a == b, (pfad, a, b)


def test_tabellen_folgen_aus_den_rohzeilen():
    zeilen = A.lese_csv(ROOT / "daten" / "ldl_roh.csv")
    assert len(zeilen) == 5040
    _vergleiche(json.loads(json.dumps(A.tabellen(zeilen))), TAB["je_p"])


@pytest.mark.slow
@pytest.mark.parametrize("p", C.P_WERTE)
def test_stichprobe_der_rohzeilen_neu_gerechnet(p):
    """Drei Labyrinthe je Rutschen, alle Datenarten, drei Mengen. Toleranz 1e-6: die Policy kann sich nur an Gleichständen unterscheiden,
    die der feste Schlüssel entscheidet."""
    zeilen = {(z["p"], z["art"], z["n"], z["labyrinth"]): z for z in A.lese_csv(ROOT / "daten" / "ldl_roh.csv")}
    for lab in (100, 129, 159):
        inst = E.welt(lab, p)
        prio = L.prioritaet(inst, C.daten_seed(lab))
        for art in C.ARTEN:
            voll = L.daten(inst, art, 50000, C.daten_seed(lab))
            for n in (500, 5000, 50000):
                erg = E.auswerten(inst, L.kuerze(voll, n), prio, art, n)
                z = zeilen[(p, art, n, lab)]
                assert erg.n_ist == z["n_ist"]
                for feld in ("abdeckung", "gap0", "gap1", "l0", "x0"):
                    assert getattr(erg, feld) == pytest.approx(z[feld], abs=1e-6), (p, art, n, lab, feld)
