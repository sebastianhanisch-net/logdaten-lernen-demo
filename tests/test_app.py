"""Die ganze App mit AppTest: jedes Preset, die Ränder der Regler, der Schalter, jede Achse, Permalink, Kennzahlen."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ldl_constants as C
import ldl_evaluation as E

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in query.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metrik(at, label):
    return next(m.value for m in at.metric if m.label == label)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_kennzahlen_der_presets(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    _, erg = E.berechne(C.PRESETS[name]["art"], C.PRESETS[name]["n"])
    assert _metrik(at, "Übergänge") == E.tausend(erg.n_ist)
    assert _metrik(at, "Abdeckung") == E.zahl(erg.abdeckung)
    assert _metrik(at, "Rückstand auf den besten Weg") == E.zahl(erg.gap0, 3)
    assert _metrik(at, "Austrittswahrscheinlichkeit X") == E.anteil_text(erg.x0)


@pytest.mark.parametrize("art", C.ARTEN)
@pytest.mark.parametrize("n", [C.N_STUFEN[0], C.N_STUFEN[-1]])
def test_raender_der_regler(art, n):
    at = _app(art=art, n=str(n))
    assert at.sidebar.radio(key="art").value == art and at.sidebar.select_slider(key="n").value == n


@pytest.mark.parametrize("art,n", [("experte", 20000), ("zufall", 2000), ("zufall", 500)])
def test_schalter_nur_gesehenes(art, n):
    at = _app(art=art, n=str(n), nurgesehen="1")
    _, erg = E.berechne(art, n)
    assert at.toggle(key="nur_gesehen").value is True
    assert _metrik(at, "Rückstand auf den besten Weg") == E.zahl(erg.gap1, 3)
    assert any("Ohne den Schalter" in c.value for c in at.caption)


@pytest.mark.parametrize("art,n,hinweis,ziel", [
    ("zufall", 500, "12 Pfeile bleiben rot: 5 Zellen haben gar keinen Eintrag; in den übrigen Zellen", False),
    ("zufall", 2000, "5 Pfeile bleiben rot: 2 Zellen haben gar keinen Eintrag; in den übrigen Zellen", False),
    ("experte", 20000, "13 Pfeile bleiben rot: 13 Zellen haben gar keinen Eintrag.", True),
])
def test_schalter_hinweis_und_satz_zu_x(art, n, hinweis, ziel):
    at = _app(art=art, n=str(n), nurgesehen="1")
    assert any(hinweis in c.value for c in at.caption)
    satz = next(i.value for i in at.info if "(X = 0)" in i.value)
    assert ("Das Ziel erreicht sie in diesem Modell aber nicht." in satz) is not ziel


@pytest.mark.parametrize("x", C.X_ACHSEN)
@pytest.mark.parametrize("p", C.P_WERTE)
def test_dritter_reiter_alle_achsen_und_rutschen(x, p):
    at = _app(x=x, p=str(p))
    assert at.radio(key="x_achse").value == x and at.radio(key="p_mess").value == p
    assert any("je 2 000, Rutschen" in i.value for i in at.info)


def test_permalink_wird_eingerastet_und_unlesbares_ignoriert():
    at = _app(art="nix", n="7000", p="0.15", x="??", nurgesehen="x")
    assert at.sidebar.radio(key="art").value == C.DEFAULT_ART
    assert at.sidebar.select_slider(key="n").value == 5000
    assert at.radio(key="p_mess").value == 0.1
    assert at.radio(key="x_achse").value == C.DEFAULT_X
    assert at.toggle(key="nur_gesehen").value is False


def test_adresszeile_spiegelt_die_einstellungen():
    at = _app()
    at.sidebar.radio(key="art").set_value("mix").run()
    assert at.query_params["art"] in ("mix", ["mix"])
    assert at.query_params["n"] in ("20000", ["20000"])


def test_drei_reiter_und_die_drei_klapptexte_am_ende():
    at = _app()
    assert [t.label for t in at.tabs] == ["1 · Das Fahrtenbuch", "2 · Was daraus gelernt wird", "3 · Sechzig Labyrinthe"]
    labels = [e.label for e in at.expander]
    assert labels[-3:] == ["🔬 Fachteil: Rechnung, Messreihe, Literatur", "🚧 Wo die Annahmen enden", "📐 Mathematische Formulierung"]
    assert labels[:2] == ["💬 In einfachen Worten", "So funktioniert die Demo"]
