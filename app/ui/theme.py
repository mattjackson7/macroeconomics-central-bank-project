"""Design tokens and the global stylesheet: a dark, high-contrast control-room look.

Every colour has one meaning and is used for nothing else:
    OURS    our bank's rule              TAYLOR  estimated Taylor rule (the Fed's past behaviour)
    FED     the actual Fed / history     SHOCK   shocks and alerts   (same meanings as report/figures)
    QE      the balance sheet / ELB      GOOD/BAD deltas judged against the mandate
"""

# ---- Tokens ---------------------------------------------------------------------------------
BG = "#111317"
PANEL = "#171a1f"
RAISED = "#1d2127"
RULE = "#2a2e35"
GRID = "#262a31"
TEXT = "#eef0f2"
BODY = "#c8ccd2"
MUTED = "#9aa0a8"

OURS = "#ff7a1a"
TAYLOR = "#2bb673"
FED = "#5b9cf0"        # blue, as in report/figures (plot_rates.py ACTUAL), lifted for a dark background
SHOCK = "#ff4d4d"
QE = "#b48cff"
TARGET = "#9aa0a8"
GOOD = "#2bb673"
BAD = "#ff6b5b"

SANS = "'IBM Plex Sans', system-ui, sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, monospace"

BANK = "Model Fed"
BANK_SUB = "A rule-based central bank for the U.S."

TOKENS = {k: v for k, v in globals().items() if k.isupper() and isinstance(v, str)}

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

:root {{
  --bg:{BG}; --panel:{PANEL}; --raised:{RAISED}; --rule:{RULE}; --text:{TEXT}; --body:{BODY}; --muted:{MUTED};
  --ours:{OURS}; --taylor:{TAYLOR}; --fed:{FED}; --shock:{SHOCK}; --qe:{QE}; --good:{GOOD}; --bad:{BAD};
  --sans:{SANS}; --mono:{MONO}; --fs: 1;
}}

/* ---- Streamlit chrome ---- */
html, body, .stApp, [data-testid="stAppViewContainer"] {{ background: var(--bg); color: var(--body); }}
.stApp, .stApp p, .stApp span, .stApp div, .stApp label, .stApp button, .stApp li {{ font-family: var(--sans); }}
[data-testid="stDecoration"], [data-testid="stStatusWidget"], [data-testid="stToolbarActions"],
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"], footer, [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] {{ display:none !important; }}
[data-testid="stHeader"] {{ display:none; }}
[data-testid="stMainBlockContainer"] {{ padding: 0 1.5rem 3rem; max-width: 1560px; }}
[data-testid="stVerticalBlock"] {{ gap: .75rem; }}
.stElementContainer:has(> .stHtml style:only-child) {{ display:none; }}
[data-testid="stIconMaterial"] {{ font-family: 'Material Symbols Rounded' !important; }}
.stMarkdown p {{ margin: 0; }}
.stApp p, .stApp li {{ font-size: calc(15px * var(--fs)); line-height: 1.55; }}

/* ---- Top bar ---- */
.st-key-topbar {{ position: sticky; top: 0; z-index: 50; background: var(--bg); border-bottom: 1px solid var(--rule);
  margin: 0 -1.5rem .9rem; padding: .55rem 1.5rem 0; gap: 0; }}
.bar {{ display:flex; align-items:center; gap: 1.6rem; min-height: 40px; }}
.brand {{ display:flex; align-items:center; gap:.6rem; color: var(--text); white-space: nowrap; }}
.brand svg {{ width: 34px; height: 18px; }}
.brand b {{ font-family: var(--mono); font-weight: 600; font-size: 15px; letter-spacing: -.01em; }}
.brand span {{ font-size: 13px; color: var(--muted); }}
.readouts {{ display:flex; gap: 1.4rem; margin-left: auto; flex-wrap: wrap; justify-content:flex-end; }}
.ro {{ display:flex; align-items: baseline; gap:.45rem; white-space: nowrap; }}
.ro .k {{ font-size: 12.5px; color: var(--muted); }}
.ro .v {{ font-family: var(--mono); font-size: 14px; color: var(--text); font-variant-numeric: tabular-nums; }}
.ro .v.ours {{ color: var(--ours); }}
.st-key-tabs [data-testid="stHorizontalBlock"] {{ gap: 0; flex-wrap: nowrap; overflow-x:auto; }}
.st-key-tabs [data-testid="stColumn"] {{ width: auto !important; flex: 0 0 auto !important; min-width: 0 !important; }}
.st-key-tabs [data-testid="stPageLink"] a {{ background: transparent !important; border-radius: 0; padding: .55rem .95rem .6rem;
  border-bottom: 2px solid transparent; margin: 0; }}
.st-key-tabs [data-testid="stPageLink"] a span, .st-key-tabs [data-testid="stPageLink"] a p {{ color: var(--muted) !important; font-size: 14px; font-weight: 500; }}
.st-key-tabs [data-testid="stPageLink"] a:hover span, .st-key-tabs [data-testid="stPageLink"] a:hover p {{ color: var(--text) !important; }}
.st-key-tabs [data-testid="stIconMaterial"] {{ display:none; }}

