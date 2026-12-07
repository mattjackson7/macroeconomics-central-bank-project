"""Step 1: what our rule says today, built up as a sum so anyone can follow it."""

from core import outputs
from ui import components as ui

t = outputs.today()
quarter = f"Q{t['as_of'].quarter} {t['as_of'].year}"

ui.header(1, "What would our central bank do today?",
          f"Our rule would set interest rates at <b>{t['ours']:.1f}%</b>. The Fed is at {t['fed']:.1f}%. "
          f"Inflation is {abs(t['infl'] - 2):.1f} points {'above' if t['infl'] >= 2 else 'below'} target, and "
          + ("jobs are plentiful." if t["unrate"] < t["u_star"] else "unemployment is above its natural rate."))

ui.stats([
    (f"{t['ours']:.1f}%", "Our rule", "The rate our rule sets now", "ours"),
    (f"{t['fed']:.1f}%", "The Fed", f"Actual federal funds rate, {quarter}", ""),
    (f"{t['taylor']:.1f}%", "Estimated Taylor rule", "Next quarter (it moves 10% of the way each quarter)", ""),
])

ui.html("<h3>Where our rule's number comes from</h3>")
ui.total_of(t["parts"], ("Our rule", t["ours"], "the rate it sets"))
ui.note(f"Data: core PCE inflation {t['infl']:.1f}%, unemployment {t['unrate']:.1f}% "
        f"(natural rate {t['u_star']:.1f}%), {quarter} averages. Neutral rate from the New York Fed.")

ui.explain(
    ["The four boxes are our rule from the slides: rate = neutral rate + inflation + 0.90 × (inflation − 2) "
     "− 2.33 × (unemployment − natural rate).",
     "Adding inflation keeps the real interest rate steady when prices rise. The last two boxes push rates up "
     "because inflation is above 2% and unemployment is below its natural rate.",
     "The Taylor rule is the formula that best fits how the Fed has actually set rates since 1985."],
    [("Why is your rule so much higher than the Fed?",
      f"Inflation ({t['infl']:.1f}%) has been above 2% since {t['above_since'].year}, and unemployment ({t['unrate']:.1f}%) is "
      f"below its natural rate ({t['u_star']:.1f}%). Both say tighten. The Taylor rule agrees on the direction "
      f"({t['taylor']:.1f}% next quarter); it just moves slowly."),
     ("Would you really raise rates by two points at once?",
      f"{t['ours']:.1f}% is where the rule says rates should be. A real central bank would get there over "
      "several meetings. The gap shows how far behind the curve the rule thinks the Fed is.")],
)
ui.pager(1)
