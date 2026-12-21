"""Messreihe der Demo neu rechnen.

Aufruf (im Demo-Ordner):
    python tools/ldl_messen.py roh 0.1      # Rohzeilen für Rutschen 0,1 -> daten/ldl_roh_0.1.csv (ebenso 0.0 und 0.2)
    python tools/ldl_messen.py tabelle      # daten/ldl_roh.csv und ldl_tabelle.json aus den drei Teildateien

Aufbau: 60 Labyrinthe (100 bis 159), Daten-Seed 7 * Labyrinth + 1, vier Datenarten, sieben Mengen, je Rutschen 0 / 0,1 / 0,2.
Jeder Lauf prüft nebenbei: das Zählmodell gegen eine zeilenweise Zählung (alle Datensätze), Batch-Q gegen eine Iteration bis zur Konvergenz und
X gegen 16 384 Einzelschritte (Labyrinthe 100 und 101). Am Ende steht "GESAMT: n Prüfungen, m Fehler"."""

import os
import sys

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"

import json  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ldl_auswertung as A  # noqa: E402
import ldl_constants as C  # noqa: E402
import ldl_evaluation as E  # noqa: E402
import rw_logdaten as L  # noqa: E402

DATEN = ROOT / "daten"
PRUEF = [0, 0]


def pruefe(ok, text):
    PRUEF[0] += 1
    if not ok:
        PRUEF[1] += 1
        print("FEHLER", text, flush=True)


def zaehle_zeilenweise(D, S):
    """Belege je Paar, Zeile für Zeile über die Logdatei gezählt (zweiter Rechenweg)."""
    n = np.zeros((S, 4))
    s, a, _, _ = L.flach(D)
    for i in range(len(s)):
        n[s[i], a[i]] += 1
    return n


def roh(p):
    zeilen = []
    t0 = time.time()
    for lab in C.MESS_WELTEN:
        inst = E.welt(lab, p)
        sd = C.daten_seed(lab)
        prio = L.prioritaet(inst, sd)
        for art in C.ARTEN:
            voll = L.daten(inst, art, max(C.N_STUFEN), sd)
            for n in C.N_STUFEN:
                D = L.kuerze(voll, n)
                erg = E.auswerten(inst, D, prio, art, n)
                zeilen.append(A.zeile(p, art, n, lab, erg))
                pruefe(np.array_equal(erg.belege, zaehle_zeilenweise(D, inst.S)), f"Zählung {art} {n} {lab}")
                if lab < 102:
                    M = L.zaehlmodell(inst, D)
                    q = L.fitted_q(inst, M, q0=0.0)["Q"]
                    pruefe(abs(inst.gap(L.politik_aus_q(q, prio)) - erg.gap0) < 1e-8, f"Batch-Q gegen Iteration {art} {n} {lab}")
                    for pi, x in ((erg.pi0, erg.x0), (erg.pi1, erg.x1)):
                        pruefe(abs(L.austritt(inst, M, pi, schritte=True) - x) < 1e-9, f"X gegen Einzelschritte {art} {n} {lab}")
        if lab % 10 == 9:
            print(f"p={p} Labyrinth {lab} fertig, {time.time() - t0:.0f} s", flush=True)
    DATEN.mkdir(exist_ok=True)
    A.schreibe_csv(DATEN / f"ldl_roh_{p}.csv", zeilen)
    print(f"GESAMT: {PRUEF[0]} Prüfungen, {PRUEF[1]} Fehler (p={p}, {time.time() - t0:.0f} s)")


def beispielwelt():
    """Das Labyrinth der App: jedes Preset mit fünf Daten-Seeds und die Einordnung unter den Vergleichswelten."""
    presets = {}
    for name, pr in C.PRESETS.items():
        werte = [E.berechne(pr["art"], pr["n"], seed_daten=sd)[1] for sd in C.PRUEF_SEEDS]
        presets[name] = dict(art=pr["art"], n=pr["n"], seeds=list(C.PRUEF_SEEDS), gap=[w.gap0 for w in werte], gap_tau1=[w.gap1 for w in werte],
                             abdeckung=[w.abdeckung for w in werte], x=[w.x0 for w in werte], l=[w.l0 for w in werte])
    typ = {}
    for name, (art, n) in {"experte_20000": ("experte", 20000), "zufall_2000": ("zufall", 2000)}.items():
        g = {s: E.berechne(art, n, seed_welt=s, mit_tau1=False)[1].gap0 for s in C.TYP_WELTEN}
        v = np.array(list(g.values()))
        typ[name] = dict(welten=len(v), median=float(np.median(v)), gap_908=g[C.SEED_WELT], rang_908=int((v < g[C.SEED_WELT]).sum()) + 1)
    inst = E.welt()
    return dict(seed=C.SEED_WELT, daten_seed=C.SEED_DATEN, p=C.P_LIVE, zustaende=inst.S, presets=presets, einordnung=typ)


def tabelle():
    zeilen = []
    for p in C.P_WERTE:
        zeilen += A.lese_csv(DATEN / f"ldl_roh_{p}.csv")
    A.schreibe_csv(DATEN / "ldl_roh.csv", zeilen)
    zeilen = A.lese_csv(DATEN / "ldl_roh.csv")
    out = dict(
        beschreibung="Messreihe: Labyrinthe 100 bis 159, Daten-Seed 7 * Labyrinth + 1, Rohzeilen in daten/ldl_roh.csv, neu rechnen mit tools/ldl_messen.py",
        je_p=A.tabellen(zeilen),
        beispielwelt=beispielwelt(),
    )
    with open(ROOT / "ldl_tabelle.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    for p in C.P_WERTE:
        (DATEN / f"ldl_roh_{p}.csv").unlink()
    print(f"geschrieben: {len(zeilen)} Rohzeilen, ldl_tabelle.json")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "roh":
        roh(float(sys.argv[2]))
    elif len(sys.argv) >= 2 and sys.argv[1] == "tabelle":
        tabelle()
    else:
        print(__doc__)
