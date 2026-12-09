"""Colours and the stylesheet: a dark policy console.

The page is near-black with panels separated by hairlines; text is white or grey and numbers are set in
a monospace face, so the screen reads as an instrument. Colour is kept for meaning only: blue (the brand
colour) is our rule, violet the Taylor rule, grey history. Green and red mean only good and bad for our rule,
so no chart line uses them.
"""

# Surfaces
BG = "#0b0f16"        # page
PANEL = "#121823"     # panels and charts
RAISED = "#1a2230"    # inputs, hover, the active step
LINE = "#263041"      # hairlines
GRID = "#1f2836"      # chart gridlines

# Text (contrast on PANEL)
WHITE = "#f3f5f8"     # headings, big numbers   (17:1)
TEXT = "#c9d0db"      # body                    (11:1)
MUTED = "#8e98a9"     # labels, notes           (6.1:1)

# Brand colour: the mark, our rule's line and every accent
BRAND = "#7fb2ff"

# Chart lines, one colour per rule everywhere
OURS = BRAND
TAYLOR = "#c49bff"
HISTORY = "#a4abb6"

# Good and bad for our rule: wins, costs, and the assistant's coloured numbers
GOOD = "#4ade80"
BAD = "#f87171"
SHADE = "rgba(255, 255, 255, 0.045)"   # crisis periods

SANS = '"Source Sans", "Source Sans 3", "Source Sans Pro", "Segoe UI", sans-serif'
MONO = '"Source Code Pro", ui-monospace, "SFMono-Regular", Menlo, monospace'

# The mark: a policy dial. Ticks run cut → hold → raise; the needle sits on today's call
LOGO = f"""<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">
<defs><linearGradient id="lg-bg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#1d2b45"/><stop offset="1" stop-color="#0e1522"/></linearGradient>
<linearGradient id="lg-arc" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="{BRAND}" stop-opacity=".25"/><stop offset="1" stop-color="{BRAND}"/></linearGradient></defs>
<rect x=".5" y=".5" width="33" height="33" rx="9" fill="url(#lg-bg)" stroke="#2c3b57"/>
<path d="M7.5 22.5 A 9.5 9.5 0 0 1 26.5 22.5" fill="none" stroke="url(#lg-arc)" stroke-width="2.6"
 stroke-linecap="round"/>
<g stroke="{WHITE}" stroke-width="1.3" stroke-linecap="round" opacity=".55">
<path d="M17 9.2 V 10.9"/><path d="M10.4 12.1 L 11.6 13.3"/><path d="M23.6 12.1 L 22.4 13.3"/></g>
<path d="M17 22.5 L 22.6 15.6" stroke="{WHITE}" stroke-width="2.2" stroke-linecap="round"/>
<circle cx="17" cy="22.5" r="2.4" fill="{WHITE}"/><circle cx="17" cy="22.5" r="1" fill="#0e1522"/></svg>"""

NAV_H = 64   # px

