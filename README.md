# Federal Reserve Project

A model of the U.S. Federal Reserve that sets the policy interest rate and balance sheet stance, responds to economic shocks, and shows the effect on inflation, unemployment, the dollar, and federal debt. Built for [course name] at Western University.

## Team

| Name | GitHub | Owns |
| --- | --- | --- |
| [Name] | [username] | [e.g. data, SHO rule, debt module] |
| [Name] | [username] | [e.g. VAR model] |
| [Name] | [username] | [e.g. dashboard] |
| [Name] | [username] | [e.g. historical research and report] |

## Project layout

- `app/` Streamlit dashboard: a six-step walkthrough of why our rule beats the estimated Taylor rule.
  `Home.py` draws the top bar; each step is one file in `app/views/` (today, spring, shocks, history, stress,
  costs) with one main visual. `app/core/outputs.py` is the only place model results enter the dashboard, and it
  reads the same `data/output/` files as the slides, so the numbers match. `app/ui/theme.py` holds the slides'
  colours: orange = our rule, green = Taylor rule, grey = history.
- `tests/` Checks on the scenario engine: `python tests/test_scenario.py`.
- `models/` Policy rules and econometric models (Taylor rule, SHO rule, VAR, balance sheet rule, debt module).
- `data/` Data loading and cleaning (FRED series).
- `report/` Figures and text for the written report.
- `.devcontainer/` Settings that set up the Codespace automatically.

## Getting started (Codespaces)

1. Accept the repo invitation you received by email.
2. On the repo page click **Code**, then the **Codespaces** tab, then **Create codespace on main**.
3. Wait for the editor to open. The dashboard preview should appear. If not, open the **Ports** tab and click the globe icon next to port 8501.
4. Edit your own files. Saving a file refreshes the dashboard.

## Presenting

Walk through the six steps in order with the **Next** button at the bottom of each one:

1. **Today's call**: what our rule says now, built up as a sum of four parts.
2. **How it works**: one shock, nothing else. Press **Play**: our rule settles, the Taylor rule swings.
3. **Try a shock**: pick a shock and a size, then press **Play**. Both rules face the same shock.
4. **Track record**: 1996–2026 and the Great Inflation (slides 10–11).
5. **Stress tests**: 13 of 13 (slide 14).
6. **Trade-offs**: QE, debt and limitations (slide 15).

Each step has an **Explain this screen** box, closed by default, with talking points and answers to likely
questions.

## Saving your work

1. Click the **Source Control** icon in the left sidebar.
2. Type a short message describing what you changed.
3. Click **Commit**, then **Sync Changes**.

Do this before you start working and again before you close the Codespace.

## Team rules

- Only edit the files you own. If you need a change in someone else's file or in a shared file such as `requirements.txt`, message the owner.
- If Sync Changes reports a conflict, stop and message [your name]. Do not try to fix it yourself.
- Never put API keys or passwords in files. Keys are stored as Codespaces secrets (for example `FRED_API_KEY`).
- Every function needs a short comment saying what it takes in and what it returns.

## Function conventions

Rule functions follow one shape so the dashboard can call any of them:

- Inputs: inflation, unemployment, previous policy rate, and any parameters.
- Output: the recommended policy rate.

[Update this section as the team agrees on signatures.]

## Data sources

All macroeconomic data come from FRED (Federal Reserve Bank of St. Louis), plus CBO and U.S. Treasury for debt figures. See `data/README.md` for the series list.