"""Palette, typography and the global stylesheet."""

# ---- Palette ---------------------------------------------------------------------------
BG = "#0a0d13"
PANEL = "#0e121a"
RULE = "rgba(255,255,255,0.07)"
TEXT = "#ebe5d9"      # ivory
MUTED = "#8d95a3"
FAINT = "#5a6270"
GOLD = "#c6a66b"
INFLATION = "#efe6d2"  # core PCE line: ivory
POLICY = "#7fa6d8"     # fed funds line: steel blue
MODEL = GOLD           # any model output (rule paths, forecasts) is drawn in gold

DISPLAY = "'Jost', 'Avenir Next', 'Helvetica Neue', sans-serif"
FIGURES = "'Source Serif 4', 'Iowan Old Style', Georgia, serif"

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500;600&family=Source+Serif+4:opsz,wght@8..60,300;8..60,400;8..60,500&display=swap');

:root {{
  --bg:{BG}; --panel:{PANEL}; --rule:{RULE}; --text:{TEXT}; --muted:{MUTED};
  --faint:{FAINT}; --gold:{GOLD}; --infl:{INFLATION}; --pol:{POLICY};
  --display:{DISPLAY}; --figures:{FIGURES};
}}

/* ---- Streamlit chrome ---- */
html, body, .stApp, [data-testid="stAppViewContainer"] {{ background: var(--bg); color: var(--text); }}
.stApp, .stApp p, .stApp span, .stApp div, .stApp a, .stApp button {{ font-family: var(--display); }}
[data-testid="stDecoration"], [data-testid="stStatusWidget"], [data-testid="stToolbarActions"],
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"], footer {{ display:none !important; }}
[data-testid="stHeader"] {{ background: transparent !important; pointer-events: none; }}
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"] button {{ pointer-events: auto; color: var(--text) !important; }}
[data-testid="stMainBlockContainer"] {{ padding: 0 2.25rem 3rem; max-width: 1480px; }}
[data-testid="stVerticalBlock"] {{ gap: 1rem; }}
.stElementContainer:has(> .stHtml style:only-child) {{ display:none; }}
[data-testid="stIconMaterial"] {{ font-family: 'Material Symbols Rounded' !important; }}
[data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
.stMarkdown p {{ margin: 0; }}

/* ---- Sidebar ---- */
[data-testid="stSidebar"] {{ background: #080b10; border-right: 1px solid var(--rule); min-width: 236px !important; max-width: 236px !important; }}
[data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"] {{ display:none; }}
[data-testid="stSidebarUserContent"] {{ padding: 2.4rem 0 1.5rem; height: 100vh; display:flex; flex-direction:column; }}
[data-testid="stSidebarUserContent"] > div:first-child {{ flex:1; }}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {{ gap: 0; height: 100%; }}
[data-testid="stSidebarContent"] {{ padding: 0 !important; scrollbar-gutter: auto !important; overflow-x: hidden; }}
[data-testid="stSidebarUserContent"] {{ padding-left: 0 !important; padding-right: 0 !important; width: 100%; }}
[data-testid="stSidebarUserContent"] .stElementContainer, [data-testid="stSidebarUserContent"] .stLayoutWrapper {{ width: 100%; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a {{
  background: transparent !important; border-radius: 0; padding: .8rem 1.7rem; margin: 0; border-left: 2px solid transparent;
  transition: background .2s ease, border-color .2s ease;
}}
[data-testid="stSidebar"] [data-testid="stPageLink"] a span {{ color: var(--muted); font-size: .95rem; letter-spacing: .02em; transition: color .2s ease; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.03) !important; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover span {{ color: var(--text); }}
[data-testid="stSidebar"] [data-testid="stIconMaterial"] {{ font-size: 1.2rem; color: var(--faint); margin-right: .8rem; transition: color .2s ease; }}
.brand {{ text-align:center; padding: 0 1.2rem 1.9rem; margin-bottom: 1.2rem; border-bottom: 1px solid var(--rule); }}
.brand svg {{ width: 74px; height: 74px; margin: 0 auto 1.15rem; display:block; }}
.brand .name {{ font-size: 1.02rem; letter-spacing: .42em; font-weight: 500; line-height: 1.55; margin-right: -.42em; color: var(--text); }}
.brand .sub {{ font-size: .64rem; letter-spacing: .26em; color: var(--muted); margin-top: .7rem; text-transform: uppercase; }}
.stElementContainer:has(.side-foot) {{ margin-top: auto; }}
.side-foot {{ padding: 1.2rem 1.6rem 0; border-top: 1px solid var(--rule); font-size: .72rem; line-height: 1.6; color: var(--faint); }}
.side-foot b {{ font-weight: 500; color: var(--muted); display:block; letter-spacing: .16em; font-size: .62rem; text-transform: uppercase; margin-bottom: .2rem; }}

/* ---- Shared type ---- */
.eyebrow {{ font-size: .7rem; letter-spacing: .3em; text-transform: uppercase; color: var(--muted); font-weight: 500; }}
.title-caps {{ font-size: 1.12rem; letter-spacing: .38em; text-transform: uppercase; font-weight: 400; color: var(--text); }}
.fig {{ font-family: var(--figures); font-variant-numeric: lining-nums tabular-nums; font-weight: 400; }}
.muted {{ color: var(--muted); }} .faint {{ color: var(--faint); }}
code.path {{ font-family: ui-monospace, 'SF Mono', Menlo, monospace; font-size: .78em; color: var(--muted); background: rgba(255,255,255,.04); padding: .08em .38em; border-radius: 3px; }}

@keyframes rise {{ from {{ opacity:0; transform: translateY(6px); }} to {{ opacity:1; transform:none; }} }}
.rise {{ animation: rise .55s cubic-bezier(.2,.7,.2,1) both; }}

/* ---- Hero ---- */
.hero {{ position: relative; height: 252px; margin: 0 -2.25rem 1.6rem; padding: 0 2.25rem; overflow: hidden; border-bottom: 1px solid var(--rule);
  background:
    radial-gradient(70% 120% at 86% 0%, rgba(214,178,120,.20), rgba(214,178,120,0) 60%),
    radial-gradient(60% 90% at 100% 100%, rgba(60,86,128,.28), rgba(60,86,128,0) 70%),
    linear-gradient(180deg, #121722 0%, {BG} 100%);
}}
.hero.compact {{ height: 188px; }}
.hero .facade {{ position:absolute; right: 0; bottom: -1px; height: 92%; opacity: .55;
  -webkit-mask-image: linear-gradient(90deg, transparent 0%, #000 45%); mask-image: linear-gradient(90deg, transparent 0%, #000 45%); }}
.hero .copy {{ position: relative; height: 100%; display:flex; flex-direction:column; justify-content:flex-end; padding-bottom: 2.4rem; }}
.hero h1 {{ font-family: var(--display); font-weight: 400; font-size: 3.3rem; letter-spacing: .2em; line-height: 1; margin: 0 0 1.05rem; padding: 0; color: #f3eee4; text-transform: uppercase; }}
.hero.compact h1 {{ font-size: 2.5rem; }}
.hero .meta {{ font-size: .72rem; letter-spacing: .3em; text-transform: uppercase; color: var(--muted); }}
.hero .meta span + span::before {{ content: "·"; margin: 0 .9em; color: var(--faint); }}

/* ---- Panels ---- */
.st-key-chart_panel, .st-key-policy_panel {{
  background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; height: 100%;
  animation: rise .55s cubic-bezier(.2,.7,.2,1) both;
}}
.st-key-chart_panel {{ padding: 1.55rem 1.6rem .6rem 1.75rem; gap: .2rem; }}
.st-key-policy_panel {{ padding: 1.55rem 1.6rem 1.5rem; animation-delay: .06s; }}
[data-testid="stHorizontalBlock"]:has(.st-key-chart_panel) {{ align-items: stretch; gap: 1rem; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-chart_panel), [data-testid="stLayoutWrapper"]:has(> .st-key-policy_panel) {{ flex: 1 1 auto; }}

.chart-head {{ display:flex; justify-content:space-between; align-items:flex-start; gap: 1rem; }}
.legend {{ display:flex; flex-wrap: wrap; gap: .5rem 2.1rem; margin-top: 1.1rem; }}
.legend .item {{ display:flex; align-items: baseline; gap: .6rem; }}
.legend .swatch {{ width: 18px; height: 0; border-top: 2px solid; transform: translateY(-4px); }}
.legend .swatch.dash {{ border-top-style: dashed; border-top-width: 1px; }}
.legend .lbl {{ font-size: .8rem; color: var(--muted); }}
.legend .val {{ font-size: 1.05rem; color: var(--text); }}
.legend .when {{ font-size: .7rem; color: var(--faint); letter-spacing: .04em; }}

/* Range selector (st.segmented_control) */
.st-key-range [data-testid="stButtonGroup"] {{ justify-content: flex-end; }}
.st-key-range [data-testid="stButtonGroup"] > div {{ flex-wrap: nowrap; }}
.st-key-range button {{ background: transparent !important; border: 1px solid transparent !important; color: var(--faint) !important;
  font-size: .72rem !important; letter-spacing: .12em; min-height: 1.9rem !important; padding: 0 .5rem !important; white-space: nowrap; border-radius: 3px !important; transition: color .2s, border-color .2s; }}
.st-key-range button p {{ font-size: .72rem !important; }}
.st-key-range button:hover {{ color: var(--text) !important; }}
.st-key-range button[kind$="Active"], .st-key-range button[aria-checked="true"] {{ color: var(--text) !important; border-color: rgba(198,166,107,.45) !important; }}

/* ---- Policy panel ---- */
.policy .head {{ display:flex; flex-wrap: wrap; justify-content:space-between; align-items: baseline; gap: .4rem 1rem; }}
.policy .head .eyebrow {{ white-space: nowrap; }}
.policy .decision {{ display:flex; gap: 1.05rem; margin: 1.4rem 0 1.25rem; }}
.policy .bar {{ width: 3px; border-radius: 2px; background: linear-gradient(180deg, var(--gold), rgba(198,166,107,.15)); flex: none; }}
.policy .bar.off {{ background: linear-gradient(180deg, rgba(255,255,255,.18), rgba(255,255,255,.03)); }}
.policy .action {{ font-size: 3.1rem; letter-spacing: .1em; font-weight: 500; line-height: 1; color: #f3eee4; }}
.policy .action.pending {{ font-family: var(--figures); font-style: italic; font-weight: 300; font-size: 1.9rem; letter-spacing: 0; color: var(--muted); padding-top: .25rem; }}
.policy .action-sub {{ font-size: .7rem; letter-spacing: .26em; text-transform: uppercase; color: var(--muted); margin-top: .75rem; }}
.policy .action-note {{ font-size: .8rem; line-height: 1.55; color: var(--faint); margin-top: .6rem; max-width: 30ch; }}
.policy .rate {{ font-size: 1.55rem; color: var(--text); margin-top: .55rem; letter-spacing: .02em; }}
.policy .group {{ border-top: 1px solid var(--rule); padding-top: 1rem; margin-top: .95rem; }}
.policy .group .eyebrow {{ font-size: .62rem; margin-bottom: .5rem; display:flex; justify-content: space-between; }}
.policy .row {{ display:grid; grid-template-columns: 1fr auto; align-items: baseline; gap: .2rem 1rem; padding: .36rem 0; }}
.policy .row .k {{ font-size: .84rem; color: var(--muted); }}
.policy .row .v {{ font-size: 1.12rem; color: var(--text); text-align:right; }}
.policy .row .v.none {{ color: var(--faint); }}
.policy .row .d {{ grid-column: 1 / -1; font-size: .68rem; color: var(--faint); letter-spacing: .03em; margin-top: -.1rem; }}
.policy ul.why {{ margin: .2rem 0 0; padding-left: 1rem; font-size: .84rem; line-height: 1.55; color: var(--muted); }}
.policy ul.why li {{ margin-bottom: .3rem; }}

/* ---- Indicator tiles ---- */
.section-head {{ display:flex; justify-content:space-between; align-items: baseline; margin: .9rem 0 .7rem; }}
.section-head .note {{ font-size: .7rem; color: var(--faint); letter-spacing: .04em; }}
.tiles {{ display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 1rem; }}
.tile {{ background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 1.15rem 1.3rem 1rem; display:flex; flex-direction:column;
  transition: border-color .25s ease, transform .25s ease; }}
.tile:hover {{ border-color: rgba(198,166,107,.28); }}
.tile .label {{ font-size: .66rem; letter-spacing: .26em; text-transform: uppercase; color: var(--muted); font-weight: 500; }}
.tile .figline {{ display:flex; align-items: baseline; gap: .85rem; margin-top: .55rem; }}
.tile .value {{ font-size: 2.05rem; line-height: 1.1; color: #f3eee4; }}
.tile .value small {{ font-size: .55em; color: var(--muted); margin-left: .08em; }}
.tile .delta {{ font-size: .78rem; color: var(--muted); white-space: nowrap; }}
.tile .delta .arrow {{ font-size: .62rem; margin-right: .25rem; color: var(--gold); }}
.tile .delta .vs {{ color: var(--faint); margin-left: .3rem; }}
.spark {{ position: relative; height: 46px; margin: .95rem 0 .85rem; }}
.spark svg {{ width:100%; height:100%; display:block; overflow: visible; }}
.spark .dot {{ position:absolute; right: -3px; width: 6px; height: 6px; margin-top: -3px; border-radius: 50%; background: var(--text); box-shadow: 0 0 0 3px rgba(235,229,217,.12); }}
.tile .context {{ font-size: .78rem; color: var(--muted); padding-top: .7rem; border-top: 1px solid var(--rule); }}
.tile .context .fig {{ color: var(--text); }}
.tile .foot {{ font-size: .66rem; color: var(--faint); margin-top: .45rem; letter-spacing: .03em; }}

/* ---- Outlook ---- */
.outlook {{ position: relative; overflow:hidden; display:grid; grid-template-columns: 1.05fr repeat(4, minmax(0,1fr)); align-items: stretch;
  background: radial-gradient(80% 160% at 0% 100%, rgba(198,166,107,.08), rgba(198,166,107,0) 60%), var(--panel);
  border: 1px solid var(--rule); border-radius: 6px; margin-top: 1rem; }}
.outlook > div {{ padding: 1.35rem 1.5rem; }}
.outlook > div + div {{ border-left: 1px solid var(--rule); }}
.outlook .title-caps {{ color: var(--gold); font-size: 1.05rem; }}
.outlook .eyebrow {{ font-size: .6rem; margin-top: .6rem; display:block; line-height: 1.7; }}
.outlook .k {{ font-size: .82rem; color: var(--muted); }}
.outlook .f {{ font-size: 1.85rem; color: #f3eee4; margin: .3rem 0 .35rem; line-height: 1.15; }}
.outlook .f.none {{ color: var(--faint); }}
.outlook .f .band {{ font-size: .48em; color: var(--muted); margin-left: .4rem; }}
.outlook .last {{ font-size: .72rem; color: var(--faint); }}
.outlook .last .fig {{ color: var(--muted); }}

/* ---- Source line ---- */
.sources {{ margin-top: 1.5rem; font-size: .72rem; max-width: 1100px; line-height: 1.7; color: var(--faint); letter-spacing: .02em; }}
.sources b {{ font-weight: 500; color: var(--muted); }}

/* ---- Placeholder pages ---- */
.stub {{ max-width: 720px; padding: .4rem 0 0; }}
.stub p.lead {{ font-family: var(--figures); font-size: 1.35rem; line-height: 1.55; color: var(--text); font-weight: 300; margin: 0 0 2rem; }}
.stub .feeds {{ border-top: 1px solid var(--rule); }}
.stub .feed {{ display:grid; grid-template-columns: 15rem 1fr; gap: 1rem; padding: .95rem 0; border-bottom: 1px solid var(--rule); font-size: .86rem; color: var(--muted); }}
.stub .feed .what {{ color: var(--text); }}

/* ---- Responsive ---- */
@media (max-width: 1280px) {{
  .hero .facade {{ height: 62%; opacity: .22; }}
  .tiles {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
  .outlook {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
  .outlook > div:first-child {{ grid-column: 1 / -1; border-bottom: 1px solid var(--rule); }}
  .outlook > div:nth-child(4) {{ border-left: none; }}
  .outlook > div:nth-child(n+4) {{ border-top: 1px solid var(--rule); }}
}}
@media (max-width: 1100px) {{
  [data-testid="stHorizontalBlock"]:has(.st-key-chart_panel) {{ flex-wrap: wrap; }}
  [data-testid="stHorizontalBlock"]:has(.st-key-chart_panel) > [data-testid="stColumn"] {{ min-width: 100% !important; }}
}}
@media (max-width: 760px) {{
  [data-testid="stSidebarHeader"] {{ display: flex !important; justify-content: flex-end; }}
  [data-testid="stSidebarCollapseButton"] {{ display: block !important; }}
  .hero .facade {{ display: none; }}
  .st-key-chart_panel, .st-key-policy_panel {{ padding-left: 1.1rem; padding-right: 1.1rem; }}
  [data-testid="stMainBlockContainer"] {{ padding: 0 1rem 2rem; }}
  .hero {{ margin: 0 -1rem 1.2rem; padding: 0 1rem; height: 200px; }}
  .hero h1 {{ font-size: 2.1rem; letter-spacing: .14em; }}
  .tiles, .outlook {{ grid-template-columns: 1fr; }}
  .outlook > div + div {{ border-left: none; border-top: 1px solid var(--rule); }}
  .stub .feed {{ grid-template-columns: 1fr; gap: .2rem; }}
}}
"""
