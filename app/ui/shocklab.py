"""The Shock lab component: Python runs the model, the component animates it.

The component (app/components/shocklab/) sends its controls back as a config dict; this module turns
the config into scenario.Settings, runs both rules, and sends the paths, the decision log and a
computed plain-language summary to the component.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from core import outputs
from ui import theme

import scenario as sc

_DIR = Path(__file__).resolve().parents[1] / "components" / "shocklab"
_COMPONENT = st.components.v2.component(
    "model_fed.shocklab",
    html=(_DIR / "shocklab.html").read_text(),
    css=(_DIR / "shocklab.css").read_text(),
    js=(_DIR / "shocklab.js").read_text(),
    isolate_styles=True,
)
COLS = ["x", "n", "infl", "unrate", "rate", "target", "qe_gdp", "stance", "ten", "dollar", "debt_gdp",
        "interest_gdp", "loss"]
DEFAULT_PRESET = "2008-like"


def default_config(preset: str | None = DEFAULT_PRESET) -> dict:
    """Takes a preset name (or None for no shocks). Returns the component's config dict."""
    shocks = {k: {"on": False, "size": v["size"], "quarters": v["quarters"], "start": 1} for k, v in sc.SHOCKS.items()}
    for k, spec in (sc.PRESETS.get(preset) or {}).items():
        size, q, *start = spec
        shocks[k].update(on=True, size=size, quarters=q, start=start[0] if start else 1)
    return {"shocks": shocks, "from_today": True, "gradual": True, "pref": "Balanced",
            "pb": sc.CBO_PRIMARY_BALANCE, "preset": preset}


def settings(cfg: dict) -> sc.Settings:
    """Takes a config dict. Returns scenario.Settings."""
    shocks = tuple(sc.Shock(k, float(s["size"]), int(s["quarters"]), int(s.get("start", 1)))
                   for k, s in cfg["shocks"].items() if s.get("on"))
    return sc.Settings(omega=sc.PREFERENCES.get(cfg.get("pref"), 1.0), gradual=bool(cfg.get("gradual", True)),
                       from_today=bool(cfg.get("from_today", True)), primary_balance=float(cfg.get("pb", -2.9)),
                       shocks=shocks)


def _q(ts: pd.Timestamp) -> str:
    return f"Q{ts.quarter} {ts.year}"


