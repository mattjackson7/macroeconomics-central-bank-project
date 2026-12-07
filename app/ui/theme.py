"""Colours and the stylesheet. Matches the slide deck: white page, navy serif headings, maroon accents,
and the report's chart colours (our rule orange, Taylor rule green, history grey).
"""

# Page
NAVY = "#1b2a47"      # headings
MAROON = "#7b1f2e"    # accents and our rule's numbers (as on the slides)
INK = "#2b3445"       # body text, 12:1 on white
MUTED = "#5b6573"     # secondary text, 5.9:1 on white
PANEL = "#eef1f5"     # cards, as on the slides
RULE = "#d6dbe3"      # hairlines
GRID = "#e6e8ec"      # chart gridlines

# Chart lines: the same colours as the report figures and the slides
OURS = "#eb6834"
TAYLOR = "#1baf7a"
HISTORY = "#8f8e88"
SHADE = "rgba(27, 42, 71, 0.07)"   # crisis periods

SANS = '"Source Sans", "Source Sans 3", "Source Sans Pro", "Segoe UI", sans-serif'
SERIF = '"Source Serif", "Source Serif 4", "Source Serif Pro", Georgia, serif'

CSS = f"""
/* Hide Streamlit's own chrome: this is a presentation */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stHeader"],
[data-testid="stToolbar"], [data-testid="stDecoration"], footer {{ display: none !important; }}

[data-testid="stMainBlockContainer"] {{ max-width: 1240px; padding: 1.2rem 2.5rem 3rem; }}
html, body, [data-testid="stApp"] {{ font-size: 18px; color: {INK}; }}
p, li {{ line-height: 1.5; }}

/* Top bar: name on the left, the steps on the right */
.st-key-topbar {{ border-bottom: 1px solid {RULE}; padding-bottom: .4rem; margin-bottom: 1.4rem; }}
.brand {{ font-family: {SERIF}; font-weight: 700; font-size: 1.35rem; color: {NAVY}; line-height: 1.1;
          padding-top: .35rem; white-space: nowrap; }}
.brand small {{ display: block; font-family: {SANS}; font-weight: 400; font-size: .78rem; color: {MUTED}; }}
[class*="st-key-step_"] [data-testid="stPageLink"] a {{ padding: .3rem .25rem; border-radius: 6px; }}
[class*="st-key-step_"] [data-testid="stPageLink"] a span,
[class*="st-key-step_"] [data-testid="stPageLink"] p {{ color: {MUTED} !important; font-size: .9rem; white-space: nowrap; }}
[class*="st-key-step_"] [data-testid="stPageLink"] a:hover {{ background: {PANEL}; }}

/* Step heading: kicker, serif title with a maroon rule, one-line takeaway */
.kicker {{ color: {MAROON}; font-weight: 700; font-size: .8rem; letter-spacing: .08em; text-transform: uppercase; }}
h1.title {{ font-family: {SERIF}; color: {NAVY}; font-size: 2.5rem; font-weight: 700; line-height: 1.15;
            margin: .15rem 0 .5rem; padding: 0 0 .55rem; border-bottom: 2px solid {MAROON}; }}
.takeaway {{ font-size: 1.3rem; color: {INK}; margin: .2rem 0 1.3rem; max-width: 62rem; }}

/* Big numbers, as on the slides */
.stats {{ display: flex; gap: 1rem; margin: .2rem 0 1.2rem; flex-wrap: wrap; }}
.stat {{ background: {PANEL}; border-radius: 14px; padding: .9rem 1.3rem 1rem; flex: 1 1 0; min-width: 12rem; }}
.stat .v {{ font-family: {SERIF}; font-weight: 700; font-size: 2.6rem; line-height: 1.1; color: {NAVY}; }}
.stat.ours .v {{ color: {MAROON}; }}
.stat .l {{ font-weight: 700; color: {NAVY}; font-size: 1rem; margin-top: .2rem; }}
.stat .s {{ color: {MUTED}; font-size: .9rem; }}
.swatch {{ display: inline-block; width: 1.1rem; height: 4px; border-radius: 2px; vertical-align: middle;
           margin: -2px .45rem 0 0; }}

/* Today's rate as a sum: box + box + box + box = total */
.sum {{ display: flex; align-items: stretch; gap: .5rem; margin: .4rem 0 1.4rem; }}
.sum .part {{ background: {PANEL}; border-radius: 14px; padding: .8rem 1rem; flex: 1 1 0; }}
.sum .part.total {{ background: {MAROON}; }}
.sum .part .v {{ font-family: {SERIF}; font-weight: 700; font-size: 2rem; color: {NAVY}; line-height: 1.1; }}
.sum .part .l {{ font-weight: 700; color: {NAVY}; margin-top: .15rem; }}
.sum .part .s {{ color: {MUTED}; font-size: .85rem; line-height: 1.35; }}
.sum .part.total .v, .sum .part.total .l, .sum .part.total .s {{ color: #fff; }}
.sum .op {{ align-self: center; font-family: {SERIF}; font-size: 2rem; color: {MUTED}; }}

/* Tables, as on the slides */
table.t {{ width: 100%; border-collapse: collapse; font-size: 1.05rem; margin: .2rem 0 1rem; }}
table.t th {{ background: {NAVY}; color: #fff; text-align: left; padding: .65rem 1rem; font-weight: 700; }}
table.t th.ours {{ background: {MAROON}; }}
table.t td {{ padding: .6rem 1rem; border-bottom: 1px solid {RULE}; }}
table.t tr:nth-child(even) td {{ background: {PANEL}; }}
table.t .n {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.t td.ours {{ color: {MAROON}; font-weight: 700; }}

.callout {{ background: {MAROON}; color: #fff; border-radius: 12px; padding: .9rem 1.3rem; font-size: 1.15rem;
            font-weight: 600; margin: .6rem 0 1rem; }}
.note {{ color: {MUTED}; font-size: .9rem; }}
.list h3 {{ font-family: {SANS}; color: {MAROON}; font-size: 1.2rem; font-weight: 700; margin: 0 0 .4rem; padding: 0; }}
.list ul {{ margin: 0; padding-left: 1.2rem; }}
.list li {{ margin-bottom: .35rem; }}

/* Controls */
[data-testid="stWidgetLabel"] p {{ font-weight: 700; color: {NAVY}; font-size: .95rem; }}
[data-testid="stExpander"] details {{ border: 1px solid {RULE}; border-radius: 10px; }}
[data-testid="stExpander"] summary p {{ font-weight: 600; color: {NAVY}; }}

/* Previous / next */
.st-key-pager {{ border-top: 1px solid {RULE}; margin-top: 1.4rem; padding-top: .8rem; }}
.st-key-pager [data-testid="stPageLink"] a {{ border: 1px solid {RULE}; border-radius: 8px; padding: .45rem .9rem; }}
.st-key-pager [data-testid="stPageLink"] a span,
.st-key-pager [data-testid="stPageLink"] p {{ color: {NAVY} !important; font-weight: 600; }}
.st-key-next [data-testid="stPageLink"] {{ display: flex; justify-content: flex-end; }}
.st-key-next [data-testid="stPageLink"] a {{ background: {MAROON}; border-color: {MAROON}; }}
.st-key-next [data-testid="stPageLink"] a span,
.st-key-next [data-testid="stPageLink"] p {{ color: #fff !important; }}
"""


def active_step(i: int) -> str:
    """Takes the index of the current step. Returns CSS that marks it in the top bar."""
    return f"""
.st-key-step_{i} [data-testid="stPageLink"] a {{ background: {PANEL}; }}
.st-key-step_{i} [data-testid="stPageLink"] a span,
.st-key-step_{i} [data-testid="stPageLink"] p {{ color: {MAROON} !important; font-weight: 700; }}
"""
