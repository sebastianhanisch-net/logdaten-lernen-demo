"""Was man liest (App, README, Modultexte): keine internen Wörter, keine absoluten Pfade, Reihenname, Kern unverändert."""

import hashlib
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rw_logdaten as L
import ldl_evaluation as E

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
DATEIEN = sorted([*ROOT.glob("*.py"), *ROOT.glob("*.md"), *ROOT.glob("*.json"), *ROOT.glob("*.txt"), *(ROOT / "tools").glob("*.py")])
INTERN = re.compile(r"Vor" r"messung|PLAN-\d|BAU-|-planung\b|AUFTRAG|\bV1\b|\bV2\b")
PFAD = re.compile(r"[A-Za-z]:[\\/]{1,2}Users|/home/[a-z]|/Users/")

KERN = {
    "rw_logdaten.py": "52cf68301d457bb68a42cd713d9864b7327d79e8a9bbf985c730758039212cc5",
    "rw_rng.py": "76eb2bca74ed0acf557f780937f4f2bf8b07178ec9a36f6b27da0f28e8cdd186",
    "rw_welt.py": "420e5d031891e0c5cdf60fe2a36ae0497cc3e79c62c54ea7a700675324b72915",
    "rw_loeser.py": "c457b197468502a6f7df51e4fb7dd60a56e03e680c11ccb1cdc7f5927e20c696",
}


@pytest.mark.parametrize("datei", DATEIEN, ids=lambda p: p.name)
def test_keine_internen_woerter_und_keine_absoluten_pfade(datei):
    text = datei.read_text(encoding="utf-8")
    assert not INTERN.search(text), INTERN.search(text).group()
    assert not PFAD.search(text), PFAD.search(text).group()


def _alle_texte(at):
    teile = []
    for art in ("markdown", "caption", "info", "warning", "subheader", "title"):
        teile += [e.value for e in getattr(at, art)]
    teile += [e.label for e in at.expander] + [t.label for t in at.tabs] + [m.label + " " + (m.help or "") for m in at.metric]
    teile += [b.label + " " + (b.help or "") for b in at.button]
    return "\n".join(teile)


@pytest.mark.parametrize("query", [{}, {"art": "zufall", "n": "2000", "nurgesehen": "1", "x": "x", "p": "0.0"}, {"art": "mix", "n": "500", "x": "abdeckung"}])
def test_texte_der_app(query):
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in query.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception
    text = _alle_texte(at)
    for wort in ("Stück", "Preset", "Vor" "messung", "nan", "None"):
        assert not re.search(rf"\b{wort}\b", text), wort
    assert "0 ist keine Garantie für einen guten Weg" in text


def test_readme_nennt_die_reihe_und_die_vier_geschwister():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Teil der Reihe „Offline-Reinforcement-Learning“" in text
    for repo in ("abdeckungsluecke-demo", "pessimismus-offline-demo", "politik-ohne-test-demo", "datenqualitaet-offline-demo"):
        assert f"https://github.com/sebastianhanisch-net/{repo}" in text


@pytest.mark.parametrize("name", list(KERN))
def test_kerndateien_unveraendert(name):
    inhalt = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(inhalt).hexdigest() == KERN[name]


@pytest.mark.parametrize("art,soll", [("experte", "25633866272a0ed9bba5b8910f4d5dedd96ff24a08c218be69aeb00cb192bfcc"),
                                      ("zufall", "07dfe983bf3a0bc9343789396dae6aad4deb5574b6d5a768110ab8bc5d68897d")])
def test_logdaten_sind_bitgleich(art, soll):
    """Die ersten 100 Übergänge im Beispiel-Labyrinth (Fahrten-Seed 3001): nur ganze Zahlen und die Belohnungen -1 / 9, also plattformfest."""
    assert L.pruefsumme(L.daten(E.welt(), art, 500, 3001)) == soll
