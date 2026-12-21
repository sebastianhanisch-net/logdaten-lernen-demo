"""Eigenschaften, die für jede Ziehung gelten müssen."""

import numpy as np
import pytest

import ldl_evaluation as E
import rw_logdaten as L

FAELLE = [(100, 701, 0.0), (103, 722, 0.1), (107, 750, 0.2), (908, 3001, 0.1)]


@pytest.mark.parametrize("welt,seed,p", FAELLE)
def test_rueckstand_der_optimalen_und_der_zufaelligen_politik(welt, seed, p):
    inst = E.welt(welt, p)
    assert abs(inst.gap(inst.pistar)) < 1e-9
    assert abs(inst.gap(inst.zufall) - 1.0) < 1e-9


@pytest.mark.parametrize("welt,seed,p", FAELLE)
@pytest.mark.parametrize("art", L.DATENLAGEN)
def test_rueckstand_nicht_negativ_und_anteile_im_bereich(welt, seed, p, art):
    inst = E.welt(welt, p)
    D = L.daten(inst, art, 2000, seed)
    erg = E.auswerten(inst, D, L.prioritaet(inst, seed), art, 2000)
    for g in (erg.gap0, erg.gap1):
        assert g >= -1e-9
    for w in (erg.abdeckung, erg.l0, erg.luni0, erg.x0, erg.l1, erg.x1, erg.opt_abdeckung):
        assert -1e-12 <= w <= 1 + 1e-12
    assert erg.n_ist >= 2000


@pytest.mark.parametrize("art", L.DATENLAGEN)
def test_mehr_daten_nehmen_keine_belege_weg(art):
    inst = E.welt()
    voll = L.daten(inst, art, 20000, 3001)
    vorher = np.zeros((inst.S, 4))
    for n in (500, 1000, 2000, 5000, 10000, 20000):
        jetzt = L.zaehlmodell(inst, L.kuerze(voll, n))["n"]
        assert (jetzt >= vorher).all()
        vorher = jetzt


@pytest.mark.parametrize("art", L.DATENLAGEN)
def test_gekuerzte_daten_sind_wie_direkt_erzeugte(art):
    inst = E.welt()
    a = L.kuerze(L.daten(inst, art, 20000, 3001), 1000)
    b = L.daten(inst, art, 1000, 3001)
    assert L.pruefsumme(a, n=10**9) == L.pruefsumme(b, n=10**9)


def test_volle_belege_ohne_luecke():
    """Sind alle Paare belegt, sind L und X null und beide Verfahren liefern dieselbe Politik."""
    inst = E.welt()
    M = L.zaehlmodell(inst, L.daten(inst, "zufall", 50000, 3001))
    if not (M["n"][inst.nz] > 0).all():
        pytest.skip("diese Ziehung belegt nicht alle Paare")
    prio = L.prioritaet(inst, 3001)
    pi0 = L.plane(inst, M, prio)[0]
    pi1 = L.plane(inst, M, prio, tau=1, unseen="falle")[0]
    assert L.austritt(inst, M, pi0) == 0.0 and L.luecken(inst, M, pi0)["L"] == 0.0
    assert abs(inst.gap(pi0) - inst.gap(pi1)) < 1e-8


@pytest.mark.parametrize("art", L.DATENLAGEN)
def test_eine_einzige_fahrt_bricht_nichts(art):
    inst = E.welt()
    D = L.daten(inst, art, 1, 3001)
    assert D["s"].shape[0] == 1
    erg = E.auswerten(inst, D, L.prioritaet(inst, 3001), art, 500)
    assert np.isfinite(erg.gap0) and np.isfinite(erg.gap1)


@pytest.mark.parametrize("welt,seed,p", FAELLE)
@pytest.mark.parametrize("art,n", [("experte", 2000), ("zufall", 1000), ("mix", 5000)])
def test_x_ist_genau_dann_null_wenn_keine_luecke_erreichbar_ist(welt, seed, p, art, n):
    """X = 0 genau dann, wenn die Policy im geschätzten Modell von keinem erreichbaren Zustand aus ein Paar ohne Beleg wählt (Breitensuche)."""
    inst = E.welt(welt, p)
    M = L.zaehlmodell(inst, L.daten(inst, art, n, seed))
    pi = L.plane(inst, M, L.prioritaet(inst, seed))[0]
    offen, gesehen, luecke = [inst.welt.start], {inst.welt.start}, False
    while offen:
        s = offen.pop()
        if inst.welt.endzustand[s]:
            continue
        if M["n"][s, pi[s]] == 0:
            luecke = True
            continue
        for t in np.flatnonzero(M["P"][s, pi[s]] > 0):
            if int(t) not in gesehen:
                gesehen.add(int(t))
                offen.append(int(t))
    x = L.austritt(inst, M, pi)
    assert (x > 0) == luecke, x
    assert x <= 1 + 1e-12


def _ziel_ueber_belegte(inst, M, von):
    """Gibt es von `von` aus über irgendwelche belegten Richtungen einen Weg ins Ziel (im Zählmodell)?"""
    offen, gesehen = [von], {von}
    while offen:
        s = offen.pop()
        if s == inst.welt.ziel:
            return True
        for a in range(4):
            if M["n"][s, a] > 0:
                for t in np.flatnonzero(M["P"][s, a] > 0):
                    if int(t) not in gesehen:
                        gesehen.add(int(t))
                        offen.append(int(t))
    return False


@pytest.mark.parametrize("welt,seed,p", FAELLE)
@pytest.mark.parametrize("art,n", [("zufall", 500), ("zufall", 2000), ("mix", 500), ("schlecht", 1000)])
def test_mit_schalter_wird_unbelegtes_nur_ohne_weg_ins_ziel_gewaehlt(welt, seed, p, art, n):
    """Der Satz unter dem Bild: Wählt die Policy trotz belegter Richtung eine unbelegte, führt auch keine belegte ins Ziel."""
    inst = E.welt(welt, p)
    M = L.zaehlmodell(inst, L.daten(inst, art, n, seed))
    pi = L.plane(inst, M, L.prioritaet(inst, seed), tau=1, unseen="falle")[0]
    for s in np.flatnonzero((M["n"].sum(axis=1) > 0) & inst.nz & (M["n"][np.arange(inst.S), pi] == 0)):
        assert not _ziel_ueber_belegte(inst, M, int(s)), int(s)


def test_gleiche_eingabe_gleiches_ergebnis():
    a = E.berechne("mix", 2000)[1]
    b = E.berechne("mix", 2000)[1]
    assert (a.pi0 == b.pi0).all() and abs(a.gap0 - b.gap0) < 1e-12 and (a.belege == b.belege).all()
