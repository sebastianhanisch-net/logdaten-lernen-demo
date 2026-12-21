"""Rechnung für einen Datensatz (Live-Anzeige und Messreihe benutzen dieselben Funktionen) und die Sätze, die daraus werden.

Alles exakt außer den Logdaten selbst: V*, der Wert jeder Politik (und damit der Rückstand "gap"), L und X.

"tau = 1" (Schalter der App): Jedes Paar ohne Beleg zählt -100 (-1 / (1 - gamma), der schlechtestmögliche Ausgang). Das ist keine harte
Sperre: Führt aus einer Zelle auch mit den belegten Richtungen kein Weg ins Ziel, stehen alle gleichauf und der Zufallsschlüssel kann eine
unbelegte wählen."""

from dataclasses import dataclass

import numpy as np

import ldl_constants as C
import rw_logdaten as L
from rw_loeser import pfad


@dataclass(frozen=True)
class Ergebnis:
    """Kennzahlen eines Datensatzes; die Werte mit "1" gehören zur Politik, für die unbelegte Paare als schlechtester Ausgang zählen (tau = 1)."""
    art: str
    n_stufe: int
    n_ist: int                   # tatsächliche Übergänge (ganze Fahrten)
    fahrten: int
    belege: np.ndarray           # (S, 4) Belege je Paar
    abdeckung: float
    dichte: float                # nominell: N-Stufe durch die Zahl der Paare
    opt_abdeckung: float
    pi0: np.ndarray              # Politik von Batch-Q(0)
    gap0: float
    l0: float
    luni0: float
    x0: float
    pi1: np.ndarray              # Politik mit tau = 1
    gap1: float
    l1: float
    x1: float
    ziel0: bool                  # erreicht pi0 vom Start aus im Zählmodell das Ziel?
    ziel1: bool                  # ebenso pi1


def saubere_gap(g):
    """Gleitkommarauschen um 0 (auch -1e-16) entfernen, ehe gap verglichen oder gereiht wird."""
    return round(float(g), 9) + 0.0


def saubere_wahrscheinlichkeit(w):
    """Exakte 0 bleibt 0, jeder positive Wert bleibt positiv; nur das Rauschen wird gebügelt."""
    return max(round(float(w), 12), 1e-15) if w > 0 else 0.0


def welt(seed=C.SEED_WELT, p=C.P_LIVE):
    return L.Inst(C.ZEILEN, seed, p)


def ziel_im_modell(inst, M, pi):
    """Kann die Politik im Zählmodell vom Start aus das Ziel erreichen? Ein Paar ohne Beleg endet dort (Breitensuche)."""
    offen, gesehen = [inst.welt.start], {inst.welt.start}
    while offen:
        s = offen.pop()
        if s == inst.welt.ziel:
            return True
        for t in np.flatnonzero(M["P"][s, int(pi[s])] > 0):
            if int(t) not in gesehen:
                gesehen.add(int(t))
                offen.append(int(t))
    return False


def auswerten(inst, D, prio, art, n_stufe, mit_tau1=True):
    """Zählmodell, Batch-Q mit Startwert 0, dieselbe Rechnung mit "Unbelegtes zählt -100" (tau = 1) und alle Kennzahlen."""
    M = L.zaehlmodell(inst, D)
    pi0 = L.plane(inst, M, prio)[0]
    if mit_tau1:
        pi1 = L.plane(inst, M, prio, tau=1, unseen="falle")[0]
        gap1 = inst.gap(pi1)
        l1 = L.luecken(inst, M, pi1)["L"]
        x1 = L.austritt(inst, M, pi1)
    else:
        pi1, gap1, l1, x1 = pi0, float("nan"), float("nan"), float("nan")
    luecke = L.luecken(inst, M, pi0)
    return Ergebnis(
        art=art, n_stufe=int(n_stufe), n_ist=int(D["N"]), fahrten=int(D["s"].shape[0]), belege=M["n"],
        abdeckung=L.abdeckung(inst, M["n"]), dichte=L.dichte(inst, n_stufe), opt_abdeckung=L.opt_abdeckung(inst, M["n"]),
        pi0=pi0, gap0=saubere_gap(inst.gap(pi0)), l0=saubere_wahrscheinlichkeit(luecke["L"]), luni0=luecke["Luni"],
        x0=saubere_wahrscheinlichkeit(L.austritt(inst, M, pi0)),
        pi1=pi1, gap1=saubere_gap(gap1), l1=saubere_wahrscheinlichkeit(l1), x1=saubere_wahrscheinlichkeit(x1),
        ziel0=ziel_im_modell(inst, M, pi0), ziel1=ziel_im_modell(inst, M, pi1),
    )


