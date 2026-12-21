"""Plotly-Figuren. Alle Achsen fest (fixedrange), damit Scrollen auf dem Telefon nicht am Diagramm hängen bleibt.

Raster: jede Zelle ist in vier Dreiecke geteilt, eines je Richtung (0 Norden, 1 Osten, 2 Süden, 3 Westen). Zeile 0 ist oben."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import ldl_constants as C
import ldl_evaluation as E

RICHTUNGEN = ("Norden", "Osten", "Süden", "Westen")
PFEILE = ("↑", "→", "↓", "←")

FARBE_REGAL = "#5f6b76"
FARBE_UNERREICHBAR = "#c9ced3"
FARBE_UNBELEGT = "#ffffff"
FARBE_LUECKE = "#f4a9a8"
FARBE_BELEGT = "#dbe7f3"
FARBE_ROT = "#c62828"
FARBE_PFEIL = "#1b2a3a"
FARBE_WEG = "#2e7d32"
FARBE_LINIE = "#9aa5b1"

# Stufen der Belegzahl je Paar (untere Grenze, Name, Farbe)
BELEG_STUFEN = ((1, "1 bis 9 Belege", "#c6dbef"), (10, "10 bis 99", "#6baed6"), (100, "100 bis 999", "#2171b5"), (1000, "ab 1 000", "#08306b"))


def beleg_stufe(n):
    """Index in BELEG_STUFEN oder -1 für unbelegt."""
    stufe = -1
    for i, (grenze, _, _) in enumerate(BELEG_STUFEN):
        if n >= grenze:
            stufe = i
    return stufe


def dreieck(r, c, a):
    """Eckpunkte (x, y) des Dreiecks der Richtung a in Zelle (r, c)."""
    ecken = {0: ((c, r), (c + 1, r)), 1: ((c + 1, r), (c + 1, r + 1)), 2: ((c + 1, r + 1), (c, r + 1)), 3: ((c, r + 1), (c, r))}[a]
    mitte = (c + 0.5, r + 0.5)
    pts = [ecken[0], ecken[1], mitte, ecken[0]]
    return [p[0] for p in pts], [p[1] for p in pts]


def _flaeche(dreiecke, farbe, name, linie=FARBE_LINIE, legende=True):
    xs, ys = [], []
    for x, y in dreiecke:
        xs += x + [None]
        ys += y + [None]
    return go.Scatter(x=xs or [None], y=ys or [None], mode="lines", fill="toself", fillcolor=farbe, line=dict(color=linie, width=0.6),
                      name=name, showlegend=legende, hoverinfo="skip")


def _quadrate(zellen, farbe, name):
    xs, ys = [], []
    for r, c in zellen:
        xs += [c, c + 1, c + 1, c, c, None]
        ys += [r, r, r + 1, r + 1, r, None]
    return go.Scatter(x=xs or [None], y=ys or [None], mode="lines", fill="toself", fillcolor=farbe, line=dict(color=farbe, width=0.6),
                      name=name, showlegend=bool(zellen), hoverinfo="skip")


def _hintergrund(welt):
    """Regale, unerreichbare freie Zellen, Start und Ziel."""
    erreichbar = set(welt.zellen)
    regale = [(r, c) for r in range(welt.zeilen) for c in range(welt.spalten) if welt.wand[r, c]]
    tot = [(r, c) for r in range(welt.zeilen) for c in range(welt.spalten) if not welt.wand[r, c] and (r, c) not in erreichbar]
    spuren = [_quadrate(regale, FARBE_REGAL, "Regal")]
    if tot:
        spuren.append(_quadrate(tot, FARBE_UNERREICHBAR, "nicht erreichbar"))
    return spuren


def _marken(welt):
    r0, c0 = welt.zellen[welt.start]
    r1, c1 = welt.zellen[welt.ziel]
    return go.Scatter(x=[c0 + 0.5, c1 + 0.5], y=[r0 + 0.5, r1 + 0.5], mode="text", text=["<b>Start</b>", "<b>Ziel ★</b>"],
                      textfont=dict(color="#111111", size=12), showlegend=False, hoverinfo="skip")


def _layout(fig, welt, hoehe=560):
    fig.add_trace(go.Scatter(x=[-0.05, welt.spalten + 0.05], y=[-0.05, welt.zeilen + 0.05], mode="markers", marker=dict(opacity=0),
                             showlegend=False, hoverinfo="skip"))
    fig.update_xaxes(visible=False, fixedrange=True, constrain="domain")
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1, autorange="reversed", constrain="domain")
    fig.update_layout(height=hoehe, margin=dict(l=5, r=5, t=5, b=5), plot_bgcolor="#eef0f2",
                      legend=dict(orientation="h", yanchor="top", y=0, xanchor="left", x=0), hoverlabel=dict(bgcolor="white"))
    return fig


def _hover(welt, belege):
    """Unsichtbare Punkte in der Mitte jedes Dreiecks mit dem Text zum Paar."""
    xs, ys, texte = [], [], []
    for s, (r, c) in enumerate(welt.zellen):
        if welt.endzustand[s]:
            continue
        for a in range(4):
            x, y = dreieck(r, c, a)
            xs.append(sum(x[:3]) / 3)
            ys.append(sum(y[:3]) / 3)
            n = int(belege[s, a])
            texte.append(f"Zeile {r + 1}, Spalte {c + 1}, {RICHTUNGEN[a]}: " + ("kein Beleg" if n == 0 else f"{E.tausend(n)} Belege" if n > 1 else "1 Beleg"))
    return go.Scatter(x=xs, y=ys, mode="markers", marker=dict(size=14, opacity=0), text=texte, hoverinfo="text", showlegend=False)


def fahrtenbuch(welt, belege):
    """Reiter 1: belegte Paare gefüllt (Tönung nach Zahl der Belege), unbelegte weiß."""
    stufen = {i: [] for i in range(-1, len(BELEG_STUFEN))}
    for s, (r, c) in enumerate(welt.zellen):
        if welt.endzustand[s]:
            continue
        for a in range(4):
            stufen[beleg_stufe(belege[s, a])].append(dreieck(r, c, a))
    fig = go.Figure()
    for t in _hintergrund(welt):
        fig.add_trace(t)
    fig.add_trace(_flaeche(stufen[-1], FARBE_UNBELEGT, "kein Beleg"))
    for i, (_, name, farbe) in enumerate(BELEG_STUFEN):
        if stufen[i]:
            fig.add_trace(_flaeche(stufen[i], farbe, name))
    fig.add_trace(_marken(welt))
    fig.add_trace(_hover(welt, belege))
    return _layout(fig, welt)


def politik(welt, belege, pi, weg=None, ausgang=None):
    """Reiter 2: Pfeil je Zelle; rot, wo er auf einem Paar ohne Beleg steht. weg: Zustandsfolge ohne Rutschen."""
    belegt, leer, luecke = [], [], []
    pfeil_ok, pfeil_rot = [], []
    for s, (r, c) in enumerate(welt.zellen):
        if welt.endzustand[s]:
            continue
        a_wahl = int(pi[s])
        for a in range(4):
            d = dreieck(r, c, a)
            if belege[s, a] > 0:
                belegt.append(d)
            elif a == a_wahl:
                luecke.append(d)
            else:
                leer.append(d)
        (pfeil_ok if belege[s, a_wahl] > 0 else pfeil_rot).append((s, r, c, a_wahl))
    fig = go.Figure()
    for t in _hintergrund(welt):
        fig.add_trace(t)
    fig.add_trace(_flaeche(belegt, FARBE_BELEGT, "belegt"))
    fig.add_trace(_flaeche(leer, FARBE_UNBELEGT, "kein Beleg"))
    fig.add_trace(_flaeche(luecke, FARBE_LUECKE, "gewählt ohne Beleg", linie=FARBE_ROT))
    if weg is not None and len(weg) > 1:
        xs = [welt.zellen[s][1] + 0.5 for s in weg]
        ys = [welt.zellen[s][0] + 0.5 for s in weg]
        name = "Weg ohne Rutschen (bis zum Ziel)" if ausgang == "ende" else "Weg ohne Rutschen (Schleife)"
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=FARBE_WEG, width=5), opacity=0.55, name=name, hoverinfo="skip"))
        if ausgang == "kreis":
            fig.add_trace(go.Scatter(x=[xs[-1]], y=[ys[-1]], mode="markers", marker=dict(symbol="circle-open", size=30, color=FARBE_WEG, line=dict(width=4)),
                                     name="hier dreht er sich im Kreis", hoverinfo="skip"))
    for gruppe, farbe, groesse, name in ((pfeil_ok, FARBE_PFEIL, 22, "Pfeil auf belegtem Paar"), (pfeil_rot, FARBE_ROT, 28, "Pfeil ohne Beleg")):
        xs, ys, texte, hov = [], [], [], []
        for s, r, c, a in gruppe:
            xs.append(c + 0.5)
            ys.append(r + 0.5)
            texte.append(f"<b>{PFEILE[a]}</b>")
            hov.append(f"Zeile {r + 1}, Spalte {c + 1}: gewählt {RICHTUNGEN[a]}, " + ("kein Beleg" if belege[s, a] == 0 else f"{E.tausend(belege[s, a])} Belege"))
        fig.add_trace(go.Scatter(x=xs or [None], y=ys or [None], mode="text", text=texte or [None], textfont=dict(color=farbe, size=groesse),
                                 name=name, hovertext=hov or None, hoverinfo="text"))
    start = welt.zellen[welt.start]
    ziel = welt.zellen[welt.ziel]
    fig.add_trace(go.Scatter(x=[start[1] + 0.15, ziel[1] + 0.5], y=[start[0] + 0.85, ziel[0] + 0.5], mode="text",
                             text=["<b>S</b>", "<b>Ziel ★</b>"], textfont=dict(color="#111111", size=12), showlegend=False, hoverinfo="skip"))
    return _layout(fig, welt, hoehe=600)


def kurven(tab_p, x_achse):
    """Reiter 3: oben mittlerer Rückstand gegen x (Fehlerbalken: Standardfehler über die Labyrinthe), unten Anteil der Labyrinthe mit Rückstand
    unter 0,05. Je Datenart eine Linie, ein Punkt je N."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.66, 0.34], vertical_spacing=0.07,
                        subplot_titles=("Mittlerer Rückstand (0 = bester Weg, 1 = wie Zufall)", f"Anteil der Labyrinthe mit Rückstand unter {E.zahl(C.SCHWELLE_GUT)}"))
    feld = {"dichte": "dichte", "abdeckung": "abdeckung", "x": "x"}[x_achse]
    for art in C.ARTEN:
        z = tab_p["zellen"][art]
        xs = [e[feld] for e in z]
        text = [f"{C.ART_NAMEN[art]}, N = {E.tausend(e['n'])}<br>Dichte {E.zahl(e['dichte'], 1)}, Abdeckung {E.zahl(e['abdeckung'])}, X {E.zahl(e['x'])}"
                f"<br>Rückstand {E.zahl(e['gap'], 3)} ± {E.zahl(e['gap_se'], 3)}<br>{e['gut']} von {e['labyrinthe']} Labyrinthen unter {E.zahl(C.SCHWELLE_GUT)}" for e in z]
        stil = dict(mode="lines+markers", line=dict(color=C.ART_FARBE[art], width=2), marker=dict(symbol=C.ART_SYMBOL[art], size=8, color=C.ART_FARBE[art]),
                    hovertext=text, hoverinfo="text", legendgroup=art)
        fig.add_trace(go.Scatter(x=xs, y=[e["gap"] for e in z], error_y=dict(type="data", array=[e["gap_se"] for e in z], thickness=1.2, width=3),
                                 name=C.ART_NAMEN[art], **stil), row=1, col=1)
        fig.add_trace(go.Scatter(x=xs, y=[e["gut"] / e["labyrinthe"] for e in z], name=C.ART_NAMEN[art], showlegend=False, **stil), row=2, col=1)
    if x_achse == "dichte":
        fig.update_xaxes(type="log", tickvals=[2.5, 5, 10, 25, 50, 100, 250], ticktext=["2,5", "5", "10", "25", "50", "100", "250"])
    fig.update_xaxes(fixedrange=True)
    fig.update_xaxes(title_text=C.X_NAMEN[x_achse], row=2, col=1)
    fig.update_yaxes(fixedrange=True, range=[-0.05, 1.2], row=1, col=1)
    fig.update_yaxes(fixedrange=True, range=[-0.05, 1.05], tickformat=".0%", row=2, col=1)
    fig.update_layout(height=600, margin=dict(l=10, r=10, t=40, b=10), separators=",.", legend=dict(orientation="h", yanchor="bottom", y=1.06, x=0))
    return fig