def summary(runs: dict, s: sc.Settings) -> list[str]:
    """Plain-language account of one run, every number computed.

    Takes: lab() result, the Settings used. Returns: list of HTML paragraphs.
    """
    paras = []
    names = {"ours": "our bank", "taylor": "the Taylor rule"}
    for r in ("ours", "taylor"):
        f = runs[r]
        pi, pu = f["infl"].idxmax(), f["unrate"].idxmax()
        txt = (f"Under <b>{names[r]}</b>, inflation peaks at <b>{f.at[pi, 'infl']:.1f}%</b> ({_q(f.at[pi, 'date'])}) "
               f"and unemployment at <b>{f.at[pu, 'unrate']:.1f}%</b> ({_q(f.at[pu, 'date'])}). ")
        floor = f.index[f["rate"] < 0.13]
        if len(floor):
            txt += (f"The rate reaches the floor in {_q(f.at[floor[0], 'date'])} and stays there "
                    f"{len(floor)} quarter{'s' if len(floor) > 1 else ''}; bond purchases peak at "
                    f"{f['qe_gdp'].max():.0f}% of GDP above normal.")
        else:
            txt += f"The rate ranges from {f['rate'].min():.2f}% to {f['rate'].max():.2f}%; it never needs the floor."
        paras.append(txt)
    lo, lt = runs["ours"]["loss"].iloc[-1], runs["taylor"]["loss"].iloc[-1]
    better = lo < lt
    gap = abs(lo - lt) / max(lo, lt) * 100 if max(lo, lt) > 0 else 0
    if gap < 5:
        paras.append(f"<b>A draw:</b> the two rules miss the mandate by about the same amount ({lo:.1f} vs {lt:.1f}).")
    else:
        ours, tay = runs["ours"], runs["taylor"]
        why = ("it moves the rate sooner and further, so the gaps close without the long swings that the Taylor "
               "rule's slow, smoothed response creates" if better else
               "moving hard and early cost more than it saved here: our rule pushed unemployment further from its "
               "natural rate than the shock alone required")
        paras.append(f"<b>{'Our bank' if better else 'The Taylor rule'} does better</b>: total mandate miss "
                     f"{min(lo, lt):.1f} vs {max(lo, lt):.1f} ({gap:.0f}% lower). "
                     + (why[0].upper() + why[1:] + "." if better else "For our rule, " + why + "."))
    o = runs["ours"]
    d0 = o["dollar"].iloc[0]
    dmax = o["dollar"].iloc[(o["dollar"] - d0).abs().argmax()]
    if o["tp"].abs().max() > 0.01:
        k = int(o["tp"].abs().idxmax())
        expect = o.at[k, "ten"] - o.at[0, "ten"] - o.at[k, "tp"]
        paras.append(f"The term premium moves by up to <b>{o.at[k, 'tp']:+.2f} pts</b>, but by then the expected path of "
                     f"our bank's rate moves the 10-year by <b>{expect:+.2f} pts</b>: the bank "
                     + ("offsets part of the market shock with its own response." if expect * o.at[k, "tp"] < 0 else
                        "adds to the move."))
    paras.append(f"Markets, under our bank: the 10-year yield moves between {o['ten'].min():.2f}% and "
                 f"{o['ten'].max():.2f}%, and the dollar index goes as far as {dmax:.1f} "
                 f"({(dmax / d0 - 1) * 100:+.1f}% from {d0:.1f}). Federal debt ends at "
                 f"<b>{o['debt_gdp'].iloc[-1]:.0f}% of GDP</b> ({runs['taylor']['debt_gdp'].iloc[-1]:.0f}% under the "
                 f"Taylor rule), with net interest peaking at {o['interest_gdp'].max():.1f}% of GDP, assuming a primary "
                 f"balance of {s.primary_balance:+.1f}% of GDP.")
    return paras


def _payload(cfg: dict, autoplay: bool) -> dict:
    """Takes a config and whether to play on arrival. Returns the JSON the component draws."""
    s = settings(cfg)
    runs = outputs.lab(s)
    labels = [f"{d.year} Q{d.quarter}" for d in runs["ours"]["date"]]
    windows = [{"label": sc.SHOCKS[sh.kind]["label"], "start": sh.start, "end": sh.start + sh.quarters}
               for sh in s.shocks]
    cal = outputs.calibration()
    nonce = hashlib.md5(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:10]
    return {
        "nonce": nonce, "autoplay": autoplay, "labels": labels, "windows": windows,
        "u_star": cal["u_star"], "rstar": cal["rstar"], "tokens": theme.TOKENS, "config": cfg,
        "shocks": [{"key": k, **{f: v[f] for f in ("label", "unit", "max", "size", "quarters", "blurb")}}
                   for k, v in sc.SHOCKS.items()],
        "presets": {k: {kind: list(spec) for kind, spec in v.items()} for k, v in sc.PRESETS.items()},
        "prefs": sc.PREFERENCES,
        "runs": {r: {c: np.round(runs[r][c].to_numpy(dtype=float), 4).tolist() for c in COLS} for r in ("ours", "taylor")},
        "logs": {"ours": runs["log_ours"], "taylor": runs["log_taylor"]},
        "summary": summary(runs, s),
    }


def _save() -> None:
    """Callback: keep the latest config so it survives switching pages."""
    state = st.session_state.get("shocklab")
    if state and state.get("config"):
        st.session_state["lab_cfg"] = state["config"]


def shock_lab(preset: str | None = None) -> dict:
    """Renders the Shock lab. Takes an optional preset to load. Returns the config in use."""
    if preset and preset in sc.PRESETS and st.session_state.get("lab_preset_applied") != preset:
        st.session_state["lab_preset_applied"] = preset      # apply a ?preset= link once, then let the user edit
        st.session_state["lab_cfg"] = default_config(preset)
        st.session_state.pop("shocklab", None)
    cfg = st.session_state.get("lab_cfg") or default_config()
    _COMPONENT(data=_payload(cfg, autoplay=True), default={"config": cfg}, on_config_change=_save,
               key="shocklab")
    return cfg
