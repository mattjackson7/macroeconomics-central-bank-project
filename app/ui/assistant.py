"""Ask AI: a small chat in the bottom-right corner of every step.

It answers questions about our rule, the Taylor rule and the call on screen. Each question is sent to
ChatGPT (the OpenAI API) with two kinds of context: the model and its results (fixed), and what the dashboard
shows right now (inputs, shocks, time frame), sent as a system message just before the question.

Needs an API key: OPENAI_API_KEY in a .env file at the repo root (git ignores it), or as a Codespaces secret.
OPENAI_MODEL picks a different model.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterator

import openai
import streamlit as st
from dotenv import load_dotenv

from core import outputs

load_dotenv(outputs.ROOT / ".env")

MODEL = os.environ.get("OPENAI_MODEL", "gpt-5.5")
SUGGESTIONS = ["Why is the call what it is?", "How is our rule different from the Taylor rule?",
               "What does this screen show?"]
SETUP = ("Ask AI needs an OpenAI API key. Put **OPENAI_API_KEY** in a `.env` file at the repo root (or add it "
         "as a Codespaces secret), then restart the dashboard.")

INSTRUCTIONS = """You are the assistant built into "AI Fed", a student dashboard for a macroeconomics course. \
The project designs an interest-rate rule for the Federal Reserve ("our rule") and tests it against the \
Taylor rule estimated from the Fed's own decisions. A student presents the dashboard live to their class, \
and the presenter or classmates ask you questions.

How to answer. The chat window is small and is read aloud in class, so be brief:
- Start with a one-sentence answer in **bold**, at most 20 words.
- Then at most 3 bullets, each under 15 words, each carrying one number. No headings, no preamble, no closing \
summary. 70 words in total at most.
- Prefer comparisons (72% smaller, 304 vs 545, 4 years vs 10+) over raw totals.
- Colour each comparison or result by what it means for our rule, in bold: **:green[...]** when it favours \
us (we do better, or it supports the call), **:red[...]** when it counts against us (we do worse, a cost or a \
risk). Put the whole phrase inside, e.g. **:green[72% smaller miss than Taylor]** or **:red[QE 65% of GDP vs \
19%]**. Colour only phrases that contain a number, and never another rule's number on its own. Leave plain inputs uncoloured (inflation 3.05%).
- Quote the numbers below and in the dashboard state. Never invent a number; if something isn't covered, say \
so in one line.
- "Our rule" is the project's rule. "The Fed" means the actual Federal Reserve and its effective funds rate. \
When asked why the Fed "should" or "would" make a decision, explain our rule's call from the inputs on \
screen, and contrast it with the Taylor rule and the actual rate.
- Be candid about limitations; the project is a benchmark for the Fed's judgement, not a replacement for it.
"""


def _f(v: float, d: int = 2) -> str:
    """Takes a number and decimals. Returns it formatted, with a sign."""
    return f"{v:+.{d}f}"


@st.cache_resource
def _client() -> openai.OpenAI:
    """Takes nothing. Returns one API client for the app (key from OPENAI_API_KEY)."""
    return openai.OpenAI()


@st.cache_data
def background() -> str:
    """Takes nothing. Returns the fixed context: how both rules and the model work, and the results."""
    p, cal = outputs.rule(), outputs.calibration()
    o, t = p["ours"], p["taylor"]
    r96 = outputs.replay("1996–2026")
    gi = outputs.replay("Great Inflation, 1965–85")
    e96, egi = r96["miss"].iloc[-1], gi["miss"].iloc[-1]
    s = outputs.stress_tests()
    c = outputs.costs()
    story = "\n".join(f"  - {b['title']}: {re.sub('<[^>]+>', '', b['text'])}" for b in outputs.story("infl_up"))
    stress = "\n".join(f"  - {r.label}: ours {r.ours:.2f}, Taylor {r.taylor:.2f}" for r in s.itertuples())
    return f"""{INSTRUCTIONS}