CSS = f"""
/* Hide Streamlit's own chrome */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stHeader"],
[data-testid="stToolbar"], [data-testid="stDecoration"], footer {{ display: none !important; }}

[data-testid="stApp"] {{ background: {BG}; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1320px; padding: 0 2rem 3rem; }}
html, body, [data-testid="stApp"] {{ font-size: 17px; color: {TEXT}; }}
p, li {{ line-height: 1.5; }}
b, strong {{ color: {WHITE}; }}
.mono {{ font-family: {MONO}; font-variant-numeric: tabular-nums; }}

/* ---- App bar: brand | steps | data stamp, one row, {NAV_H}px tall, full width ---- */
.st-key-topbar {{ background: {PANEL}; border-bottom: 1px solid {LINE}; height: {NAV_H}px; min-height: {NAV_H}px;
                  width: 100vw !important; max-width: 100vw; margin: 0 0 1.6rem calc(50% - 50vw);
                  padding: 0 calc(50vw - 50%); box-sizing: border-box; position: sticky; top: 0;
                  z-index: 50; flex-wrap: nowrap !important; }}
.st-key-topbar > div {{ height: {NAV_H}px; }}
.brand {{ display: flex; align-items: center; gap: .65rem; white-space: nowrap; height: {NAV_H}px; }}
.brand svg {{ flex: none; display: block; }}
.brand .name {{ font-weight: 700; font-size: 1.12rem; color: {WHITE}; letter-spacing: .02em; }}
.brand .name i {{ font-style: normal; color: {BRAND}; }}
.brand .sep {{ width: 1px; height: 18px; background: {LINE}; }}
.brand .tag {{ font-size: .86rem; color: {MUTED}; }}
.st-key-steps {{ height: {NAV_H}px; gap: .15rem !important; flex-wrap: nowrap !important; }}
.st-key-steps [data-testid="stPageLink"] a {{ height: {NAV_H}px; padding: 0 1rem; border-radius: 0; margin: 0;
    border-bottom: 2px solid transparent; display: flex; align-items: center; gap: .55rem; background: none; }}
.st-key-steps [data-testid="stPageLink"] a span,
.st-key-steps [data-testid="stPageLink"] a p {{ color: {MUTED} !important; font-size: .95rem; font-weight: 600;
    white-space: nowrap; }}
.st-key-steps [data-testid="stPageLink"] a:hover {{ background: {RAISED}; }}
.st-key-steps [data-testid="stPageLink"] a:hover p {{ color: {WHITE} !important; }}
.stamp {{ font-family: {MONO}; font-size: .8rem; color: {MUTED}; white-space: nowrap; display: flex;
          align-items: center; gap: .5rem; height: {NAV_H}px; }}
.stamp b {{ color: {TEXT}; font-weight: 500; }}

/* ---- Step heading ---- */
.kicker {{ font-family: {MONO}; color: {BRAND}; font-size: .76rem; font-weight: 500; letter-spacing: .12em;
           text-transform: uppercase; }}
h1.title {{ font-family: {SANS}; color: {WHITE}; font-size: 2.25rem; font-weight: 750; line-height: 1.15;
            letter-spacing: -.02em; margin: .35rem 0 .5rem; padding: 0; }}
.takeaway {{ font-size: 1.12rem; color: #a9b3c2; margin: 0 0 1.5rem; max-width: 60rem; line-height: 1.55; }}
.takeaway b {{ color: {WHITE}; font-weight: 700; }}

/* ---- Panels: every bordered block on every step ---- */
.st-key-decision, .st-key-inputs, .st-key-story, .st-key-chart, .st-key-cost_chart, [class*="st-key-controls"], .st-key-sum {{
    background: {PANEL}; border: 1px solid {LINE}; border-radius: 8px; padding: 1rem 1.2rem .8rem; }}
.ph {{ font-family: {MONO}; font-size: .78rem; color: {MUTED}; letter-spacing: .06em; text-transform: uppercase;
       display: flex; justify-content: space-between; gap: 1rem; padding-bottom: .55rem; margin-bottom: .8rem;
       border-bottom: 1px solid {LINE}; }}
.ph b {{ color: {TEXT}; font-weight: 500; }}

.st-key-decision, .st-key-inputs, .st-key-sum {{ padding-bottom: 1.3rem; }}

/* ---- The decision ---- */
.dec {{ display: flex; align-items: flex-end; gap: 1.4rem; flex-wrap: wrap; }}
.dec-word {{ font-size: 6.2rem; font-weight: 800; color: {WHITE}; line-height: .9; letter-spacing: -.035em; }}
.dec-arrow {{ color: {OURS}; font-size: .5em; vertical-align: .32em; margin-right: .18em; }}
.dec-move {{ font-family: {MONO}; font-size: 1.45rem; color: {WHITE}; line-height: 1.3; padding-bottom: .35rem; }}
.dec-move .s {{ display: block; font-family: {SANS}; font-size: .95rem; color: {MUTED}; }}
.dec-why {{ font-size: 1.05rem; color: {TEXT}; margin: 1rem 0 1.1rem; }}

/* Rate bars: one row per rule on one 0-to-max scale, with the neutral rate marked */
.bars {{ display: grid; grid-template-columns: 9.5rem 1fr 4.2rem; row-gap: .55rem; column-gap: .8rem;
         align-items: center; padding-bottom: .4rem; }}
.bars .k {{ color: {TEXT}; font-size: .95rem; white-space: nowrap; }}
.bars .v {{ font-family: {MONO}; color: {WHITE}; text-align: right; font-size: 1.05rem; }}
.bars .track {{ position: relative; height: 14px; background: {RAISED}; border-radius: 3px; }}
.bars .fill {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 3px; }}
.bars .mark {{ position: absolute; top: -5px; bottom: -5px; border-left: 1.5px dashed {MUTED}; }}
.bars .scale {{ grid-column: 2; position: relative; height: 1.1rem; font-family: {MONO}; font-size: .78rem;
                color: {MUTED}; }}
.bars .scale span {{ position: absolute; transform: translateX(-50%); white-space: nowrap; }}

/* Readings: the inputs, their targets and gaps */
.reading {{ display: flex; justify-content: space-between; align-items: baseline; margin: .1rem 0 -.2rem; }}
.reading .k {{ color: {WHITE}; font-weight: 600; }}
.reading .v {{ font-family: {MONO}; color: {WHITE}; font-size: 1.5rem; }}
.reading-sub {{ font-family: {MONO}; color: {MUTED}; font-size: .82rem; margin: -.4rem 0 .8rem; }}
.reading-sub .up {{ color: {OURS}; }}

/* ---- Number cards ---- */
.stats {{ display: flex; gap: .7rem; margin: 0 0 1rem; flex-wrap: wrap; }}
.stat {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 8px; padding: .75rem 1.05rem .8rem;
         flex: 1 1 0; min-width: 11rem; display: flex; flex-direction: column; gap: .15rem; }}
.stat .l {{ font-family: {MONO}; color: {MUTED}; font-size: .74rem; font-weight: 500; letter-spacing: .07em;
            text-transform: uppercase; }}
.stat .v {{ font-family: {MONO}; font-weight: 500; font-size: 1.75rem; line-height: 1.15; color: {TEXT};
            font-variant-numeric: tabular-nums; letter-spacing: -.02em; }}
.stat .s {{ color: {MUTED}; font-size: .85rem; }}
.stat.ours {{ background: linear-gradient(180deg, rgba(127, 178, 255, .10), rgba(127, 178, 255, .03));
              border-color: rgba(127, 178, 255, .42); flex-grow: 1.25; }}
.stat.ours .l {{ color: {BRAND}; }}
.stat.ours .v {{ color: {WHITE}; font-size: 2.3rem; font-weight: 600; }}
.stat.good .v {{ color: {GOOD}; }}
.stat.bad .v {{ color: {BAD}; }}
.good {{ color: {GOOD}; }}
.bad {{ color: {BAD}; }}
.stats.compact {{ margin-bottom: .8rem; gap: .6rem; }}
.stats.compact .stat {{ padding: .55rem .95rem .6rem; }}
.stats.compact .stat .v {{ font-size: 1.5rem; }}
.stats.compact .stat.ours .v {{ font-size: 1.95rem; }}
.swatch {{ display: inline-block; width: .95rem; height: 3px; border-radius: 2px; vertical-align: middle;
           margin: -2px .45rem 0 0; }}

/* ---- The rate as a sum: box + box + box + box = total ---- */
.sum {{ display: flex; align-items: stretch; gap: .45rem; }}
.sum .part {{ background: {RAISED}; border: 1px solid {LINE}; border-radius: 6px; padding: .65rem .85rem; flex: 1 1 0; }}
.sum .part.total {{ border-color: {OURS}; box-shadow: inset 0 0 0 1px {OURS}; }}
.sum .part .v {{ font-family: {MONO}; font-size: 1.6rem; color: {WHITE}; line-height: 1.15; }}
.sum .part.total .v {{ color: {OURS}; }}
.sum .part .l {{ font-weight: 600; color: {WHITE}; margin-top: .1rem; }}
.sum .part .s {{ color: {MUTED}; font-size: .82rem; line-height: 1.35; }}
.sum .op {{ align-self: center; font-family: {MONO}; font-size: 1.4rem; color: {MUTED}; }}

/* ---- Guided story (step 2) ---- */
.beat-dots {{ display: flex; gap: .3rem; margin: .2rem 0 .8rem; }}
.beat-dots span {{ height: 4px; flex: 1; border-radius: 2px; background: {LINE}; }}
.beat-dots span.on {{ background: {WHITE}; }}
.beat-n {{ font-family: {MONO}; color: {MUTED}; font-size: .8rem; letter-spacing: .04em; }}
.beat-title {{ font-size: 1.55rem; font-weight: 700; color: {WHITE}; line-height: 1.2; margin: .15rem 0 .5rem; }}
.beat-text {{ font-size: 1.08rem; line-height: 1.55; color: {TEXT}; min-height: 8.6em; }}

/* Each rule's call at this moment */
.calls {{ display: grid; grid-template-columns: 7.4rem 1fr; gap: .55rem .6rem; align-items: baseline;
          border-top: 1px solid {LINE}; padding-top: .7rem; margin: .4rem 0 .8rem; }}
.calls .who {{ color: {TEXT}; font-size: .92rem; white-space: nowrap; }}
.calls .act {{ font-weight: 800; color: {WHITE}; font-size: 1.05rem; letter-spacing: .02em; line-height: 1.2; }}
.calls .det {{ font-family: {MONO}; color: {MUTED}; font-size: .8rem; }}

/* ---- Tables ---- */
table.vs, table.log {{ border: none !important; }}
table.vs th, table.vs td, table.log th, table.log td {{ border: none !important; border-bottom: 1px solid {LINE} !important; }}
table.vs {{ width: 100%; border-collapse: collapse; font-size: .97rem; }}
table.vs th {{ text-align: left; color: {MUTED}; font-weight: 600; padding: .45rem .6rem; border-bottom: 1px solid {LINE};
               font-size: .9rem; }}
table.vs td {{ padding: .5rem .6rem; border-bottom: 1px solid {LINE}; color: {TEXT}; }}
table.vs .n {{ text-align: right; font-family: {MONO}; font-size: .92rem; white-space: nowrap; }}
table.vs th.n {{ font-family: {SANS}; font-size: .9rem; }}
table.vs td.win {{ color: {WHITE}; font-weight: 600; }}
table.vs td.win::after {{ content: " ✓"; color: {GOOD}; }}
.section {{ font-family: {MONO}; font-size: .78rem; color: {MUTED}; letter-spacing: .06em; text-transform: uppercase;
            margin: 1rem 0 .4rem; }}

/* Decision log (step 3): one column per quarter */
table.log {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
table.log th {{ font-family: {MONO}; font-weight: 400; color: {MUTED}; font-size: .78rem; text-align: center;
                padding: .3rem .2rem; border-bottom: 1px solid {LINE}; }}
table.log th.who, table.log td.who {{ text-align: left; width: 8.5rem; font-family: {SANS}; }}
table.log td {{ text-align: center; padding: .45rem .2rem; border-bottom: 1px solid {LINE}; line-height: 1.2; }}
table.log td.who {{ color: {TEXT}; font-size: .92rem; }}
table.log .a {{ display: block; font-weight: 700; font-size: .8rem; letter-spacing: .04em; color: {MUTED}; }}
table.log .a.Raise, table.log .a.Cut {{ color: {WHITE}; }}
table.log .r {{ display: block; font-family: {MONO}; font-size: .85rem; color: {TEXT}; }}

.callout {{ background: {PANEL}; border: 1px solid {LINE}; border-left: 3px solid {WHITE}; border-radius: 6px;
            color: {WHITE}; padding: .85rem 1.2rem; font-size: 1.05rem; font-weight: 600; margin: .6rem 0 1rem; }}
.note {{ color: {MUTED}; font-size: .88rem; margin-top: .5rem; }}
.hint {{ color: {MUTED}; font-size: .88rem; margin: -.2rem 0 .5rem; }}
.card-note {{ color: {MUTED}; font-size: .82rem; line-height: 1.35; margin: -.6rem 0 .4rem; }}
.list {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 8px; padding: .8rem 1.1rem; height: 100%; }}
.list h3 {{ font-family: {MONO}; color: {MUTED}; font-size: .78rem; font-weight: 400; letter-spacing: .06em;
            text-transform: uppercase; margin: 0 0 .5rem; padding: 0; }}
.list ul {{ margin: 0; padding-left: 1.1rem; }}
.list li {{ margin-bottom: .25rem; }}

/* ---- Controls ---- */
[data-testid="stWidgetLabel"] p {{ font-weight: 600; color: {TEXT}; font-size: .9rem; }}
[data-testid="stExpander"] details {{ border: 1px solid {LINE}; border-radius: 8px; background: {PANEL}; }}
[data-testid="stExpander"] summary p {{ font-weight: 600; color: {TEXT}; }}
[data-testid="stBaseButton-primary"] {{ background: {WHITE}; border-color: {WHITE}; color: {BG}; }}
[data-testid="stBaseButton-primary"] p {{ color: {BG}; font-weight: 700; }}
[data-testid="stBaseButton-primary"]:hover {{ background: #ffffff; border-color: #ffffff; color: {BG}; }}
[data-testid="stSliderThumbValue"] {{ font-family: {MONO}; }}

/* ---- Ask AI: a round button fixed bottom right, its chat opens above it ---- */
.st-key-askai {{ position: fixed; right: 1.6rem; bottom: 1.4rem; z-index: 999; width: auto !important; }}
.st-key-askai [data-testid="stPopover"] button {{ background: {BRAND}; border: none; border-radius: 999px;
    padding: .55rem 1.15rem .55rem 1rem; box-shadow: 0 10px 28px rgba(0, 0, 0, .5); }}
.st-key-askai [data-testid="stPopover"] button p, .st-key-askai [data-testid="stPopover"] button span {{
    color: {BG} !important; font-weight: 700; }}
.st-key-askai [data-testid="stPopover"] button:hover {{ filter: brightness(1.08); }}
[data-testid="stPopoverBody"]:has(.ai-head) {{ width: 430px; max-width: calc(100vw - 2rem); background: {PANEL};
    border: 1px solid {LINE}; }}
.ai-head {{ display: flex; flex-direction: column; gap: .1rem; padding-bottom: .5rem; border-bottom: 1px solid {LINE}; }}
.ai-head b {{ font-size: 1.02rem; }}
.ai-head span {{ color: {MUTED}; font-size: .84rem; }}
.ai-empty {{ color: {MUTED}; font-size: .88rem; margin: .3rem 0 .6rem; }}
.st-key-askai_chat [data-testid="stChatMessage"] {{ padding: .35rem 0; background: none; gap: .6rem; }}
.st-key-askai_chat [data-testid="stChatMessage"] p, .st-key-askai_chat [data-testid="stChatMessage"] li {{
    font-size: .93rem; }}

/* ---- Previous / next ---- */
.st-key-pager {{ margin-top: 1.4rem; padding-top: 1rem; border-top: 1px solid {LINE}; }}
.st-key-pager [data-testid="stPageLink"] a {{ border: 1px solid {LINE}; border-radius: 6px; padding: .45rem .9rem;
    background: {PANEL}; }}
.st-key-pager [data-testid="stPageLink"] a span,
.st-key-pager [data-testid="stPageLink"] p {{ color: {TEXT} !important; font-weight: 600; }}
.st-key-next {{ align-items: flex-end; }}
.st-key-next [data-testid="stPageLink"] a {{ background: {WHITE}; border-color: {WHITE}; }}
.st-key-next [data-testid="stPageLink"] a span,
.st-key-next [data-testid="stPageLink"] p {{ color: {BG} !important; }}
"""


def nav(active: int) -> str:
    """Takes the index of the current step. Returns CSS that marks it in the app bar."""
    return f"""
.st-key-step_{active} [data-testid="stPageLink"] a {{ border-bottom-color: {WHITE}; }}
.st-key-step_{active} [data-testid="stPageLink"] a p,
.st-key-step_{active} [data-testid="stPageLink"] a span {{ color: {WHITE} !important; }}
"""
