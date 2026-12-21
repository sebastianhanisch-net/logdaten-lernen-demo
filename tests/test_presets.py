"""Permalink (Einrasten, Unlesbares) und die Presets samt dem, was sie über das Beispiel-Labyrinth behaupten."""

import pytest

import ldl_constants as C
import ldl_evaluation as E
import ldl_presets as P
import rw_logdaten as L


@pytest.mark.parametrize("text,erwartet", [("20000", 20000), ("700", 500), ("750", 500), ("751", 1000), ("-5", 500), ("1e9", 50000), ("3500", 2000)])
def test_menge_rastet_ein(text, erwartet):
    assert P.SETTING_SPECS["n"].caster(text) == erwartet


@pytest.mark.parametrize("key,text", [("n", "viel"), ("n", "nan"), ("n", "inf"), ("art", "profi"), ("nur_gesehen", "vielleicht"), ("x_achse", "y"), ("p_mess", "")])
def test_unlesbares_wird_abgelehnt(key, text):
    with pytest.raises(ValueError):
        P.SETTING_SPECS[key].caster(text)


@pytest.mark.parametrize("text,erwartet", [("1", True), ("true", True), ("0", False), ("Nein", False)])
def test_schalter(text, erwartet):
    assert P.SETTING_SPECS["nur_gesehen"].caster(text) is erwartet


def test_url_namen_sind_eindeutig():
    namen = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(namen) == len(set(namen))


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_presets_sind_gueltig_und_haben_eine_hilfe(name):
    pr = C.PRESETS[name]
    assert pr["art"] in C.ARTEN and pr["n"] in C.N_STUFEN
    assert C.PRESET_HELP[name]


def test_erstes_preset_ist_der_standard():
    pr = next(iter(C.PRESETS.values()))
    assert pr == {"art": C.DEFAULT_ART, "n": C.DEFAULT_N}


# Was die Hilfetexte der Presets über das Beispiel-Labyrinth sagen (Daten-Seed 3001): (Politik findet den besten Weg, Schleife)
BEHAUPTUNG = {
    "Nur der Experte": (False, True),
    "Wenige Zufallsfahrten": (False, None),
    "Viele Zufallsfahrten": (True, False),
    "Mischung": (True, False),
    "Experte mit Fehlern": (False, True),
}


def test_bei_wenigen_zufallsfahrten_erreicht_keine_fahrt_das_ziel():
    pr = C.PRESETS["Wenige Zufallsfahrten"]
    inst = E.welt()
    ziele = L.flach(L.daten(inst, pr["art"], pr["n"], C.SEED_DATEN))[3]
    assert not (ziele == inst.welt.ziel).any()


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_hilfetext_des_presets_stimmt(name):
    gut, schleife = BEHAUPTUNG[name]
    inst, erg = E.berechne(C.PRESETS[name]["art"], C.PRESETS[name]["n"])
    assert (erg.gap0 < C.SCHWELLE_GUT) == gut, erg.gap0
    if schleife is not None:
        assert (E.weg_ohne_rutschen(inst, erg.pi0)[1] == "kreis") == schleife