<model>
OUR RULE (an "SHO" rule: designed like a critically damped spring, a door closer)
- rate = neutral real rate + inflation + {o['phi_pi']:.2f} x (inflation - 2%) - {o['phi_n']:.2f} x \
(unemployment - natural rate).
- Gains are solved, not guessed: they put both of the economy's adjustment speeds at lambda = {o['lam']:.2f}, so \
each gap shrinks to about {o['lam']:.0%} of itself every quarter, fast but without overshooting. lambda was \
chosen to minimise the loss including a penalty on large rate swings (faster means bigger swings and hitting \
zero rates more often).
- Neutral real rate r* = {o['r_star']:.2f}% (New York Fed estimate). Below zero, the rule buys bonds (QE) \
instead of cutting further.
- On the Today screen the rule's rate is reached at most 0.5 points per meeting.

TAYLOR RULE (benchmark, fitted by OLS to how the Fed actually set rates since 1985)
- rate = {t['intercept']:.2f} + {t['rho']:.2f} x last quarter's rate + {t['gamma_pi']:.2f} x inflation gap \
+ {t['gamma_y']:.2f} x output gap. Long run: {t['phi_pi']:.2f} on inflation, {t['phi_y']:.2f} on the output gap.
- It puts {t['rho']:.0%} weight on last quarter's rate, so it closes only about {1 - t['rho']:.0%} of the gap \
each quarter: it falls behind, then overshoots.

