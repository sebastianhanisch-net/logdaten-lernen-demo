"""Von Hand nachgerechnet: der Gang aus conftest.py, mit Brüchen."""

from fractions import Fraction as F

import numpy as np
import pytest

import ldl_evaluation as E
import rw_logdaten as L

PRIO_HAND = np.tile([0.1, 0.4, 0.2, 0.3], (4, 1))       # spielt nur bei Gleichstand eine Rolle


def _nah(a, b, tol=1e-12):
    assert abs(float(a) - float(b)) < tol, (float(a), float(b))


def test_abdeckung_fuenf_von_zwoelf(gang, gang_daten):
    M = L.zaehlmodell(gang, gang_daten)
    _nah(L.abdeckung(gang, M["n"]), F(5, 12))
    _nah(L.dichte(gang, 5), F(5, 12))
    assert M["n"].sum() == 5


def test_batch_q_mit_startwert_null(gang, gang_daten):
    """Q(2,O) = 1; Q(1,O) = -1 + 0,9 * 1 = -1/10; Q(0,O) = -1 + 0,9 * max Q(1, .) = -1 (Norden, Süden, Westen unbelegt: 0)."""
    M = L.zaehlmodell(gang, gang_daten)
    q = L.fitted_q(gang, M, q0=0.0)["Q"]
    _nah(q[2, 1], 1)
    _nah(q[1, 1], F(-1, 10))
    _nah(q[0, 1], -1)
    _nah(q[1, 3], -1)
    _nah(q[2, 0], F(-1, 10))


def test_politik_bleibt_an_der_wand_stehen(gang, gang_daten):
    M = L.zaehlmodell(gang, gang_daten)
    pi = L.plane(gang, M, PRIO_HAND)[0]
    _nah(gang.wert(pi), -10, tol=1e-9)                        # zwanzigmal und mehr an der Wand: -1 / (1 - 0,9)
    _nah(gang.vstar, F(-109, 100))
    _nah(gang.vzufall, F(-25660, 3457), tol=1e-9)
    _nah(gang.gap(pi), F(3457, 2457), tol=1e-9)
    assert L.austritt(gang, M, pi) == 1.0
    assert L.luecken(gang, M, pi)["L"] == pytest.approx(1.0, abs=1e-12)
    assert E.weg_ohne_rutschen(gang, pi) == ([0, 0], "kreis")


def test_nur_gesehenes_zulassen(gang, gang_daten):
    """Mit belegten Paaren allein: Q(0,O) = -109/100, Q(1,W) = -1981/1000, dreimal nach Osten, Rückstand 0."""
    M = L.zaehlmodell(gang, gang_daten)
    pi, V, Q = L.plane(gang, M, PRIO_HAND, tau=1, unseen="falle")
    _nah(Q[0, 1], F(-109, 100), tol=1e-9)
    _nah(Q[1, 3], F(-1981, 1000), tol=1e-9)
    assert list(pi[:3]) == [1, 1, 1]
    _nah(gang.gap(pi), 0, tol=1e-9)
    assert L.austritt(gang, M, pi) == 0.0
    assert L.luecken(gang, M, pi)["L"] == 0.0
    assert E.weg_ohne_rutschen(gang, pi) == ([0, 1, 2, 3], "ende")


def test_startwert_minus_zehn_gibt_dieselbe_politik_wie_nur_gesehenes(gang, gang_daten):
    M = L.zaehlmodell(gang, gang_daten)
    a = L.plane(gang, M, PRIO_HAND, tau=1, unseen="falle")[0]
    b = L.plane(gang, M, PRIO_HAND, unseen=-10.0)[0]
    assert list(a[:3]) == list(b[:3])


def test_auswertung_des_gangs(gang, gang_daten):
    erg = E.auswerten(gang, gang_daten, PRIO_HAND, "zufall", 5)
    assert (erg.n_ist, erg.fahrten) == (5, 1)
    assert erg.x0 == 1.0 and erg.l0 == 1.0 and erg.gap1 == 0.0 and erg.x1 == 0.0 and erg.l1 == 0.0
    _nah(erg.gap0, F(3457, 2457), tol=1e-9)
