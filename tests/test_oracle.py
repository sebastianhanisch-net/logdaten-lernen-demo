"""Gegenprüfung gegen einen zweiten, unabhängigen Rechenweg (eigene Schleifen, Monte Carlo, scipy)."""

import numpy as np
import pytest
from scipy import stats

import ldl_auswertung as A
import ldl_evaluation as E
import rw_logdaten as L
from rw_loeser import besuche

WELTEN = [(908, 3001, 0.1), (100, 701, 0.0), (101, 708, 0.2)]


def _daten(welt, seed, p, art="experte", n=2000):
    inst = E.welt(welt, p)
    D = L.daten(inst, art, n, seed)
    return inst, D, L.zaehlmodell(inst, D), L.prioritaet(inst, seed)


@pytest.mark.parametrize("welt,seed,p", WELTEN)
def test_fitted_q_im_wahren_modell_ergibt_die_politik_iteration(welt, seed, p):
    """Bekommt die Iteration das wahre Modell, muss sie V* und die optimalen Werte treffen."""
    inst = E.welt(welt, p)
    w = inst.welt
    M = dict(n=np.ones((inst.S, 4)), P=w.P.copy(), R=inst.bel.erwartet(w).copy())
    M["P"][w.endzustand] = 0.0
    M["R"][w.endzustand] = 0.0
    q = L.fitted_q(inst, M)["Q"]
    np.testing.assert_allclose(q[inst.nz], inst.qstar[inst.nz], rtol=0, atol=1e-9)
    assert abs(q[w.start].max() - inst.vstar) < 1e-9


@pytest.mark.parametrize("welt,seed,p", WELTEN)
@pytest.mark.parametrize("art", ["zufall", "schlecht"])
def test_zaehlmodell_gegen_zeilenweise_zaehlung(welt, seed, p, art):
    inst, D, M, _ = _daten(welt, seed, p, art)
    eintraege = {}
    s, a, r, s2 = L.flach(D)
    for i in range(len(s)):
        eintraege.setdefault((int(s[i]), int(a[i])), []).append((float(r[i]), int(s2[i])))
    for st in range(inst.S):
        for ak in range(4):
            liste = eintraege.get((st, ak), [])
            assert M["n"][st, ak] == len(liste)
            if liste:
                assert abs(M["R"][st, ak] - sum(x for x, _ in liste) / len(liste)) < 1e-12
                for ziel in {z for _, z in liste}:
                    assert abs(M["P"][st, ak, ziel] - sum(1 for _, z in liste if z == ziel) / len(liste)) < 1e-12
    belegt = sum(1 for (st, _) in eintraege if inst.nz[st])
    assert abs(L.abdeckung(inst, M["n"]) - belegt / (4 * int(inst.nz.sum()))) < 1e-12


@pytest.mark.parametrize("welt,seed,p", WELTEN)
def test_batch_q_exakt_gegen_iteration(welt, seed, p):
    inst, D, M, prio = _daten(welt, seed, p)
    pi = L.plane(inst, M, prio)[0]
    q = L.fitted_q(inst, M, q0=0.0)["Q"]
    pi_it = L.politik_aus_q(q, prio)
    assert abs(inst.gap(pi) - inst.gap(pi_it)) < 1e-8


@pytest.mark.parametrize("welt,seed,p", WELTEN)
def test_lueckenanteil_gegen_monte_carlo(welt, seed, p):
    """L ist der Anteil der Besuche auf unbelegten Paaren: 20 000 gezogene Fahrten (eigener Zufall, numpy) treffen ihn."""
    inst, D, M, prio = _daten(welt, seed, p, "experte", 5000)
    pi = L.plane(inst, M, prio)[0]
    exakt = L.luecken(inst, M, pi)["L"]
    w = inst.welt
    kumuliert = np.cumsum(w.P[np.arange(inst.S), pi], axis=1)
    rng = np.random.default_rng(1)
    s = np.full(20000, w.start)
    aktiv = np.ones(20000, dtype=bool)
    unbelegt = M["n"][np.arange(inst.S), pi] == 0
    zaehler = gesamt = 0
    for _ in range(400):
        zaehler += unbelegt[s[aktiv]].sum()
        gesamt += aktiv.sum()
        s = np.minimum((kumuliert[s] < rng.random(20000)[:, None]).sum(axis=1), inst.S - 1)
        aktiv &= ~w.endzustand[s]
        if not aktiv.any():
            break
    assert abs(zaehler / gesamt - exakt) < 0.02


@pytest.mark.parametrize("welt,seed,p", WELTEN)
def test_lueckenanteil_gegen_besuche_von_hand(welt, seed, p):
    inst, D, M, prio = _daten(welt, seed, p)
    pi = L.plane(inst, M, prio)[0]
    w = inst.welt
    d = np.zeros(inst.S)
    d[w.start] = 1.0
    summe = np.zeros(inst.S)
    for _ in range(401):
        summe += np.where(inst.nz, d, 0.0)
        d = np.where(inst.nz, d, 0.0) @ w.P[np.arange(inst.S), pi]
    unbelegt = M["n"][np.arange(inst.S), pi] == 0
    assert abs((summe * unbelegt).sum() / summe.sum() - L.luecken(inst, M, pi)["L"]) < 1e-3
    np.testing.assert_allclose(summe[inst.nz], np.where(inst.nz, besuche(w, pi, T=400), 0.0)[inst.nz], rtol=1e-9, atol=1e-12)


@pytest.mark.parametrize("welt,seed,p", WELTEN)
@pytest.mark.parametrize("n", [500, 5000])
def test_austritt_doppelter_rechenweg(welt, seed, p, n):
    inst, D, M, prio = _daten(welt, seed, p, "experte", n)
    for pi in (L.plane(inst, M, prio)[0], L.plane(inst, M, prio, tau=1, unseen="falle")[0]):
        assert abs(L.austritt(inst, M, pi) - L.austritt(inst, M, pi, schritte=True)) < 1e-9


def test_austritt_gegen_gleichungssystem():
    """Dritter Weg: X als Lösung des linearen Systems (nur dort, wo jeder Zustand das Ende oder die Lücke erreicht)."""
    inst, D, M, prio = _daten(908, 3001, 0.1, "zufall", 2000)
    pi = L.plane(inst, M, prio)[0]
    start = inst.welt.start
    luecke = (M["n"][np.arange(inst.S), pi] == 0) & inst.nz
    if luecke[start]:
        assert L.austritt(inst, M, pi) == 1.0
        return
    T = np.flatnonzero(inst.nz & ~luecke)
    A_ = M["P"][T, pi[T]][:, T]
    b = M["P"][T, pi[T]][:, np.flatnonzero(luecke)].sum(axis=1)
    x = np.linalg.lstsq(np.eye(len(T)) - A_ * (1 - 1e-12), b, rcond=None)[0]
    assert abs(x[list(T).index(start)] - L.austritt(inst, M, pi)) < 1e-6


def test_eigene_raenge_und_spearman_gegen_scipy():
    rng = np.random.default_rng(3)
    for _ in range(200):
        x = rng.integers(0, 6, 28).astype(float)
        y = rng.integers(0, 6, 28).astype(float) + rng.random(28) * (rng.random() < 0.5)
        np.testing.assert_allclose(A.raenge(x), stats.rankdata(x), rtol=0, atol=1e-12)
        if np.ptp(x) > 0 and np.ptp(y) > 0:
            assert abs(A.spearman(x, y) - stats.spearmanr(x, y)[0]) < 1e-12


def test_spearman_bei_konstanter_reihe_ist_nan():
    assert np.isnan(A.spearman(np.ones(5), np.arange(5.0)))
