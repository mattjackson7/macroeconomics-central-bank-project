"""Checks on models/scenario.py, the engine behind the Shock lab.

Run from the repo root:  python tests/test_scenario.py   (or python -m pytest tests/ if pytest is installed)
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))

import os  # noqa: E402
os.chdir(ROOT)

import backtest  # noqa: E402
import scenario as sc  # noqa: E402

S = backtest.setup()
CAL = sc.calibrate(S)


def test_steady_state_stays_put():
    """With no shocks, starting on target, nothing moves."""
    f = sc.run(CAL, sc.Settings(from_today=False, gradual=False))
    assert np.allclose(f["x"], 0) and np.allclose(f["n"], 0)
    assert np.allclose(f["rate"], CAL["rstar"] + 2.0)
    assert np.allclose(f["dollar"], CAL["dollar"])
    assert np.allclose(f["ten"], CAL["rstar"] + 3.0)


def test_matches_backtest_replay():
    """Run forward from 2019 Q1 with no shocks; backtest.simulate must give the same path for both rules."""
    s = dict(S)
    df = S["df"].copy()
    df["rstar"] = float(df.at[df.index[-1], "rstar"])
    s["df"] = df
    cal = sc.calibrate(s, at="2019-01-01")
    for rule, name in (("ours", "sho"), ("taylor", "taylor")):
        bt = backtest.simulate(s, name, "2019-01-01", "2024-10-01", shocks="none")
        f = sc.run(cal, sc.Settings(rule=rule, gradual=False)).iloc[:len(bt)]
        for col in ("x", "n", "rate", "qe_gdp"):
            assert np.allclose(f[col].values, bt[col].values, atol=1e-9), (rule, col)


def test_today_matches_decision_formula():
    """Quarter 0 with no gradualism is our rule on the latest data: r* + pi + phi_pi*x - phi_n*n, plus the QT offset."""
    f = sc.run(CAL, sc.Settings(gradual=False))
    shadow = CAL["rstar"] + 2 + CAL["x"] + CAL["phi_pi"] * CAL["x"] - CAL["phi_n"] * CAL["n"]
    q = max(0.0, CAL["Q"] - 1.0)
    assert abs(f.at[0, "rate"] - (shadow + q / CAL["k"])) < 1e-9


def test_shock_pushes_add_up_to_size():
    """Each shock's pushes to x and n add up to its size times its loadings."""
    for kind, spec in sc.SHOCKS.items():
        f = sc._forcing((sc.Shock(kind, 2.0, 5),), 30)
        assert abs(f["ex"].sum() - 2.0 * spec["x"]) < 1e-12
        assert abs(f["en"].sum() - 2.0 * spec["n"]) < 1e-12


def test_gradual_limits_moves():
    """Hikes at most max_move a quarter, cuts at most twice that."""
    f = sc.run(CAL, sc.Settings(max_move=1.0, shocks=(sc.Shock("demand", 5.0, 1), sc.Shock("energy", 4.0, 1, start=10))))
    assert f["move"].max() <= 1.0 + 1e-9
    assert f["move"].min() >= -2.0 - 1e-9


def test_qe_only_at_the_floor():
    """A deep recession takes the rate to zero, and only then does the bank buy bonds."""
    f = sc.run(CAL, sc.Settings(rule="taylor", shocks=(sc.Shock("demand", 5.0, 1),)))
    assert f["rate"].min() == 0.0
    buying = f["dq"] > 1e-9
    assert buying.any()
    assert (f.loc[buying, "rate"] == 0.0).all()


def test_stabilizing_balance_holds_debt():
    """At the debt-stabilizing primary balance, debt/GDP does not move in steady state."""
    g = (1 + 2.0 / 400) * (1 + CAL["pot_growth"] / 400)
    i = CAL["eff"]
    pb = 4 * CAL["debt"] * ((1 + i / 400) / g - 1)
    f = sc.run(CAL, sc.Settings(from_today=False, gradual=False, primary_balance=pb))
    # eff reprices toward the steady-state policy rate, so allow small drift from that alone
    assert abs(f["debt_gdp"].iloc[1] - CAL["debt"]) < 0.05


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"{len(tests)} passed")
