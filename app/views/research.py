"""Research: historical validation and fiscal analysis. Not built yet."""

from ui import components as ui

ui.hero("Research", ["Historical validation", "Fiscal analysis"], compact=True)
ui.stub(
    "What the model would have recommended in 2008, 2020 and 2022 using only the data available at "
    "the time, and how policy choices affect federal debt and interest costs.",
    [
        ("Real-time data vintages", '<code class="path">data/raw/vintages/</code> · loaded'),
        ("Debt and interest cost", '<code class="path">models/debt.py</code>'),
    ],
)
