"""Gemeinsame Fixtures und die Handinstanz: ein Gang 1 x 4 mit dem Ziel rechts, ohne Rutschen, Abzinsung 0,9, Schritt -1, Schritt ins Ziel netto +1.

Zustände: die Zellen 0, 1, 2, das Ziel ist Zustand 3. Richtungen: 0 Norden, 1 Osten, 2 Süden, 3 Westen. Fünf Einträge; alle Werte von Hand
nachgerechnet (Brüche in test_hand.py)."""

import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

import rw_logdaten as L  # noqa: E402
import rw_welt as W  # noqa: E402

GANG_EINTRAEGE = [(0, 1, -1.0, 1), (1, 1, -1.0, 2), (2, 1, 1.0, 3), (1, 3, -1.0, 0), (2, 0, -1.0, 2)]


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: rechnet länger (Stichproben der Messreihe)")


@pytest.fixture
def gang():
    return L.Inst(bel=W.Belohnung(schritt=-1.0, ziel=2.0, gamma=0.9), welt=W.baue_welt([[False] * 4], p=0.0))


@pytest.fixture
def gang_daten():
    return L.daten_aus_liste(GANG_EINTRAEGE)
