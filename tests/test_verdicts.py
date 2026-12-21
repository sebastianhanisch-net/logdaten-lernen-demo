"""Die Sätze sind reine Funktionen: jede Zweiggrenze einmal."""

import pytest

import ldl_evaluation as E


@pytest.mark.parametrize("gap,teil", [(0.0, "fast so gut"), (0.0499, "fast so gut"), (0.05, "besser als zufällige"), (0.999, "besser als zufällige"),
                                      (1.0, "nicht besser als zufällige"), (2.3, "nicht besser als zufällige")])
def test_rueckstand_stufen(gap, teil):
    art, text = E.verdict_rueckstand(gap, "ende")
    assert art == "info" and teil in text and "Schleife" not in text


def test_schleife_wird_genannt():
    assert "Schleife" in E.verdict_rueckstand(1.4, "kreis")[1]


def test_keine_ampel():
    assert {E.verdict_rueckstand(0.0, "ende")[0], E.verdict_rueckstand(2.0, "kreis")[0], E.verdict_luecke(0.0, 0.0)[0],
            E.verdict_luecke(0.9, 1.0)[0], E.verdict_hook({"mix": 0.1, "experte": 0.9})[0]} == {"info"}


def test_x_null_ist_keine_garantie():
    art, text = E.verdict_luecke(0.0, 0.0)
    assert "X = 0" in text and "keine Garantie" in text and "nie auf einem unbelegten Paar" in text


def test_x_positiv_und_luecke_positiv():
    text = E.verdict_luecke(0.99, 1.0)[1]
    assert "X (1,00)" in text and "0,99" in text and "keine Garantie" not in text


def test_x_null_behauptet_nicht_die_ankunft_am_ziel():
    ohne = E.verdict_luecke(0.0, 0.0, ziel_erreichbar=False)[1]
    mit = E.verdict_luecke(0.0, 0.0, ziel_erreichbar=True)[1]
    assert "Das Ziel erreicht sie in diesem Modell aber nicht." in ohne and "Ziel erreicht" not in mit
    assert "bis zum Ziel" not in ohne + mit


def test_rote_pfeile_satz():
    assert E.satz_rote_pfeile(0, 0) == "Mit dem Schalter bleibt hier kein Pfeil rot."
    nur_leer = E.satz_rote_pfeile(13, 13)
    assert nur_leer == "13 Pfeile bleiben rot: 13 Zellen haben gar keinen Eintrag."
    beides = E.satz_rote_pfeile(12, 5)
    assert "12 Pfeile" in beides and "5 Zellen haben gar keinen Eintrag" in beides and "in den übrigen Zellen" in beides
    ohne_leer = E.satz_rote_pfeile(1, 0)
    assert ohne_leer.startswith("1 Pfeil bleibt rot: in diesen Zellen") and "gar keinen" not in ohne_leer


def test_kleine_positive_werte_werden_nicht_zu_null():
    assert E.anteil_text(1e-15) == "unter 0,01"
    assert E.anteil_text(0.9999) == "über 0,99"
    assert E.anteil_text(0.0) == "0,00"
    assert E.anteil_text(1.0) == "1,00"


def test_hook_nennt_beste_und_schlechteste_datenart():
    text = E.verdict_hook({"zufall": 0.46, "experte": 0.98, "mix": 0.09, "schlecht": 1.01})[1]
    assert "0,09 (Mischung)" in text and "1,01 (Experte mit Fehlern)" in text


def test_zahlformat():
    assert E.zahl(-0.00001) == "0,00"
    assert E.zahl(-1.5) == "−1,50"
    assert E.tausend(20007) == "20 007"


def test_rauschen_wird_gebuegelt_positives_bleibt_positiv():
    assert E.saubere_gap(-3e-16) == 0.0 and str(E.saubere_gap(-3e-16)) == "0.0"
    assert E.saubere_wahrscheinlichkeit(0.0) == 0.0
    assert E.saubere_wahrscheinlichkeit(3e-20) == 1e-15
    assert E.saubere_wahrscheinlichkeit(0.25) == 0.25
