"""Aus den Rohzeilen der Messreihe (daten/ldl_roh.csv) werden alle Tabellen von ldl_tabelle.json. Nur numpy.

Einheit ist das Labyrinth: je (Rutschen p, Datenart, N) ein Datensatz pro Labyrinth, die 28 Datensätze eines Labyrinths sind nicht unabhängig.
Zellenmittel, Standardfehler und Anteile sind über die Labyrinthe gebildet; Zählungen "Datensätze" sagen, dass es Zellen sind, nicht Labyrinthe."""

import csv

import numpy as np

import ldl_constants as C

SPALTEN = ("p", "art", "n", "labyrinth", "n_ist", "abdeckung", "dichte", "opt_abdeckung", "gap0", "gap1", "l0", "luni0", "x0", "l1", "x1")
KENNZAHLEN = ("abdeckung", "dichte", "opt_abdeckung", "l0", "luni0", "x0")

ABD_GRENZEN = (0.0, 0.5, 0.7, 0.8, 0.9, 0.95, 1.01)
# Klassen für die Spannweiten: (Grenzen, unten offen?)
KLASSEN = {
    "dichte": ((0.0, 12.0, 50.0, 100.0, 1000.0), False),
    "abdeckung": (ABD_GRENZEN, False),
    "l0": ((-1.0, 0.0, 0.1, 0.5, 1.01), True),
    "x0": ((-1.0, 0.0, 0.1, 0.5, 1.01), True),
}
MIN_JE_ART = 5


def zeile(p, art, n, labyrinth, erg):
    """Ergebnis eines Datensatzes als Rohzeile."""
    return dict(p=p, art=art, n=n, labyrinth=labyrinth, n_ist=erg.n_ist, abdeckung=erg.abdeckung, dichte=erg.dichte,
                opt_abdeckung=erg.opt_abdeckung, gap0=erg.gap0, gap1=erg.gap1, l0=erg.l0, luni0=erg.luni0, x0=erg.x0, l1=erg.l1, x1=erg.x1)


