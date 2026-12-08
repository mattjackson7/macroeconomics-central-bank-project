# Demo cue card

*Prep: restart app, hard-refresh. Blue = us · violet = Taylor · grey = real Fed · green/red = good/bad for us*

**The big idea:** rates work with a delay. Move late and you have to overcorrect. Our rule **moves early and firmly, then eases off.**

**1 · Today: what would we do at the next meeting?**
- **RAISE +0.5** → 4.17%. Inflation is above 2% (since 2021), jobs are tighter than normal, so the economy is running hot
- Our rule is just 4 boxes added up: **neutral + inflation + inflation gap + jobs gap**
- Drag inflation **2.0**, jobs **4.4** → flips to **CUT**. "It follows the data"
- Green barely moves: the Taylor rule mostly copies last quarter's rate. **That slowness is the problem**

**2 · Why it wins: one shock, same economy, only the rule differs** (Next ×4)
- First move: us **+1.9**, Taylor **+0.2**
- Taylor's slow start lets inflation build → **falls behind** → has to push too hard → **overshoots**
- We close the gap fast and land without overshooting, back on target by **Q32**
- Score = total miss from target: **12 vs 59**. "Door closer: fast, no slam"

**3 · Try a shock: does it hold for any shock?**
- Both rules face the **exact same shocks**. Score = total miss over 10 years
- **2008 → Play**: we cut 3 pts in year 1 (Taylor 1) → **81% smaller miss**, recovered in 4 yrs vs 10+
- Let the room pick one
- On Oil spike, flip time frame to **1 yr**: we look *worse* (we act hard up front). Flip to **10 yrs**: we win by 29%. That's the trade
- Oil spike is the hard case: prices up *and* jobs down, so the two goals fight. Taylor wins on jobs; **we still win overall**

**4 · Track record: would it have beaten the real Fed?**
- Replays history's real shocks (2008, COVID, 2022) with each rule in charge
- **72% better than Taylor, 44% better than the actual Fed**
- Fair test: the model was built on 1960–77 data and never saw these years
- Great Inflation: inflation peaks at **6.8% vs the real 10.1%**. Acting early stops it spiralling

**5 · Robustness: what if our model of the economy is wrong?**
- Changed the economy 13 ways → **won 13/13**
- Steep Phillips curve: Taylor **8.8 → 230**, us **2.5 → 2.9**. The slow rule's swings blow up; ours barely notices
- Honest cost: much more bond buying in crises (QE **65% of GDP** vs the Fed's 19%)

**Close:** "Not a replacement for the Fed: a benchmark that tells it when to **act earlier**."
- Then open **Ask AI** (bottom right) and take a question from the room. It answers using what's on screen

---

## If they ask…

**The rules**
- **What's the Taylor rule?** A formula fitted to how the Fed actually set rates since 1985. It's ~90% last quarter's rate, so it's slow by design
- **How was our rule built?** Like a door closer (a "critically damped" spring). We picked the speed so each gap shrinks to **~88% per quarter**: fast, without overshooting
- **Where do 0.90 and 2.33 come from?** Solved from that speed and our estimated economy, not guessed
- **Why not go even faster?** Bigger rate swings, and you hit zero rates more often in recessions. 0.88 balances speed against that

**The model and the test**
- **What's the model economy?** Three estimated relationships: unemployment ↔ inflation (Phillips curve), unemployment ↔ output (Okun's law), rates ↔ spending (IS curve)
- **Why 1960–77 data?** Before the Fed had a dual mandate (1977), so the data show how the economy reacts on its own. Later, Fed policy hides it
- **What's the "miss" / score?** Each quarter: (inflation − 2%)² + (unemployment − natural rate)², added up. Lower is better
- **Isn't +1.9 in one quarter unrealistic?** The Step 3 "Realistic pace" switch caps moves at 0.5 per meeting. The score barely changes

**Pushback**
- **Raise rates now? Really?** Yes, but gradually: +0.5 a meeting over ~4 meetings. Inflation has been above 2% for 5 years
- **What if rates need to go below zero?** The rule buys bonds instead (QE). That's why QE is so large in 2008 and 2020
- **Why does the real Fed beat the Taylor rule?** Judgement. A fixed formula can't adapt to unusual shocks; the Fed can
- **Does your rule ever lose?** Yes: restart the replay in 2019 and it loses. It treats today's inflation as expected inflation, so it hiked hard into a supply shock. Fix: use survey or market expectations
