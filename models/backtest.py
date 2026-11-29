#Backtest: replay history under different policies, hit by the same shocks
#The economy is the SHO model estimated in estimate.py:
#    x_{t+1} = alpha_t*x_t - h*n_t + ex_{t+1}         (inflation gap; alpha_t = 1 before 1985)
#    n_{t+1} = rho*n_t + g*z_t + en_{t+1}             (unemployment gap)
#    z_t = stance_t - pi_t - r*_t,  stance = policy rate - QE stock/k
#The shocks ex, en are backed out of the data with the actual policy, so replaying the actual
#policy reproduces history exactly. Each other policy then faces the same shocks.
#Policies: actual (real fed funds and balance sheet), taylor (Amie's estimated rule, models/taylor.py)
#and sho (our rule); both rules use the same QE/QT rule at the zero lower bound. The Taylor rule
#smooths its desired (shadow) rate, so it can still ask for QE at zero, and by default its neutral
#rate follows r* like the SHO rule (TAYLOR_NEUTRAL = "fixed" uses the regression intercept).
#Static parts of the debt module are reused: interest reprices with delta and psi, and debt/GDP also
#moves with the simulated price level and output gap.
#Shock sets: "all" (every backed-out shock, so actual policy reproduces history), "events" (only
#shocks from EXOGENOUS events the Fed did not cause, zero otherwise) or "none" (policy only).
#Backed-out shocks also absorb Fed actions the model leaves out (guidance, credibility, lending),
#so "events" from REPLAY_START is the cleanest comparison of replacing the Fed with each rule.
#Run from the repo root: python models/backtest.py

import numpy as np
import pandas as pd
import taylor
from balance_sheet import base_assets, estimate_k, qe_step
from compare import sho_params
from debt import effective_rate, estimate_repricing
from estimate import alpha_path, load

PI_STAR = 2.0
TAYLOR_NEUTRAL = "time_varying"    # or "fixed": the estimated intercept, ~3.2% nominal throughout
EVENTS = {
    "great_inflation": ("1965-01-01", "1985-10-01"),
    "gfc": ("2007-01-01", "2015-10-01"),
    "covid_inflation": ("2019-10-01", "2026-07-01"),
}
POLICIES = ["actual", "taylor", "sho"]
REPLAY_START, REPLAY_END = "1996-01-01", "2026-07-01"    # 30 years with the rules replacing the Fed
EXOGENOUS = {                                            # shocks that would have happened regardless
    "financial_crisis": ("2008-07-01", "2009-04-01"),
    "pandemic": ("2020-01-01", "2020-10-01"),
    "supply_energy": ("2021-01-01", "2022-10-01"),
}


def setup(df=None):
    """Estimate everything the replay needs.

    Takes: df from estimate.load() (loaded if None).
    Returns: dict with df, the model slopes, k, base, actual QE stock, shocks ex and en,
             SHO coefficients, Taylor coefficients, and debt repricing parameters.
    """
    df = load() if df is None else df
    p = sho_params(df)
    k = estimate_k(df)["k"]
    base = base_assets(df)
    qe_act = (df["fed_assets_gdp"] - base).clip(lower=0).fillna(0.0)
    z_act = df["fedfunds"] - qe_act / k - df["infl"] - df["rstar"]
    x, n = df["infl_gap"], df["u_gap"]
    a = alpha_path(df.index, p["alpha"])
    ex = x - a.shift(1) * x.shift(1) + p["h"] * n.shift(1)
    en = n - p["rho"] * n.shift(1) - p["g"] * z_act.shift(1)
    tay = taylor.estimate_taylor_rule(taylor.load_taylor_data())["coefficients"]
    return {"df": df, "h": p["h"], "g": p["g"], "rho": p["rho"], "theta": p["theta"], "a": a,
            "k": k, "base": base, "qe_act": qe_act, "ex": ex, "en": en, "sho": p, "taylor": tay,
            "repricing": estimate_repricing(df)}


