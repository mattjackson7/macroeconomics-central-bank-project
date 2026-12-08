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

- `app/` Streamlit dashboard: a five-step walkthrough of why our rule beats the estimated Taylor rule.
  `Home.py` draws the app bar; each step is one file in `app/views/` (today, why, shocks, history, robust).
  `app/core/outputs.py` is the only place model results enter the dashboard, and it reads the same
  `data/output/` files as the slides, so the numbers match. `app/ui/theme.py` holds the colours, shared with
  the slides: blue = our rule, violet = Taylor rule, grey = history; green and red mean good and bad for our rule.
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

Walk through the five steps with the **Next** button at the bottom of each one:

1. **Today**: the call our rule makes for the next meeting (RAISE, HOLD or CUT), the three rates on one scale, and the rule added up. Drag the inflation and unemployment inputs and the call changes.
2. **Why it wins**: one shock, told in five moments. Click **Next** in the story card: the shock hits, the
   first move, falling behind, overcorrecting, the score. Pick any of four shocks (inflation or
   unemployment, too high or too low).
3. **Try a shock**: pick a scenario (oil spike, recession, boom, 2008, 2020, 2022, bond scare) or move the
   five shock sliders either way. Pick a time frame (1, 2, 5 or 10 years) at the top right of the chart. Press **Play**. The decision log lists each rule's first eight calls; the
   head-to-head table says where the difference comes from.
4. **Track record**: 1996–2026 and the Great Inflation (slides 10–11). Change how much jobs count and what
   to show; the table underneath compares all three on the slide-10 measures.
5. **Robustness**: the 13 stress tests (slide 14), and costs and limits (slide 15).

**Ask AI** (bottom right, every step) answers questions about the rule and the call on screen, using the current inputs and shocks. It calls ChatGPT (the OpenAI API) and needs `OPENAI_API_KEY` in a `.env` file at the repo root (git ignores it) or as a Codespaces secret; without one it says so.

Every animated chart has **Play** and a timeline you can drag to any quarter. Each step has an **Explain this
screen** box, closed by default, with talking points and answers to likely questions.

If the dashboard shows an error after you pull new code, stop the preview (Ctrl+C in its terminal) and run
`streamlit run app/Home.py` again: Streamlit keeps old code in memory until it restarts.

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