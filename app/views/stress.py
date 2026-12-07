"""Step 5: change the model's assumptions and rerun the 1996-2026 replay (the deck's slide 14)."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

priority = st.session_state.get("stress_priority") or "Balanced"
s = outputs.stress_tests(outputs.PRIORITIES[priority])
wins = int((s["ours"] < s["taylor"]).sum())

ui.header(5, "Does it still work if our model is wrong?",
          f"We changed the model's key assumptions {len(s)} ways and replayed 1996–2026 each time. "
          f"Our rule beat the Taylor rule in <b>{wins} of {len(s)}</b>.")

with st.container(key="controls"):
    a, b = st.columns([3, 2])
    with a:
        st.segmented_control("How much jobs count in the score", list(outputs.PRIORITIES), default="Balanced",
                             key="stress_priority")
    with b:
        which = st.segmented_control("Tests", ["The six on our slide", f"All {len(s)}"],
                                     default="The six on our slide", key="stress_rows")

ui.stats([
    (f"{wins}/{len(s)}", "Tests won", f"Scored '{priority}'", "ours"),
    (f"{s['ours'].min():.1f}–{s['ours'].max():.1f}", f"{ui.swatch('ours')}Our rule's loss", "A narrow range", "ours"),
    (f"{s['taylor'].min():.1f}–{s['taylor'].max():.1f}", f"{ui.swatch('taylor')}Taylor rule's loss",
     "Breaks down in some economies", ""),
])

rows = s if which and which.startswith("All") else s[s["on_slide"]]
with st.container(key="chart"):
    fig = charts.pairs(rows["label"].tolist(), rows["taylor"].tolist(), rows["ours"].tolist(),
                       x_title="Average loss per quarter (log scale; lower is better)")
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"stress_{priority}_{len(rows)}")

by = s.set_index("label")
base, steep = by.loc["Baseline economy"], by.loc["Phillips curve twice as steep"]
ui.explain(
    ["Each row changes one thing about how the economy works, then replays 1996–2026 under both rules. "
     "The gap between the dots is how much better our rule does.",
     "Our rule's loss barely moves: it responds firmly to both gaps, so even when the economy behaves "
     "differently from our estimates the gaps still close without big swings.",
     f"A steeper Phillips curve (inflation reacts more to unemployment) makes the Taylor rule's swings explode: "
     f"its loss goes from {base.taylor:.1f} to {steep.taylor:.0f}. Ours goes from {base.ours:.1f} to {steep.ours:.1f}."],
    [("What does 'Real-time economic data' mean?",
      "Both rules only see the numbers as first published, before revisions (from the St. Louis Fed's ALFRED "
      "archive). Our rule still wins."),
     ("Why does capping QE hurt the Taylor rule so much?",
      f"It gets stuck at zero rates more often ({base.zlb_taylor} quarters vs {base.zlb_ours} for ours), so it "
      "leans harder on bond buying. Capped, it runs out of ammunition.")],
)
ui.pager(5)
