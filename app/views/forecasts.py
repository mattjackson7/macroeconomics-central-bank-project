"""Forecasts: VAR projections and impulse responses. Not built yet."""

from ui import components as ui

ui.hero("Forecasts", ["VAR projections", "Impulse responses"], compact=True)
ui.stub(
    "Projections for inflation, unemployment, output and the policy rate with uncertainty bands, "
    "and impulse responses showing how each variable reacts to a policy shock.",
    [
        ("Forecasts and impulse responses", '<code class="path">models/var_model.py</code>'),
    ],
)
