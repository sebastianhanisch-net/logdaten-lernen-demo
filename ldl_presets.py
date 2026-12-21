"""Permalink (Begrenzen, Einrasten) und Schnellstart. Ein Preset setzt Datenart, Menge und den Schalter für unbelegte Paare; die Regler des
dritten Reiters (x-Achse, Rutschen der Messreihe) gehören nicht dazu."""

import math
from dataclasses import dataclass
from typing import Callable

import streamlit as st

import ldl_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: float | None = None
    hi: float | None = None


def _aus(werte):
    """Nur einer der erlaubten Werte; alles andere ist ungültig und wird ignoriert."""
    def cast(value):
        if value in werte:
            return value
        raise ValueError(value)
    return cast


def _naechster(werte):
    """Auf den nächsten erlaubten Wert einrasten (kleinerer Wert bei Gleichstand)."""
    def cast(value):
        x = float(value)
        if not math.isfinite(x):
            raise ValueError(value)
        return min(werte, key=lambda w: (abs(w - x), w))
    return cast


def _schalter(value):
    text = str(value).strip().lower()
    if text in ("1", "true", "ja"):
        return True
    if text in ("0", "false", "nein"):
        return False
    raise ValueError(value)


SETTING_SPECS = {
    "art": SettingSpec("art", _aus(C.ARTEN), C.DEFAULT_ART),
    "n": SettingSpec("n", _naechster(C.N_STUFEN), C.DEFAULT_N, C.N_STUFEN[0], C.N_STUFEN[-1]),
    "nur_gesehen": SettingSpec("nurgesehen", _schalter, False),
    "x_achse": SettingSpec("x", _aus(C.X_ACHSEN), C.DEFAULT_X),
    "p_mess": SettingSpec("p", _naechster(C.P_WERTE), C.P_HAUPT, C.P_WERTE[0], C.P_WERTE[-1]),
}
# Regler, die ein Preset festlegt (Preset-Schlüssel -> Session-State-Schlüssel); "nur_gesehen" ist in jedem Preset aus.
PRESET_KEYS = {"art": "art", "n": "n", "nur_gesehen": "nur_gesehen"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, eingerastet; Unlesbares wird ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                st.session_state[state_key] = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            if state_key == "nur_gesehen":
                value = int(bool(value))
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def preset_wert(preset, state_key):
    """Wert, den ein Preset für diesen Regler meint (ohne Eintrag: der Standardwert)."""
    return preset.get(state_key, SETTING_SPECS[state_key].default)


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = preset_wert(C.PRESETS[name], key)


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(sk, SETTING_SPECS[sk].default) == preset_wert(preset, k) for k, sk in PRESET_KEYS.items()):
            return name
    return None


def sidebar_presets():
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")