THE MODEL ECONOMY (estimated on 1960-77, before the Fed's 1977 dual mandate, so the data show how the economy \
reacts on its own; later policy hides those relationships)
- Phillips curve: next quarter's change in inflation = -{o['h']:.3f} x unemployment gap.
- Okun's law: output gap = -{o['theta']:.2f} x unemployment gap. IS curve: higher real rates lower spending; \
unemployment gap persistence {o['rho']:.2f}.
- After 1985 inflation expectations are anchored (inflation persistence {o['alpha']:.2f}).
- Natural rate of unemployment now {cal['u_star']:.2f}% (CBO).

SCORE ("total miss"): every quarter add (inflation - 2%)^2 + weight x (unemployment - natural rate)^2; lower is \
better. Weights: Inflation first 0.25, Balanced 1 (default), Jobs first 4.

RESULTS
- Why it wins screen, one shock (inflation 1 point above target), in five moments:
{story}
- Replay 1996-2026 (shocks: 2008 crisis, pandemic, 2021-22 supply shock): total miss ours {e96['ours']:.0f}, \
Taylor {e96['taylor']:.0f}, actual history {e96['history']:.0f}. Out of sample for the model.
- Replay 1965-85 (two oil shocks only): ours {egi['ours']:.0f}, Taylor {egi['taylor']:.0f}, history \
{egi['history']:.0f}; inflation peaks at {gi['infl'].max()['ours']:.1f}% under our rule vs \
{gi['infl'].max()['history']:.1f}% in reality.
- Our rule wins under every score weighting.
- Stress tests ({int((s['ours'] < s['taylor']).sum())} of {len(s)} won), average loss per quarter:
{stress}
- Costs: peak bond holdings (QE) {c['qe_ours']:.0f}% of GDP under our rule vs the Fed's actual peak \
{c['qe_history']:.0f}%; public debt in 2026 {c['debt_ours']:.0f}% of GDP (Taylor rule {c['debt_taylor']:.0f}%, \
actual {c['debt_history']:.0f}%), mostly because both rules keep rates higher on average than the Fed did.

LIMITATIONS
- No explicit expectations channel: today's inflation stands in for expected inflation. In a replay restarted in \
2019 from actual data, our rule does worse than both over 2019-26, because it raised rates hard into a supply \
shock. Using survey or market inflation expectations is the clearest next step.
- Long-run effects of rates may be overstated; the effect of QE is uncertain; the VAR sample is small.
- Higher rates raise government borrowing costs, lower the value of existing bonds, and move the dollar.
</model>"""


def _today_state() -> str:
    """Takes nothing. Returns the Today screen's inputs and call, including any what-if values."""
    latest = outputs.today()
    data_infl, data_un = latest["data"]
    infl = st.session_state.get("what_infl", round(data_infl, 1))
    unrate = st.session_state.get("what_un", round(data_un, 1))
    infl = data_infl if infl == round(data_infl, 1) else infl
    unrate = data_un if unrate == round(data_un, 1) else unrate
    t = outputs.today(infl, unrate)
    d = outputs.decision(t["ours"], t["fed"])
    q = f"Q{t['as_of'].quarter} {t['as_of'].year}"
    source = "the latest data" if (infl, unrate) == (data_infl, data_un) else "what-if values the user set"
    parts = "; ".join(f"{label} {v:+.2f}" for label, v, _ in t["parts"])
    return (f"Today screen ({source}; latest data {q}: inflation {data_infl:.2f}%, unemployment {data_un:.2f}%):\n"
            f"- Inputs: core PCE inflation {infl:.2f}% (gap {_f(infl - 2)}), unemployment {unrate:.2f}% "
            f"(natural {t['u_star']:.2f}%, gap {_f(unrate - t['u_star'])}).\n"
            f"- Our rule's rate {t['ours']:.2f}% = {parts}. Taylor rule next quarter {t['taylor']:.2f}%. "
            f"Actual Fed funds rate {t['fed']:.2f}%.\n"
            f"- Call for the next meeting: {d['action'].upper()} {_f(d['move'])} to {d['next']:.2f}%, about "
            f"{d['meetings']} meeting(s) to reach the rule's rate. Inflation above 2% since "
            f"{latest['above_since'].year}.")


def _shock_state() -> str:
    """Takes nothing. Returns the Try a shock screen's settings and results, or a note if it is unopened."""
    ss = st.session_state
    if "size_energy" not in ss:
        return "Try a shock screen: not opened yet (it opens on the Oil spike scenario)."
    shocks = tuple((k, ss[f"size_{k}"], ss[f"len_{k}"], ss[f"start_{k}"]) for k in outputs.SHOCKS if ss[f"size_{k}"])
    start = ss.get("start") or "Calm economy"
    gradual = bool(ss.get("gradual"))
    horizon = ss.get("sim_horizon") or "10 yrs"
    n = {"1 yr": 4, "2 yrs": 8, "5 yrs": 20}.get(horizon, outputs.SIM_QUARTERS)
    full = outputs.simulate(shocks, "today" if start == "Today's economy" else "calm", gradual)
    runs = {k: f.iloc[:n] for k, f in full.items()}
    desc = ", ".join(f"{outputs.SHOCKS[k][0]} {size:+.2f} for {q} qtrs from quarter {s0}"
                     for k, size, q, s0 in shocks) or "no shocks"
    ours, taylor = (runs[k]["loss"].iloc[-1] for k in ("ours", "taylor"))
    rows = outputs.head_to_head(runs, outputs.calibration()["u_star"])
    h2h = "; ".join(f"{m}: ours {a}, Taylor {b}" for m, a, b, _ in rows)
    log = outputs.decision_log(runs, 4)
    moves = lambda k: ", ".join(f"{a} {m:+.2f} to {r:.2f}%" for a, m, r in log[k])  # noqa: E731
    return (f"Try a shock screen: scenario {ss.get('scenario') or 'custom'}; shocks: {desc}. Start: {start}. "
            f"Realistic pace (max 0.5/meeting): {'on' if gradual else 'off'}. Time frame shown: {horizon}.\n"
            f"- Total miss over the time frame: ours {ours:.1f}, Taylor {taylor:.1f}.\n- {h2h}.\n"
            f"- First four rate decisions. Ours: {moves('ours')}. Taylor: {moves('taylor')}.")


def state(page: str) -> str:
    """Takes the current step's title. Returns what the dashboard shows right now, for the model."""
    ss = st.session_state
    other = (f"Why it wins screen: shock '{ss.get('story_shock') or 'Inflation too high'}', moment "
             f"{ss.get('beat', 0) + 1} of 5. Track record screen: period {ss.get('period') or '1996–2026'}, "
             f"weighting {ss.get('priority') or 'Balanced'}.")
    return (f"<dashboard_state>\nThe user is on the '{page}' step.\n{_today_state()}\n{_shock_state()}\n{other}\n"
            "</dashboard_state>")


def _reply(messages: list[dict]) -> Iterator[str]:
    """Takes the conversation so far. Yields the answer as it streams, or a short note if the call fails."""
    if not os.environ.get("OPENAI_API_KEY"):
        st.session_state.askai_failed = True
        yield SETUP
        return
    try:
        stream = _client().chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": background()}, *messages],
            stream=True,
            reasoning_effort="low",        # quick answers for a live demo
            max_completion_tokens=2000,
        )
        for chunk in stream:
            if not chunk.choices:
                continue
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
            if chunk.choices[0].finish_reason == "length":
                yield " …"
    except openai.AuthenticationError:
        st.session_state.askai_failed = True
        yield "The OpenAI key was rejected. Check **OPENAI_API_KEY** in `.env`, then restart the dashboard."
    except openai.RateLimitError:
        st.session_state.askai_failed = True
        yield "Too many questions at once, or the OpenAI account is out of credit. Try again in a few seconds."
    except openai.APIStatusError as e:
        st.session_state.askai_failed = True
        yield f"The AI service returned an error ({e.status_code}). Try again."
    except openai.APIConnectionError:
        st.session_state.askai_failed = True
        yield "Couldn't reach the AI service. Check the internet connection."


