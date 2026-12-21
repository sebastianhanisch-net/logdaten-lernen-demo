"""Layout: fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Ein Preset legt Datenart, Menge und den Schalter für unbelegte Paare fest. Die beiden Regler des dritten Reiters (x-Achse, Rutschen der
Messreihe) gehören bewusst nicht dazu."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ldl_constants as C
import ldl_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("select_slider", "radio", "toggle")
ANDERER_WERT = {"art": "mix", "n": 1000, "nur_gesehen": True}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} fehlt")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_genau_zwei_regler_in_der_seitenleiste():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == {"art", "n"}
    assert not [w for art in ("slider", "number_input", "selectbox", "checkbox", "text_input") for w in getattr(at, art)]


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert [n for n, typ in _typen(_app()).items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_setzt_seine_werte(name):
    at = _app()
    for key, wert in ANDERER_WERT.items():
        _regler(at, key).set_value(wert)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    assert _regler(at, "art").value == C.PRESETS[name]["art"]
    assert _regler(at, "n").value == C.PRESETS[name]["n"]
    assert _regler(at, "nur_gesehen").value is False
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


@pytest.mark.parametrize("key", list(P.PRESET_KEYS.values()))
def test_jede_aenderung_eines_preset_reglers_hebt_die_hervorhebung_auf(key):
    at = _app()
    _regler(at, key).set_value(ANDERER_WERT[key]).run()
    assert not at.exception
    assert "primary" not in _typen(at).values()


@pytest.mark.parametrize("key,wert", [("x_achse", "x"), ("p_mess", 0.0)])
def test_regler_des_dritten_reiters_lassen_das_preset_markiert(key, wert):
    at = _app()
    _regler(at, key).set_value(wert).run()
    assert not at.exception
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [next(iter(C.PRESETS))]
