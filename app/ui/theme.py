"""Colours and the stylesheet: a clean app look. It shares the slides' palette (navy, maroon, and the
report's chart colours) but not their layout, so the dashboard reads as a tool rather than more slides.
"""

# Page
NAVY = "#1b2a47"      # headings, active step
MAROON = "#7b1f2e"    # accents and our rule's numbers
INK = "#2b3445"       # body text, 12:1 on white
MUTED = "#5b6573"     # secondary text, 5.9:1 on white
BG = "#f5f7fa"        # page
CARD = "#ffffff"      # cards and charts
RULE = "#dfe3ea"      # hairlines
GRID = "#e9ecf1"      # chart gridlines

# Chart lines: the same colours as the report figures and the slides
OURS = "#eb6834"
TAYLOR = "#1baf7a"
HISTORY = "#8f8e88"
SHADE = "rgba(27, 42, 71, 0.07)"   # crisis periods

SANS = '"Source Sans", "Source Sans 3", "Source Sans Pro", "Segoe UI", sans-serif'

# The mark: a damped wave settling onto a line, our rule's idea in one shape
LOGO = f"""<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">
<rect width="34" height="34" rx="9" fill="{NAVY}"/>
<path d="M5 17 C 8 6, 11 6, 13 17 S 18 24, 20 17 S 24 14, 26 17 L 29 17" fill="none" stroke="{OURS}"
 stroke-width="2.6" stroke-linecap="round"/></svg>"""

