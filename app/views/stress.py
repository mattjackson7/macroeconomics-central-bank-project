"""Step 5: change the model's assumptions and rerun the 1996-2026 replay (the deck's slide 14)."""

import streamlit as st

from core import outputs
from ui import components as ui

s = outputs.stress_tests()
wins = int(s["wins"].sum())

ui.header(5, "Does it still work if our model is wrong?",
          f"We changed the model's key assumptions {len(s)} ways and replayed 1996–2026 each time. "
          f"Our rule beat the Taylor rule in <b>{wins} of {len(s)}</b>.")

ui.stats([
    (f"{wins}/{len(s)}", "Tests won", "At every weighting of inflation vs jobs", "ours"),
    (f"{s['ours'].min():.1f}–{s['ours'].max():.1f}", f"{ui.swatch('ours')}Our rule's loss", "Stays in a narrow range", "ours"),
    (f"{s['taylor'].min():.1f}–{s['taylor'].max():.1f}", f"{ui.swatch('taylor')}Taylor rule's loss",
     "Breaks down in some economies", ""),
])

shown = s[s["on_slide"]]
by = s.set_index("label")
base, steep = by.loc["Baseline economy"], by.loc["Phillips curve twice as steep"]
zlb = outputs.since1996_stats().set_index("label").loc["Quarters stuck at zero rates"]
ui.table(["Stress test", "Taylor rule", "Our rule"],
         [[r.label, f"{r.taylor:.1f}", f"{r.ours:.1f}"] for r in shown.itertuples()])
ui.note("Average loss per quarter, equal weight on inflation and unemployment. Lower is better.")

with st.expander(f"All {len(s)} tests"):
    ui.table(["Stress test", "Taylor rule", "Our rule"],
             [[r.label, f"{r.taylor:.1f}", f"{r.ours:.1f}"] for r in s.itertuples()])

ui.explain(
    ["Each row changes one thing about how the economy works, then replays 1996–2026 under both rules.",
     "Our rule's loss barely moves: it responds firmly to both gaps, so even when the economy behaves "
     "differently from our estimates the gaps still close without big swings. The Taylor rule's slow, "
     "smoothed responses can turn small errors into long cycles.",
     "A steeper Phillips curve (inflation reacts more to unemployment) makes the Taylor rule's swings "
     f"explode: its loss goes from {base.taylor:.1f} to {steep.taylor:.0f}. Ours goes from {base.ours:.1f} to "
     f"{steep.ours:.1f}."],
    [("What does 'Real-time economic data' mean?",
      "Both rules only see the numbers as first published, before revisions (from the St. Louis Fed's "
      "ALFRED archive). Our rule still wins."),
     ("Why does capping QE hurt the Taylor rule so much?",
      f"It gets stuck at zero rates more often ({zlb.taylor} quarters vs {zlb.ours} for ours), so it leans "
      "harder on bond buying. Capped, it runs out of ammunition.")],
)
ui.pager(5)