/* ---- Type ---- */
h1.headline {{ font-family: var(--sans); font-weight: 600; font-size: calc(30px * var(--fs)); line-height: 1.22; color: var(--text);
  letter-spacing: -.015em; margin: .4rem 0 .35rem; padding: 0; max-width: 34ch; }}
h1.headline em {{ font-style: normal; color: var(--ours); }}
.dek {{ font-size: calc(16px * var(--fs)); color: var(--body); max-width: 78ch; line-height: 1.55; }}
.kicker {{ font-family: var(--mono); font-size: 12.5px; color: var(--muted); margin-bottom: .1rem; }}
h3.ph {{ font-family: var(--sans); font-size: calc(16px * var(--fs)); font-weight: 600; color: var(--text); margin: 0 0 .15rem; padding: 0; line-height: 1.35; }}
.sub {{ font-size: 13.5px; color: var(--muted); line-height: 1.5; }}
.num {{ font-family: var(--mono); font-variant-numeric: tabular-nums; }}
.ours {{ color: var(--ours); }} .taylor {{ color: var(--taylor); }} .fed {{ color: var(--fed); }} .qe {{ color: var(--qe); }}
.good {{ color: var(--good); }} .bad {{ color: var(--bad); }} .muted {{ color: var(--muted); }}

/* ---- Panels (st.container(key="panel_*")) ---- */
[class*="st-key-panel"] {{ background: var(--panel); border: 1px solid var(--rule); border-radius: 4px; padding: 1rem 1.1rem .9rem; height: 100%; }}
[data-testid="stHorizontalBlock"]:has([class*="st-key-panel"]) {{ align-items: stretch; }}
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-panel"]) {{ flex: 1 1 auto; }}

/* ---- Stat blocks ---- */
.stats {{ display:grid; grid-template-columns: repeat(var(--cols, 4), minmax(0,1fr)); border: 1px solid var(--rule); border-radius: 4px; background: var(--panel); }}
.stat {{ padding: .8rem 1rem .75rem; }}
.stat + .stat {{ border-left: 1px solid var(--rule); }}
.stat .k {{ font-size: 13px; color: var(--muted); }}
.stat .v {{ font-family: var(--mono); font-size: calc(24px * var(--fs)); color: var(--text); margin-top: .15rem; line-height: 1.2; font-variant-numeric: tabular-nums; }}
.stat .v small {{ font-size: .6em; color: var(--muted); margin-left: .15em; }}
.stat .d {{ font-size: 13px; color: var(--body); margin-top: .25rem; }}

/* ---- Tables ---- */
table.t {{ width:100%; border-collapse: collapse; font-size: 14px; }}
table.t th {{ text-align:left; font-weight: 500; color: var(--muted); font-size: 12.5px; padding: .35rem .5rem; border-bottom: 1px solid var(--rule); }}
table.t td {{ padding: .45rem .5rem; border-bottom: 1px solid var(--grid, {GRID}); color: var(--body); vertical-align: top; }}
table.t td.n, table.t th.n {{ text-align: right; font-family: var(--mono); font-variant-numeric: tabular-nums; }}
table.t tr:last-child td {{ border-bottom: none; }}

/* ---- Callouts ---- */
.callout {{ border-left: 3px solid var(--c, var(--ours)); background: var(--raised); padding: .7rem .9rem; border-radius: 0 4px 4px 0; }}
.callout p + p {{ margin-top: .45rem; }}
.statement {{ font-size: calc(15.5px * var(--fs)); line-height: 1.65; color: var(--body); }}
.statement p + p {{ margin-top: .6rem; }}
.statement b {{ color: var(--text); font-weight: 600; }}
.notes {{ font-size: 13.5px; color: var(--muted); line-height: 1.6; max-width: 110ch; }}
.notes b {{ color: var(--body); font-weight: 500; }}
ul.plain {{ margin: .2rem 0 0; padding-left: 1.1rem; }}
ul.plain li {{ margin-bottom: .35rem; color: var(--body); }}

/* ---- Native widgets ---- */
[data-testid="stWidgetLabel"] p {{ font-size: 13.5px !important; color: var(--muted) !important; }}
[data-testid="stButtonGroup"] button {{ border-radius: 3px !important; }}
[data-testid="stButtonGroup"] button p {{ font-size: 13.5px !important; }}
[data-testid="stSlider"] [data-testid="stSliderThumbValue"] {{ font-family: var(--mono); }}

/* ---- Present mode ---- */
.present {{ --fs: 1.22; }}

@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
@media (max-width: 900px) {{
  .readouts {{ display:none; }}
  .stats {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
  .stat:nth-child(3) {{ border-left: none; }}
  .stat:nth-child(n+3) {{ border-top: 1px solid var(--rule); }}
}}
"""