CSS = f"""
/* Hide Streamlit's own chrome */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stHeader"],
[data-testid="stToolbar"], [data-testid="stDecoration"], footer {{ display: none !important; }}

[data-testid="stApp"] {{ background: {BG}; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1280px; padding: 0 2.2rem 3rem; }}
html, body, [data-testid="stApp"] {{ font-size: 17px; color: {INK}; }}
p, li {{ line-height: 1.5; }}

/* App bar: mark and name on the left, the six steps on the right */
.st-key-topbar {{ background: {CARD}; border-bottom: 1px solid {RULE}; margin: 0 -2.2rem 1.4rem;
                  padding: .55rem 2.2rem; position: sticky; top: 0; z-index: 50; }}
.brand {{ display: flex; align-items: center; gap: .65rem; }}
.brand .name {{ font-weight: 700; font-size: 1.12rem; color: {NAVY}; line-height: 1.1; letter-spacing: -.01em; }}
.brand .tag {{ font-size: .78rem; color: {MUTED}; }}
[class*="st-key-step_"] [data-testid="stPageLink"] a {{ padding: .32rem .7rem .32rem .45rem; border-radius: 999px;
    border: 1px solid transparent; justify-content: center; }}
[class*="st-key-step_"] [data-testid="stPageLink"] a span,
[class*="st-key-step_"] [data-testid="stPageLink"] p {{ color: {MUTED} !important; font-size: .88rem; font-weight: 600;
    white-space: nowrap; }}
[class*="st-key-step_"] [data-testid="stPageLink"] a:hover {{ background: {BG}; border-color: {RULE}; }}

/* Step heading */
.kicker {{ color: {MAROON}; font-weight: 700; font-size: .78rem; letter-spacing: .06em; text-transform: uppercase; }}
h1.title {{ font-family: {SANS}; color: {NAVY}; font-size: 2rem; font-weight: 700; line-height: 1.2;
            letter-spacing: -.015em; margin: .1rem 0 .35rem; padding: 0; }}
.takeaway {{ font-size: 1.12rem; color: {INK}; margin: 0 0 1.1rem; max-width: 62rem; }}

/* Number cards */
.stats {{ display: flex; gap: .8rem; margin: 0 0 1rem; flex-wrap: wrap; }}
.stat {{ background: {CARD}; border: 1px solid {RULE}; border-radius: 12px; padding: .75rem 1.1rem .85rem;
         flex: 1 1 0; min-width: 11rem; box-shadow: 0 1px 2px rgba(27, 42, 71, .05); }}
.stat .v {{ font-weight: 700; font-size: 2.15rem; line-height: 1.1; color: {NAVY}; font-variant-numeric: tabular-nums;
            letter-spacing: -.02em; }}
.stat.ours {{ border-top: 3px solid {MAROON}; }}
.stat.ours .v {{ color: {MAROON}; }}
.stat .l {{ font-weight: 700; color: {NAVY}; font-size: .95rem; margin-top: .15rem; }}
.stat .s {{ color: {MUTED}; font-size: .85rem; }}
.swatch {{ display: inline-block; width: 1rem; height: 4px; border-radius: 2px; vertical-align: middle;
           margin: -2px .4rem 0 0; }}

/* The rate as a sum: box + box + box + box = total */
.sum {{ display: flex; align-items: stretch; gap: .45rem; margin: .3rem 0 .6rem; }}
.sum .part {{ background: {CARD}; border: 1px solid {RULE}; border-radius: 12px; padding: .7rem .9rem; flex: 1 1 0; }}
.sum .part.total {{ background: {MAROON}; border-color: {MAROON}; }}
.sum .part .v {{ font-weight: 700; font-size: 1.75rem; color: {NAVY}; line-height: 1.1; font-variant-numeric: tabular-nums; }}
.sum .part .l {{ font-weight: 700; color: {NAVY}; margin-top: .1rem; }}
.sum .part .s {{ color: {MUTED}; font-size: .82rem; line-height: 1.35; }}
.sum .part.total .v, .sum .part.total .l, .sum .part.total .s {{ color: #fff; }}
.sum .op {{ align-self: center; font-size: 1.6rem; color: {MUTED}; font-weight: 300; }}

/* Bordered containers are cards: controls and charts */
[class*="st-key-controls"] {{ background: {CARD}; border: 1px solid {RULE}; border-radius: 12px; padding: .8rem 1.1rem .4rem;
                              margin-bottom: 1rem; }}
[class*="st-key-card_"] {{ background: {BG}; border: 1px solid {RULE}; border-radius: 10px; padding: .6rem .8rem .2rem; }}
.card-title {{ font-weight: 700; color: {NAVY}; }}
.card-note {{ color: {MUTED}; font-size: .82rem; line-height: 1.35; min-height: 2.2em; margin-bottom: .2rem; }}
.st-key-chart {{ background: {CARD}; border: 1px solid {RULE}; border-radius: 12px; padding: .6rem .8rem .2rem; }}
.hint {{ color: {MUTED}; font-size: .9rem; margin: -.2rem 0 .5rem; }}

.callout {{ background: {NAVY}; color: #fff; border-radius: 12px; padding: .85rem 1.2rem; font-size: 1.05rem;
            font-weight: 600; margin: .4rem 0 1rem; }}
.note {{ color: {MUTED}; font-size: .88rem; }}
.list {{ background: {CARD}; border: 1px solid {RULE}; border-radius: 12px; padding: .8rem 1.1rem; height: 100%; }}
.list h3 {{ font-family: {SANS}; color: {MAROON}; font-size: 1.05rem; font-weight: 700; margin: 0 0 .35rem; padding: 0; }}
.list ul {{ margin: 0; padding-left: 1.1rem; }}
.list li {{ margin-bottom: .25rem; }}

/* Controls */
[data-testid="stWidgetLabel"] p {{ font-weight: 700; color: {NAVY}; font-size: .9rem; }}
[data-testid="stExpander"] details {{ border: 1px solid {RULE}; border-radius: 10px; background: {CARD}; }}
[data-testid="stExpander"] summary p {{ font-weight: 600; color: {NAVY}; }}

/* Previous / next */
.st-key-pager {{ margin-top: 1.2rem; }}
.st-key-pager [data-testid="stPageLink"] a {{ border: 1px solid {RULE}; border-radius: 8px; padding: .45rem .9rem;
    background: {CARD}; }}
.st-key-pager [data-testid="stPageLink"] a span,
.st-key-pager [data-testid="stPageLink"] p {{ color: {NAVY} !important; font-weight: 600; }}
.st-key-next [data-testid="stPageLink"] {{ display: flex; justify-content: flex-end; }}
.st-key-next [data-testid="stPageLink"] a {{ background: {NAVY}; border-color: {NAVY}; }}
.st-key-next [data-testid="stPageLink"] a span,
.st-key-next [data-testid="stPageLink"] p {{ color: #fff !important; }}
"""


def active_step(i: int) -> str:
    """Takes the index of the current step. Returns CSS that marks it in the app bar."""
    return f"""
.st-key-step_{i} [data-testid="stPageLink"] a {{ background: {NAVY}; border-color: {NAVY}; }}
.st-key-step_{i} [data-testid="stPageLink"] a span,
.st-key-step_{i} [data-testid="stPageLink"] p {{ color: #fff !important; }}
"""