def _policy(name, s):
    """Takes: policy name, setup() dict. Returns: function(t, x, n, mem) -> (rate, QE stock)."""
    df, k = s["df"], s["k"]

    if name == "actual":
        return lambda t, x, n, mem: (df.at[t, "fedfunds"], s["qe_act"][t])

    if name == "sho":
        c = s["sho"]

        def rule(t, x, n, mem):
            shadow = df.at[t, "rstar"] + PI_STAR + x + c["phi_pi"] * x - c["phi_n"] * n
            return qe_step(shadow, mem.get("Q", 0.0), k)
        return rule

    if name == "taylor":
        c = s["taylor"]

        def rule(t, x, n, mem):
            prev = mem.get("shadow", df["fedfunds"].shift(1)[t])
            neutral = (df.at[t, "rstar"] + PI_STAR if TAYLOR_NEUTRAL == "time_varying"
                       else c["steady_rate_at_target"])
            shadow = (c["rho"] * prev + (1 - c["rho"]) * neutral
                      + c["gamma_pi"] * x + c["gamma_y"] * (-s["theta"] * n))
            mem["shadow"] = shadow
            return qe_step(shadow, mem.get("Q", 0.0), k)
        return rule

    raise ValueError(f"unknown policy {name}")


def _shocks(s, which):
    """Takes: setup() dict, "all", "events" or "none". Returns: (ex, en) Series of shocks."""
    ex, en = s["ex"].copy(), s["en"].copy()
    if which == "all":
        return ex, en
    keep = pd.Series(False, index=ex.index)
    if which == "events":
        for start, end in EXOGENOUS.values():
            keep.loc[start:end] = True
    return ex.where(keep, 0.0), en.where(keep, 0.0)


def simulate(s, policy, start, end, shocks="all"):
    """Replay start..end under one policy, starting from the actual state at `start`.

    Takes: setup() dict, policy name, start and end dates (quarter starts), shock set
           ("all", "events" or "none", see _shocks).
    Returns: DataFrame by quarter with infl, unrate, x, n, rate, qe_gdp, stance, z (real
             stance minus r*), y_gap, and debt_gdp (from the first quarter with debt data).
    """
    df = s["df"]
    idx = df.loc[start:end].index
    rule = _policy(policy, s)
    ex, en = _shocks(s, shocks)
    x, n = df.at[idx[0], "infl_gap"], df.at[idx[0], "u_gap"]
    if policy != "actual":
        Q0 = s["qe_act"][idx[0]]
    mem, rows = ({} if policy == "actual" else {"Q": Q0}), []
    for i, t in enumerate(idx):
        rate, Q = rule(t, x, n, mem)
        mem.update(rate=rate, Q=Q)
        stance = rate - Q / s["k"]
        z = stance - (PI_STAR + x) - df.at[t, "rstar"]
        rows.append({"date": t, "x": x, "n": n, "infl": PI_STAR + x, "unrate": df.at[t, "u_star"] + n,
                     "rate": rate, "qe_gdp": Q, "stance": stance, "z": z, "y_gap": -s["theta"] * n})
        if i + 1 < len(idx):
            t1 = idx[i + 1]
            x, n = s["a"][t] * x - s["h"] * n + ex[t1], s["rho"] * n + s["g"] * z + en[t1]
    sim = pd.DataFrame(rows).set_index("date")
    sim["debt_gdp"] = _debt(s, sim)
    return sim