def _ask(question: str | None = None) -> None:
    """Takes a suggested question, or None for what was typed. Queues it to be answered on this run."""
    question = question or (st.session_state.get("askai_q") or "").strip()
    if question:
        st.session_state.askai_pending = question


def _clear() -> None:
    """Takes nothing. Starts a new chat."""
    st.session_state.askai_log.clear()
    st.session_state.askai_api.clear()


def _bubble(role: str, text: str) -> None:
    """Takes "user" or "assistant" and the text. Draws one chat message."""
    st.chat_message(role, avatar=":material/person:" if role == "user" else ":material/auto_awesome:").markdown(text)


def render(page: str) -> None:
    """Takes the current step's title. Draws the Ask AI button and its chat."""
    ss = st.session_state
    ss.setdefault("askai_log", [])     # what the chat shows: [(role, text)]
    ss.setdefault("askai_api", [])     # what the API sees: messages, including state snapshots
    question = ss.pop("askai_pending", None)
    with st.container(key="askai"), st.popover("Ask AI", icon=":material/auto_awesome:"):
        st.html('<div class="ai-head"><b>Ask AI</b><span>about our rule, the Taylor rule, and this screen</span>'
                '</div>')
        with st.container(height=340, key="askai_chat", border=False):
            if not ss.askai_log and not question:
                st.html('<div class="ai-empty">Answers use the numbers on screen right now: your inputs, '
                        'shocks and time frame.</div>')
                for i, s in enumerate(SUGGESTIONS):
                    st.button(s, key=f"askai_s{i}", on_click=_ask, args=(s,), use_container_width=True)
            for role, text in ss.askai_log:
                _bubble(role, text)
            if question:
                _bubble("user", question)
                ss.askai_log.append(("user", question))
                ss.askai_api += [{"role": "system", "content": state(page)},
                                 {"role": "user", "content": question}]
                with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                    answer = st.write_stream(_reply(ss.askai_api))
                answer = answer if isinstance(answer, str) else "".join(map(str, answer))
                ss.askai_log.append(("assistant", answer))
                if ss.pop("askai_failed", False):
                    del ss.askai_api[-2:]        # keep failed attempts out of what the model sees next time
                else:
                    ss.askai_api.append({"role": "assistant", "content": answer or "…"})
        st.chat_input("Ask a question", key="askai_q", on_submit=_ask)
        if ss.askai_log:
            st.button("New chat", key="askai_clear", icon=":material/refresh:", type="tertiary", on_click=_clear)
