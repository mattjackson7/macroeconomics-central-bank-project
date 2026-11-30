"""Scenarios: shock simulations under the proposed rule. Not built yet."""

from ui import components as ui

ui.hero("Scenarios", ["Shock simulations"], compact=True)
ui.stub(
    "How the economy and the recommended policy respond to supply, demand and financial shocks, "
    "compared with the Taylor rule's response to the same shock.",
    [
        ("Rule simulation", '<code class="path">models/sho_rule.py</code> · <code class="path">simulate()</code>'),
        ("Economy's response", '<code class="path">models/var_model.py</code>'),
    ],
)
