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

- `app/` Streamlit dashboard. `Home.py` is the entry page (top bar and tabs); pages are in `app/views/`:
  Today's decision, Shock lab, Would we have beaten the Fed?, Debt & the dollar, How the bank works.
  `app/core/outputs.py` is the only place model results enter the dashboard. `app/ui/theme.py` holds the colours
  (each has one meaning: orange = our rule, green = Taylor rule, blue = actual Fed, violet = balance sheet, red = shocks).
  The Shock lab's animation is a custom component in `app/components/shocklab/` (plain HTML/CSS/JS, no build step);
  it only draws, and all numbers come from `models/scenario.py`.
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

- Add `?present=1` to the dashboard URL for larger type on a projector.
- Link straight to a Shock lab scenario with `?preset=2008-like` (also `2020-like`, `2022-like`, `Fiscal scare`),
  e.g. `http://localhost:8501/lab?preset=2022-like`.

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