def berechne(art, n_stufe, seed_daten=C.SEED_DATEN, seed_welt=C.SEED_WELT, p=C.P_LIVE, mit_tau1=True):
    """Ein Datensatz im Labyrinth seed_welt: Logdaten erzeugen und auswerten. Rückgabe (inst, Ergebnis)."""
    inst = welt(seed_welt, p)
    D = L.daten(inst, art, n_stufe, seed_daten)
    prio = L.prioritaet(inst, seed_daten)
    return inst, auswerten(inst, D, prio, art, n_stufe, mit_tau1)


def weg_ohne_rutschen(inst, pi):
    """Zustandsfolge der Politik, wenn kein Schritt abrutscht; Ausgang "ende" (Ziel) oder "kreis" (Schleife)."""
    return pfad(inst.welt, pi)


# ---------------------------------------------------------------- Sätze (reine Funktionen)

def zahl(x, stellen=2):
    """Dezimalkomma, echtes Minuszeichen, keine "-0,00"."""
    s = f"{x:.{stellen}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace(".", ",").replace("-", "−")


def tausend(n):
    """20007 -> "20 007" (schmales geschütztes Leerzeichen)."""
    return f"{int(n):,}".replace(",", " ")


def anteil_text(w):
    """Wahrscheinlichkeit als Zahl mit zwei Stellen; kleine positive Werte nicht als 0 ausgeben."""
    if w > 0 and w < 0.005:
        return "unter 0,01"
    if 0.995 <= w < 1:
        return "über 0,99"
    return zahl(w)


def verdict_rueckstand(gap, ausgang):
    """Satz zum Rückstand. ausgang: "ende" oder "kreis" (Weg ohne Rutschen)."""
    if gap < C.SCHWELLE_GUT:
        text = f"Rückstand {zahl(gap)}: die gelernte Policy ist fast so gut wie der beste Weg."
    elif gap < 1.0:
        text = f"Rückstand {zahl(gap)}: besser als zufällige Fahrten, aber spürbar schlechter als der beste Weg."
    else:
        text = f"Rückstand {zahl(gap)}: nicht besser als zufällige Fahrten."
    if ausgang == "kreis":
        text += " Ohne Rutschen käme sie nie ins Ziel: ihr Weg läuft in eine Schleife."
    return "info", text


SCHALTER_NAME = "Unbelegtes zählt −100"


def satz_rote_pfeile(rot, leere):
    """Hinweis unter dem Bild bei eingeschaltetem Schalter: rot = Zellen, deren Pfeil ohne Beleg ist; leere = Zellen ganz ohne Eintrag (in rot enthalten).
    In den übrigen roten Zellen stehen alle Richtungen gleichauf, weil auch keine belegte im Zählmodell ins Ziel führt."""
    if rot == 0:
        return "Mit dem Schalter bleibt hier kein Pfeil rot."
    uebrige = rot - leere
    text = "1 Pfeil bleibt rot: " if rot == 1 else f"{rot} Pfeile bleiben rot: "
    teile = []
    if leere:
        teile.append("1 Zelle hat gar keinen Eintrag" if leere == 1 else f"{leere} Zellen haben gar keinen Eintrag")
    if uebrige:
        wo = "in den übrigen Zellen" if leere else "in diesen Zellen"
        teile.append(f"{wo} führt auch keine belegte Richtung im Zählmodell ins Ziel, dort entscheidet der Zufallsschlüssel")
    return text + "; ".join(teile) + "."


def verdict_luecke(lueckenanteil, x, ziel_erreichbar=True):
    """Satz zu L und X (keine Ampel). ziel_erreichbar: erreicht die Policy das Ziel im geschätzten Modell?"""
    if x == 0:
        kopf = "Nach dem aus den Logdaten geschätzten Modell wählt die gelernte Policy vom Start aus nie ein Paar ohne Beleg (X = 0)."
        if not ziel_erreichbar:
            kopf += " Das Ziel erreicht sie in diesem Modell aber nicht."
    else:
        kopf = f"X ({anteil_text(x)}): Wahrscheinlichkeit, dass die gelernte Policy nach dem geschätzten Modell etwas tut, wofür es keinen Beleg gibt."
    if lueckenanteil == 0:
        mitte = " Auch im wahren Labyrinth, mit Rutschen, steht sie nie auf einem unbelegten Paar."
    else:
        mitte = f" Im wahren Labyrinth, mit Rutschen, entfällt ein Anteil von {anteil_text(lueckenanteil)} ihrer Besuche auf unbelegte Paare."
    schluss = " X = 0 ist keine Garantie für einen guten Weg." if x == 0 else ""
    return "info", kopf + mitte + schluss


def verdict_hook(zeilen):
    """zeilen: {art: mittlerer gap} für dieselbe Zahl der Übergänge; Satz mit der kleinsten und der größten Datenart."""
    beste = min(zeilen, key=zeilen.get)
    schlechteste = max(zeilen, key=zeilen.get)
    return "info", (
        f"Der mittlere Rückstand reicht von {zahl(zeilen[beste])} ({C.ART_NAMEN[beste]}) bis {zahl(zeilen[schlechteste])} ({C.ART_NAMEN[schlechteste]})."
    )