def schreibe_csv(pfad, zeilen):
    with open(pfad, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(SPALTEN)
        for z in zeilen:
            w.writerow([z[s] if s in ("art",) else (str(int(z[s])) if s in ("n", "labyrinth", "n_ist") else repr(float(z[s]))) for s in SPALTEN])


def lese_csv(pfad):
    with open(pfad, encoding="utf-8", newline="") as f:
        out = []
        for r in csv.DictReader(f):
            z = {}
            for s in SPALTEN:
                z[s] = r[s] if s == "art" else (int(r[s]) if s in ("n", "labyrinth", "n_ist") else float(r[s]))
            out.append(z)
    return out


def _spalten(zeilen):
    return {s: np.array([z[s] for z in zeilen]) for s in SPALTEN}


def mittel_se(x):
    """Mittel und Standardfehler (ddof = 1); ein einzelner Wert hat keinen Standardfehler."""
    x = np.asarray(x, dtype=float)
    se = float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan")
    return float(x.mean()), se


def raenge(x):
    """Ränge ab 1, gleiche Werte bekommen den Durchschnittsrang."""
    x = np.asarray(x, dtype=float)
    ordnung = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[ordnung] = np.arange(1, len(x) + 1)
    _, inv, anz = np.unique(x, return_inverse=True, return_counts=True)
    summe = np.bincount(inv, weights=r)
    return summe[inv] / anz[inv]


def spearman(x, y):
    """Rangkorrelation; nan, wenn eine Reihe konstant ist."""
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return float("nan")
    a, b = raenge(x), raenge(y)
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def _nan_mittel_se(v):
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    return mittel_se(v)


def zellen(d):
    """{art: [je N ein Eintrag]} für ein p."""
    out = {}
    for art in C.ARTEN:
        liste = []
        for n in C.N_STUFEN:
            m = (d["art"] == art) & (d["n"] == n)
            g, g_se = mittel_se(d["gap0"][m])
            g1, g1_se = mittel_se(d["gap1"][m])
            liste.append(dict(
                n=n, labyrinthe=int(m.sum()), gap=g, gap_se=g_se, gap_median=float(np.median(d["gap0"][m])),
                gut=int((d["gap0"][m] < C.SCHWELLE_GUT).sum()), abdeckung=float(d["abdeckung"][m].mean()), dichte=float(d["dichte"][m].mean()),
                l=float(d["l0"][m].mean()), x=float(d["x0"][m].mean()), gap_tau1=g1, gap_tau1_se=g1_se,
                gut_tau1=int((d["gap1"][m] < C.SCHWELLE_GUT).sum()),
            ))
        out[art] = liste
    return out


def rang(d):
    """Rangkorrelation mit dem gap: je Labyrinth über 28 Datensätze ("je_labyrinth") bzw. je (Labyrinth, Datenart) über N ("in_art"),
    jeweils Mittel und Standardfehler über die Labyrinthe."""
    labs = np.unique(d["labyrinth"])
    out = {}
    for k in KENNZAHLEN:
        je, inart = [], []
        for lab in labs:
            m = d["labyrinth"] == lab
            je.append(spearman(d[k][m], d["gap0"][m]))
            v = np.array([spearman(d[k][m & (d["art"] == a)], d["gap0"][m & (d["art"] == a)]) for a in C.ARTEN])
            inart.append(np.nanmean(v) if np.isfinite(v).any() else np.nan)
        a, a_se = _nan_mittel_se(je)
        b, b_se = _nan_mittel_se(inart)
        out[k] = dict(je_labyrinth=a, je_labyrinth_se=a_se, in_art=b, in_art_se=b_se)
    return out


def abdeckungsklassen(d):
    """Mittlerer gap je Abdeckungsklasse und Datenart (Mittel über Datensätze, mit Anzahl)."""
    out = []
    for lo, hi in zip(ABD_GRENZEN[:-1], ABD_GRENZEN[1:]):
        m = (d["abdeckung"] >= lo) & (d["abdeckung"] < hi)
        eintrag = dict(von=lo, bis=min(hi, 1.0), art={})
        for a in C.ARTEN:
            s = m & (d["art"] == a)
            eintrag["art"][a] = dict(gap=float(d["gap0"][s].mean()) if s.any() else None, datensaetze=int(s.sum()))
        out.append(eintrag)
    return out


def warnung(d):
    """Zählungen (Datensätze) zu L, X und Abdeckung; "gut" = gap < 0,05."""
    bedingungen = {
        "L = 0": d["l0"] <= 0, "L > 0": d["l0"] > 0, "L > 0,5": d["l0"] > 0.5,
        "X = 0": d["x0"] <= 0, "X <= 0,05": d["x0"] <= 0.05, "X > 0,05": d["x0"] > 0.05,
        "0 < X < 0,5": (d["x0"] > 0) & (d["x0"] < 0.5), "X >= 0,5": d["x0"] >= 0.5, "Abdeckung >= 0,95": d["abdeckung"] >= 0.95,
    }
    gut = d["gap0"] < C.SCHWELLE_GUT
    out = {"datensaetze": int(len(gut)), "gut": int(gut.sum()), "bedingungen": {}}
    for name, m in bedingungen.items():
        if not m.any():
            out["bedingungen"][name] = dict(datensaetze=0, gut=0, schlecht_ab_02=0, groesster_gap=None, mittlerer_gap=None, labyrinthe=0)
            continue
        g = d["gap0"][m]
        out["bedingungen"][name] = dict(datensaetze=int(m.sum()), gut=int((g < C.SCHWELLE_GUT).sum()), schlecht_ab_02=int((g >= 0.2).sum()),
                                        groesster_gap=float(g.max()), mittlerer_gap=float(g.mean()), labyrinthe=int(len(np.unique(d["labyrinth"][m]))))
    return out


def beschraenkung(d):
    """Unbelegtes zählt -100 (tau = 1): wie oft gap unter 0,05, wie oft X = 0."""
    return dict(datensaetze=int(len(d["gap1"])), gut=int((d["gap1"] < C.SCHWELLE_GUT).sum()), mittlerer_gap=float(d["gap1"].mean()),
                x_null=int((d["x1"] <= 0).sum()))


def quantilklassen(x, k=4):
    """Klassennummer 0..k-1 nach den Quantilen der Ränge (doppelte Grenzen entfallen)."""
    r = raenge(x)
    grenzen = np.unique(np.quantile(r, np.linspace(0, 1, k + 1)))
    if len(grenzen) < 2:
        return np.zeros(len(r), dtype=int)
    return np.clip(np.searchsorted(grenzen, r, side="left") - 1, 0, len(grenzen) - 2)


def _spannweite(d, m, min_arten):
    v = [d["gap0"][m & (d["art"] == a)].mean() for a in C.ARTEN if (m & (d["art"] == a)).sum() >= MIN_JE_ART]
    return max(v) - min(v) if len(v) >= min_arten else float("nan")


def _nanmittel(v):
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    return (float(v.mean()) if len(v) else None), int(len(v))


def spannweiten(d):
    """Mittlere Spannweite der Datenarten (mittlerer gap) innerhalb einer Klasse, je Kennzahl in drei Klassenbildungen:
    A feste Klassen mit mindestens zwei Arten, B dieselben mit allen vier Arten, C vier Quantilklassen (mit ihrer Klassenzahl)."""
    out = {}
    for k, (gr, offen) in KLASSEN.items():
        kl = [((d[k] > lo) & (d[k] <= hi)) if offen else ((d[k] >= lo) & (d[k] < hi)) for lo, hi in zip(gr[:-1], gr[1:])]
        a, a_n = _nanmittel([_spannweite(d, m, 2) for m in kl])
        b, b_n = _nanmittel([_spannweite(d, m, 4) for m in kl])
        q = quantilklassen(d[k])
        c, c_n = _nanmittel([_spannweite(d, q == i, 2) for i in np.unique(q)])
        out[k] = dict(a=a, a_klassen=a_n, b=b, b_klassen=b_n, c=c, c_klassen=c_n)
    return out


def tabellen(zeilen):
    """Alle Tabellen je p (Schlüssel "0.0", "0.1", "0.2")."""
    alle = _spalten(zeilen)
    out = {}
    for p in C.P_WERTE:
        m = alle["p"] == p
        d = {s: v[m] for s, v in alle.items()}
        dichte_werte = [len(np.unique(d["dichte"][d["labyrinth"] == lab])) for lab in np.unique(d["labyrinth"])]
        abd_werte = [len(np.unique(d["abdeckung"][d["labyrinth"] == lab])) for lab in np.unique(d["labyrinth"])]
        out[str(p)] = dict(
            datensaetze=int(m.sum()), labyrinthe=int(len(np.unique(d["labyrinth"]))), zellen=zellen(d), rang=rang(d),
            abdeckungsklassen=abdeckungsklassen(d), warnung=warnung(d), tau1=beschraenkung(d), spannweiten=spannweiten(d),
            verschiedene_werte=dict(dichte_min=min(dichte_werte), dichte_max=max(dichte_werte), abdeckung_min=min(abd_werte), abdeckung_max=max(abd_werte)),
        )
    return out
