"""The contract between the models in models/ and the dashboard.

Each function below is the single place where one model's output enters the dashboard.
They all return None (or an empty list) until that model is ready. To connect a model,
make its function return the matching dataclass; the dashboard will render it with no
other changes. Never return placeholder numbers: None is what produces the empty states.

    recommendation()     <- models/sho_rule.py       (proposed rate rule)
                         <- models/balance_sheet.py  (QE/QT stance)
    benchmarks()         <- models/taylor.py         (Taylor rule benchmark)
    rule_paths()         <- sho_rule.py / taylor.py  (historical counterfactual rate paths)
    outlook()            <- models/var_model.py      (4-quarter-ahead forecasts)

Fiscal analysis (models/debt.py) and shock simulations get their own functions here,
following the same pattern, when the Research and Scenarios pages are built.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import pandas as pd

BalanceSheetStance = Literal["expand", "maintain", "reduce"]


@dataclass(frozen=True)
class PolicyRecommendation:
    """The model's policy call for the next decision.

    policy_rate:  recommended federal funds rate, % (midpoint if the model gives a range)
    balance_sheet: direction for the Fed's securities holdings
    balance_sheet_detail: one short line, e.g. "Runoff cap $25B/month on Treasuries"
    reasoning:    two to four short sentences, most important first
    as_of:        date of the latest data the model used
    model:        name shown as the source, e.g. "SHO rule"
    """

    policy_rate: float
    balance_sheet: BalanceSheetStance
    reasoning: tuple[str, ...]
    as_of: pd.Timestamp
    model: str
    balance_sheet_detail: str | None = None


@dataclass(frozen=True)
class RateBenchmark:
    """A rate prescribed by a reference rule, for comparison with the recommendation."""

    name: str
    policy_rate: float
    as_of: pd.Timestamp


@dataclass(frozen=True)
class RulePath:
    """A historical policy-rate path implied by a rule, drawn on the Overview chart as a dashed line."""

    name: str
    path: pd.Series  # % indexed by month


@dataclass(frozen=True)
class Forecast:
    """A point forecast for one variable at a fixed horizon."""

    value: float
    target_date: pd.Timestamp  # the period being forecast
    as_of: pd.Timestamp        # last data used
    model: str
    lower: float | None = None  # optional interval bounds
    upper: float | None = None


@dataclass(frozen=True)
class Outlook:
    """Forecasts keyed by variable: 'core_pce', 'unrate', 'gdp_growth', 'policy_rate'."""

    horizon: str  # e.g. "4 quarters ahead"
    forecasts: dict[str, Forecast] = field(default_factory=dict)


def recommendation() -> PolicyRecommendation | None:
    """Returns the model's current policy recommendation, or None until the models are connected."""
    return None


def benchmarks() -> list[RateBenchmark]:
    """Returns reference-rule prescriptions (Taylor rule first), or [] until connected."""
    return []


def rule_paths() -> list[RulePath]:
    """Returns historical rate paths implied by each rule, or [] until connected."""
    return []


def outlook() -> Outlook | None:
    """Returns the VAR forecasts, or None until connected."""
    return None
