"""Policy: the model's rate and balance-sheet recommendations against benchmarks. Not built yet."""

from ui import components as ui

ui.hero("Policy", ["Rate rule", "Balance sheet", "Benchmarks"], compact=True)
ui.stub(
    "The recommended policy rate and balance-sheet stance, the reasoning behind them, and how they "
    "compare with the Taylor rule and the FOMC's actual decisions over time.",
    [
        ("Proposed rate rule", '<code class="path">models/sho_rule.py</code>'),
        ("Taylor rule benchmark", '<code class="path">models/taylor.py</code>'),
        ("QE / QT rule", '<code class="path">models/balance_sheet.py</code>'),
    ],
)
