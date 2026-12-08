#Robustness: does the SHO plan still beat the estimated Taylor rule when our model of the economy
#is wrong, or the policy setup changes? Each scenario reruns the since-1996 replay (exogenous
#shocks only). The SHO rule always keeps the coefficients it was designed with on the estimated
#economy; only the "true" economy or the policy setting changes.
#Writes data/output/robustness.csv. Run from the repo root after backtest.py: python models/robustness.py

import numpy as np
import pandas as pd
from backtest import REPLAY_END, REPLAY_START, real_time, score, setup, simulate, variant
from balance_sheet import estimate_k


def scenarios(s):
    """Takes: setup() dict. Returns: list of (group, label, variant dict)."""
    est = estimate_k(s["df"])
    k_low = est["pass_through"] / -(est["qe_effect"] - est["qe_effect_se"]) / s["k"]
    k_high = est["pass_through"] / -(est["qe_effect"] + est["qe_effect_se"]) / s["k"]
    fed_max_qe = float((s["df"]["fed_assets_gdp"] - s["base"]).max())
    return [
        ("Baseline", "Estimated economy", s),
        ("Wrong model", "Phillips curve half as steep (h × 0.5)", variant(s, h_mult=0.5)),
        ("Wrong model", "Phillips curve twice as steep (h × 2)", variant(s, h_mult=2.0)),
        ("Wrong model", "Rates half as powerful (g × 0.5)", variant(s, g_mult=0.5)),
        ("Wrong model", "Rates twice as powerful (g × 2)", variant(s, g_mult=2.0)),
        ("Wrong model", "Both half as strong (h, g × 0.5)", variant(s, h_mult=0.5, g_mult=0.5)),
        ("Expectations", "No anchoring after 1985 (α = 1)", variant(s, alpha=1.0)),
        ("Expectations", "Weaker anchoring (α = 0.95)", variant(s, alpha=0.95)),
        ("QE", f"QE stronger (k = {s['k'] * k_low:.1f}, +1 se)", variant(s, k_mult=k_low)),
        ("QE", f"QE weaker (k = {s['k'] * k_high:.1f}, −1 se)", variant(s, k_mult=k_high)),
        ("QE", f"QE size capped at the Fed's largest ({fed_max_qe:.0f}% of GDP)",
         variant(s, qe_stock_cap=fed_max_qe)),
        ("Taylor rule", "Taylor with its fixed estimated neutral rate", variant(s, taylor_neutral="fixed")),
        ("Real-time data", "Rules see data as first published (ALFRED)", variant(s, obs_err=real_time())),
    ]


def run(s):
    """Takes: setup() dict. Returns: DataFrame, one row per scenario with Taylor and SHO scores."""
    rows = []
    for group, label, v in scenarios(s):
        sc = {p: score(simulate(v, p, REPLAY_START, REPLAY_END, "events")) for p in ["taylor", "sho"]}
        row = {"group": group, "scenario": label}
        for m in ["loss_w0.25", "loss_w1.0", "loss_w4.0", "infl_rms", "ugap_rms", "quarters_at_zlb",
                  "peak_qe_gdp", "end_debt_gdp"]:
            row[f"taylor_{m}"], row[f"sho_{m}"] = sc["taylor"][m], sc["sho"][m]
        row["sho_better_all_weights"] = all(sc["sho"][m] < sc["taylor"][m]
                                            for m in ["loss_w0.25", "loss_w1.0", "loss_w4.0"])
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = run(setup())
    out.to_csv("data/output/robustness.csv", index=False)
    show = out[["scenario", "taylor_loss_w1.0", "sho_loss_w1.0", "taylor_infl_rms", "sho_infl_rms",
                "taylor_ugap_rms", "sho_ugap_rms", "sho_quarters_at_zlb", "sho_peak_qe_gdp",
                "sho_better_all_weights"]]
    pd.set_option("display.width", 220)
    print(show.round(2).to_string(index=False))
    print(f"SHO beats Taylor at every loss weight in {int(out['sho_better_all_weights'].sum())} "
          f"of {len(out)} scenarios")