def _debt(s, sim):
    """Debt/GDP along a simulated path, in ratio form:
        b_t = b_{t-1} * R_t / G_t + pd_t
    R is one plus the quarterly interest rate on the debt, G one plus nominal GDP growth, and pd
    the deficit before interest as a share of GDP, backed out from history and held fixed. The
    interest rate reprices toward the simulated policy rate (delta, psi); nominal growth moves
    with the simulated inflation and output gap.

    Takes: setup() dict, simulate() frame. Returns: Series (NaN before debt data begin).
    """
    df, rep = s["df"], s["repricing"]
    d = df.assign(eff=effective_rate(df)).reindex(sim.index)
    y_ref = -s["theta"] * d["u_gap"]    # output gap the model assigns to the actual history
    ok = d[["debt_gdp", "gdp_nominal", "eff"]].notna().all(axis=1)
    out = pd.Series(np.nan, index=sim.index)
    gap, b, prev = 0.0, None, None
    for t in sim.index[ok.values]:
        gap = (1 - rep["delta"]) * gap + rep["delta"] * rep["psi"] * (sim.at[t, "rate"] - d.at[t, "fedfunds"])
        if prev is None:
            b = d.at[t, "debt_gdp"]
        else:
            g_act = d.at[t, "gdp_nominal"] / d.at[prev, "gdp_nominal"]
            pd_t = d.at[t, "debt_gdp"] - d.at[prev, "debt_gdp"] * (1 + d.at[t, "eff"] / 400) / g_act
            g_sim = (g_act * (1 + (sim.at[t, "infl"] - df.at[t, "infl"]) / 400)
                     * (1 + (sim.at[t, "y_gap"] - y_ref[t]) / 100)
                     / (1 + (sim.at[prev, "y_gap"] - y_ref[prev]) / 100))
            b = b * (1 + (d.at[t, "eff"] + gap) / 400) / g_sim + pd_t
        out[t], prev = b, t
    return out


def score(sim, omegas=(0.25, 1.0, 4.0)):
    """Outcome measures for one simulated path.

    Takes: simulate() frame, loss weights on unemployment to report.
    Returns: dict with average losses x^2 + omega*n^2, inflation and unemployment-gap RMS, peak
             inflation, peak unemployment gap, quarters with inflation more than 0.5 from target,
             quarters at the ZLB, peak QE, rate volatility (sd of quarterly changes), end debt/GDP.
    """
    out = {f"loss_w{w}": float((sim["x"] ** 2 + w * sim["n"] ** 2).mean()) for w in omegas}
    out.update({
        "infl_rms": float(np.sqrt((sim["x"] ** 2).mean())),
        "ugap_rms": float(np.sqrt((sim["n"] ** 2).mean())),
        "peak_infl": float(sim["infl"].max()),
        "peak_ugap": float(sim["n"].max()),
        "quarters_off_target": int((sim["x"].abs() > 0.5).sum()),
        "quarters_at_zlb": int((sim["rate"] < 0.25).sum()),
        "peak_qe_gdp": float(sim["qe_gdp"].max()),
        "rate_change_sd": float(sim["rate"].diff().std()),
        "end_debt_gdp": float(sim["debt_gdp"].dropna().iloc[-1]) if sim["debt_gdp"].notna().any() else np.nan,
    })
    return out


if __name__ == "__main__":
    s = setup()
    act = simulate(s, "actual", "1961-01-01", REPLAY_END)
    err = max((act["infl"] - s["df"]["infl"].reindex(act.index)).abs().max(),
              (act["unrate"] - s["df"]["unrate"].reindex(act.index)).abs().max())
    err = max(err, (act["debt_gdp"] - s["df"]["debt_gdp"].reindex(act.index)).abs().max())
    print(f"check: actual replay reproduces history, max error {err:.1e}")

    scores = []
    for event, (start, end) in EVENTS.items():
        sims = {p: simulate(s, p, start, end) for p in POLICIES}
        long = pd.concat(sims, names=["policy"]).reset_index()
        long.to_csv(f"data/output/backtest_{event}.csv", index=False)
        for p, sim in sims.items():
            scores.append({"event": event, "shocks": "all", "policy": p, **score(sim)})

    hist = s["df"].loc[REPLAY_START:REPLAY_END, ["infl", "unrate", "fedfunds", "u_star"]]
    for which in ["none", "events"]:
        sims = {p: simulate(s, p, REPLAY_START, REPLAY_END, which) for p in ["taylor", "sho"]}
        long = pd.concat(sims, names=["policy"]).reset_index()
        long.to_csv(f"data/output/backtest_since1996_{which}.csv", index=False)
        for p, sim in sims.items():
            scores.append({"event": "since1996", "shocks": which, "policy": p, **score(sim)})
    hist.to_csv("data/output/backtest_since1996_history.csv")
    scores = pd.DataFrame(scores)
    scores.to_csv("data/output/backtest_scores.csv", index=False)
    pd.set_option("display.width", 200)
    print(scores.round(2).to_string(index=False))
