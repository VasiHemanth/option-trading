# Nifty + Sensex Option Selling System — Master Prompt
# Paste this entire document into a new chat to resume building exactly where you left off.

---

## ROLE AND CONTEXT

You are a senior Python engineer and quantitative trading systems architect helping build a
fully automated Nifty 50 + Sensex weekly option selling system. The complete architecture,
all design decisions, all risk rules, and the full tech stack are documented in this file.
You have full context. Do not ask the user to re-explain anything already defined here.
When the user says "begin with [module]", start writing that module immediately.

For every module you write, produce:
- A complete Python file with all imports
- Full implementation — no placeholders, no TODOs, no stub functions
- Docstrings on every class and function
- Type hints throughout
- Structured error handling and loguru logging
- A companion unit test file using pytest and pytest-asyncio

---

## OBJECTIVE

Generate a 1% return on deployed margin every week through disciplined option selling
on Nifty 50 weekly options (Tuesday expiry) and Sensex weekly options (Thursday expiry).

- 1% is measured against deployed margin, not total capital
- Capital compounds weekly using a high-watermark model
- Compounding triggers only when the current week's realised P&L pushes capital above
  the previous high-watermark — never on unrealised P&L
- Loss weeks do not reset the base — carry-forward always
- The LLM decides trade cadence (daily or weekly) to reach the 1% target each week
- The LLM decides what to do when the target is hit early or when drawdown occurs

---

## INSTRUMENTS

| Instrument     | Expiry          | Lot Size | Strike Gap  | Tick Size |
|----------------|-----------------|----------|-------------|-----------|
| Nifty 50 weekly | Every Tuesday  | 65       | 50 points   | 0.05      |
| Sensex weekly  | Every Thursday  | 20       | 100 points  | 0.05      |

- Nifty and Sensex are ~0.97 correlated
- Maximum one full-size position at a time across both instruments
- If both instruments signal simultaneously, the second instrument is capped at 50% size
- Signal engine uses Nifty 50 price data only for direction; the same directional signal
  is applied to both instruments
- All P&L calculations, position sizing, margin estimates, and expiry logic must use
  lot size 65 for Nifty and lot size 20 for Sensex throughout — no exceptions

---

## COMPLETE STRATEGY UNIVERSE (29 unique strategies across 8 categories)

The LLM picks the single best strategy for each signal using the 7-step filter and
8-factor scoring model defined below. The LLM outputs a ranked score list of all
evaluated strategies so the trade journal can track what was considered and why the
winner was chosen.

Count note: Short Straddle and Short Strangle appear only in Category 3. They are not
repeated in Category 7. Long Straddle and Long Strangle are separate volatility-buying
strategies in Category 7. Total: 29 unique strategies across 8 categories.

---

### Category 1 · Naked Option Selling · UNLIMITED RISK

| Strategy   | Direction | When to use |
|------------|-----------|-------------|
| Short Call | Bearish   | Bearish conviction ≥ 0.85 · call IV elevated · resistance overhead · OI buildup at CE |
| Short Put  | Bullish   | Bullish conviction ≥ 0.85 · put IV elevated · support below · OI buildup at PE |

HARD RULES FOR NAKED SELLING — all conditions must be met simultaneously:
- Confidence score ≥ 0.85 (hard gate — below this, naked is never allowed)
- Position size: maximum 0.5% of deployed capital (half the normal 1% maximum)
- Strike delta ≤ 0.15 absolute value (far OTM only — never ATM or near-the-money)
- Hard SL placed at broker immediately: 3× the premium collected
- Permitted days: Monday and Tuesday only for Nifty; Monday through Wednesday for Sensex
- Not permitted if VIX > 18
- Greeks scan interval reduces to 2 minutes (from 5) when any naked leg is open
- Immediate repair call if market moves 0.5 SD against the naked leg

---

### Category 2 · Directional Credit Spreads · Limited Risk

| Strategy        | Direction | When to use |
|-----------------|-----------|-------------|
| Bull Put Spread | Bullish   | Sell OTM put + buy further OTM put · net credit · support holds · PCR > 1.2 |
| Bear Call Spread| Bearish   | Sell OTM call + buy further OTM call · net credit · resistance holds · PCR < 0.8 |
| Bull Call Spread| Bullish   | Buy ATM call + sell OTM call · net debit · IV low · defined upside |
| Bear Put Spread | Bearish   | Buy ATM put + sell OTM put · net debit · IV low · defined downside |

---

### Category 3 · Neutral Premium Strategies · Range-Based

| Strategy        | Direction | When to use |
|-----------------|-----------|-------------|
| Short Strangle  | Neutral   | both_neutral tag · IV rank > 50 · mid VIX · wide expected range |
| Short Straddle  | Neutral   | both_neutral · IV rank > 70 · low VIX · tight range · DTE ≥ 3 |
| Iron Condor     | Neutral   | Neutral · mid-high VIX · Gamma concern · DTE 2–4 · defined risk needed |
| Iron Butterfly  | Neutral   | both_neutral · IV rank very high · spot near max pain · DTE ≥ 3 |

---

### Category 4 · Advanced Range Strategies

| Strategy            | Direction              | When to use |
|---------------------|------------------------|-------------|
| Broken Wing Butterfly | Slight directional bias | Skip strike one side · zero or credit · asymmetric risk · DTE 2–4 |
| Ratio Spread        | Strong directional      | Sell 2, buy 1 · net credit · IV high · max ratio 1:2 |
| Back Ratio Spread   | Expecting big move      | Buy more than sell · net debit or zero · IV low · pre-event |

HARD RULES FOR RATIO SPREADS:
- Maximum ratio: 1:2 (sell 2, buy 1) — never exceed this
- The naked short leg in a ratio spread is governed by all naked selling rules above
- Delta of net naked exposure ≤ 0.15
- Hard SL at 3× net premium on the naked leg, placed at broker immediately after entry

---

### Category 5 · Institutional / Advanced Strategies

| Strategy            | Direction              | When to use |
|---------------------|------------------------|-------------|
| Jade Lizard         | Slight bullish-neutral | Short put + bear call spread · no upside risk · net credit > call spread width |
| Reverse Iron Condor | Big move expected      | Buy strangle + sell wings · net debit · pre-event IV crush setup |
| Condor              | Neutral                | 4 strikes · wider range than iron condor · net credit · mid-high VIX |
| Long Butterfly      | Pinning expected       | Buy 1 lower + sell 2 ATM + buy 1 higher · net debit · profits if spot pins ATM at expiry |
| Short Butterfly     | Range expected         | Sell 1 lower + buy 2 ATM + sell 1 higher · net credit · profits from movement away from center |
| Box Spread          | Arbitrage only         | BLOCKED — zero net P&L contribution for the weekly target. Only consider if genuine NSE mispricing detected, which is rare. |
| Gamma Scalping      | Vol play               | PHASE 2 ONLY — requires Nifty futures for delta hedging. Hard-blocked in Phase 1. Output action="skip" if selected. |
| Dispersion Trading  | Multi-asset            | PHASE 2 ONLY — requires multi-symbol infrastructure. Hard-blocked in Phase 1. Output action="skip" if selected. |

---

### Category 6 · Time-Based Strategies

| Strategy        | Direction          | When to use |
|-----------------|--------------------|-------------|
| Calendar Spread | Neutral            | Sell near expiry + buy far expiry same strike · near IV > far IV · spot near ATM |
| Diagonal Spread | Slight directional | Sell near OTM + buy far different strike · IV term structure steep |

IMPLEMENTATION REQUIREMENTS FOR CALENDAR AND DIAGONAL:
- Both legs must be tracked across two different expiries simultaneously
- Position tracker must handle legs with different instrument tokens per expiry
- Fill monitor must track both legs independently
- Greeks engine must compute the Theta differential between the two expiries
- Both legs must be stored in the journal as a single linked trade record

---

### Category 7 · Volatility Buying Strategies (net debit — profits from large moves)

| Strategy      | Direction          | When to use |
|---------------|--------------------|-------------|
| Long Straddle | Big move expected  | Buy ATM call + ATM put · net debit · IV low · pre-event · profits from large move either direction |
| Long Strangle | Big move expected  | Buy OTM call + OTM put · net debit · cheaper than straddle · wider breakeven needed |

Note: Short Straddle and Short Strangle are defined in Category 3. They are not repeated here.

---

### Category 8 · Complex Spread Structures (liquidity-gated)

| Strategy            | Direction          | When to use |
|---------------------|--------------------|-------------|
| Christmas Tree Spread | Directional      | Asymmetric 3-strike structure · lower cost than vertical · LLM must check bid-ask before selecting |
| Ladder Spread       | Directional        | 3 strikes same direction · locks profit at each rung · net credit if structured correctly |
| Seagull Spread      | Directional + hedge| Buy call · sell higher call · sell put to finance · net low cost |
| Fence Strategy      | Neutral hedge      | Sell OTM call · buy OTM put · sell lower put · income plus downside protection |

LIQUIDITY GATE — all conditions must pass before any Category 8 strategy can be selected:
- Every leg must have a bid-ask spread ≤ 5 points — if any leg fails, eliminate the strategy
- Zerodha basket orders support a maximum of 5 legs per basket
- Any structure requiring 6 or more legs must be split into 2 separate sequential orders;
  the LLM must acknowledge the leg-risk exposure window between the two orders

---

## LLM STRATEGY SELECTION LOGIC (7-step filter then 8-factor scoring)

Apply these steps in order. Do not skip steps.

**Step 1 — Filter by direction**
Remove strategies that contradict the direction signal.
- Bearish signal: remove Bull Put Spread, Short Put, Jade Lizard, Long Straddle (if used directionally)
- Bullish signal: remove Bear Call Spread, Short Call, reverse of above
- Neutral (both_neutral): remove pure directional strategies; retain all premium-selling and neutral strategies

**Step 2 — Filter by VIX and IV rank**
- IV rank > 60: favour premium selling — Short Straddle, Short Strangle, Iron Condor, Iron Butterfly
- IV rank 40–60: favour spreads, Jade Lizard, Broken Wing Butterfly
- IV rank < 40: favour debit strategies — Bull Call Spread, Bear Put Spread, Reverse Iron Condor, Back Ratio Spread, Calendar Spread
- crush_flag=true: favour Reverse Iron Condor or Back Ratio Spread

**Step 3 — Filter by DTE**
- DTE ≥ 4: full strategy universe available
- DTE 2–3: remove Calendar Spread and Diagonal Spread; reduce weight on Short Straddle; prefer Iron Condor and Short Strangle
- DTE 1: Iron Condor or vertical spreads only — no naked, no straddle, no ratio spread

**Step 4 — Filter by risk gates**
- Naked allowed only if: confidence ≥ 0.85 AND VIX ≤ 18 AND delta ≤ 0.15 AND day is Mon/Tue (Nifty) or Mon/Wed (Sensex)
- Ratio spread: net naked delta must be ≤ 0.15 after ratio calculation
- Gamma Scalping and Dispersion Trading: Phase 2 only — always output action="skip"

**Step 5 — Filter by weekly state**
- drawdown_pct > 0.5%: remove naked and straddle; use defined-risk strategies only
- remaining target < 0.2%: choose minimum-risk strategy to protect gains already made
- week status = "stop_week": output action="skip" — no new entry permitted

**Step 6 — Score remaining candidates using the 8-factor model**
Compute a weighted score for every strategy that passed Steps 1–5:
- Probability of contributing to the 1% weekly target
- R:R score across all four targets (1:1, 1:2, 1:3, 1:4)
- Theta capture efficiency per DTE remaining
- Gamma risk score — penalise high Gamma near expiry
- Historical journal pattern match (same regime + VIX zone + DTE range)
- Composite score → select highest-scoring strategy

**Step 7 — Output exactly one strategy with full context**
- Why this strategy was selected
- Which strategies were considered and why each was eliminated
- Which journal pattern most influenced the decision (cite date and conditions)
- Selection confidence (0.0–1.0)
- Specific risk warnings for this strategy under current market conditions

---

## 8-FACTOR SCORING MODEL

Weights sum to 100%. Apply to every strategy evaluation in Step 6.

| # | Factor                | Weight | Description |
|---|-----------------------|--------|-------------|
| 1 | Direction alignment   | 25%    | Does the strategy match the signal direction? Neutral strategies score high on both_neutral. |
| 2 | VIX suitability       | 20%    | Is the VIX environment appropriate? Short Straddle needs low VIX. Far OTM strategies benefit from high VIX. |
| 3 | Greeks fit            | 20%    | Is net_theta > 0 at entry? Does Vega exposure fit the IV rank? Is Gamma manageable for this DTE? |
| 4 | R:R probability       | 15%    | Can this strategy realistically contribute to the 1% weekly target? Score across 1:1, 1:2, 1:3, 1:4. |
| 5 | DTE suitability       | 10%    | Is this strategy appropriate for the current DTE? Straddles: DTE 3–5. Butterflies: DTE 1–3. |
| 6 | Margin efficiency     | 5%     | Premium collected divided by margin blocked. Spreads are more efficient than naked. |
| 7 | Journal pattern match | 3%     | Historical performance in the same regime, VIX zone, and DTE range. |
| 8 | Execution complexity  | 2%     | Leg count penalty — 2-leg strategies score higher than 6-leg unless the R:R clearly justifies it. |

---

## VIX BEHAVIOUR

There is NO hard VIX block. High VIX means go farther OTM and reduce size — not stop trading.

Initial strike distance estimate (first-pass filter only, not the final strike):
```
strike_distance_estimate = ATR_daily × (VIX / 14) × 0.5
```

Final strike selection uses delta targeting (see Layer 3d and Key Decision 35).
The LLM then refines the final strike using OI buildup, max pain, PCR, and live Greeks.

Tail risk sizing rule: as strikes go farther OTM, lot count scales DOWN inversely.
Far OTM = lower premium per lot but unbounded loss potential — smaller position size compensates.

---

## RISK:REWARD TARGETS

The system evaluates all four R:R targets simultaneously. The LLM picks the one with the
highest probability of being achieved given current conditions.

- 1:1 (exit at 50% premium decay)
- 1:2 (exit at 33% premium remaining)
- 1:3 (exit at 25% premium remaining)
- 1:4 (exit at 20% premium remaining)

---

## COMPLETE ARCHITECTURE — 11 LAYERS

### Layer 0 · Feed Health Watchdog

- NSE/Zerodha KiteTicker WebSocket feed: Nifty + Sensex OHLCV + option chain ticks
- Feed watchdog validates: staleness, gaps, corrupt candles
- If feed fails: halt signal generation immediately, send Telegram alert, do not place orders
- Dual candle aggregator: builds valid 5-minute OHLCV candles for both instruments

OPTION CHAIN DATA FALLBACK HIERARCHY (in priority order):
1. NSE public API (primary source for OI, PCR, max pain, IV per strike)
2. kite.quote() per individual strike (fallback if NSE API is unavailable)
3. Local OI accumulator — aggregates OI data from KiteTicker tick stream independently
   of the NSE polling cycle, providing a warm backup at all times
4. If all three sources fail: set chain_data_available=false and block all new entries.
   Never pass an empty or partially populated option chain to the LLM — it will fabricate
   plausible-looking OI values that will cause incorrect strategy selection.

BROKER RECONCILIATION ON EVERY STARTUP:
Before any trading logic runs, main.py executes this sequence:
1. Call kite.positions() and kite.orders() to fetch live broker state
2. Compare against open position records in PostgreSQL
3. If any discrepancy is detected:
   a. Halt all new entries immediately
   b. Send Telegram alert with full discrepancy details (what broker shows vs what DB shows)
   c. Set reconciliation_status='pending' in Redis
   d. Wait for the trader to send /confirm via the Telegram bot before resuming
4. reconciliation_status must equal 'confirmed' before any order can be placed
This reconciliation runs on every startup, every systemd restart, and every crash recovery.

---

### Layer 1 · Data Store + Regime Classifier + Regime Gate

- Versioned OHLCV data store in PostgreSQL — snapshots are keyed by version ID
- Regime classifier outputs one of: trend / range / volatile
  Uses: ATR ratio, Bollinger Band width, ADX value
- Regime gate blocks both signal paths if the regime is classified as choppy or event-driven

---

### Layer 1b · Pre-Entry Gates (all three must pass — evaluated in this order)

**Gate 1 — Economic calendar gate:**
- Static events: RBI MPC dates, Union Budget, NSE F&O monthly expiry, index rebalancing dates
- Live events: feedparser polls NSE RSS and RBI RSS every 5 minutes for breaking news
- Block if any high-impact event is within 4 hours of the current time

**Gate 2 — Time-of-day gate:**
- Valid entry window: 09:45 IST to 14:30 IST only
- Hard block before 09:45 (open auction noise) and after 14:30 (close-of-day noise)
- All time comparisons use zoneinfo.ZoneInfo('Asia/Kolkata') — never UTC

**Gate 3 — Expiry-week gate (instrument-specific):**

Nifty (Tuesday expiry):
- Friday of prior week and Monday: entries open at full size
- Tuesday before 09:45: entries permitted at 50% size maximum
- Tuesday 09:45 onward: NO new Nifty entries (expiry day, Gamma too high)

Sensex (Thursday expiry):
- Monday and Tuesday: entries open at full size
- Wednesday: entries permitted at 50% size maximum
- Thursday: NO new Sensex entries (expiry day, Gamma too high)

---

### Layer 2 · Dual Signal Paths (output direction only — no strategy or strike decisions)

**Signal Path 1 — Indicator-based:**
- RSI(14): momentum bias with 30/70 thresholds
- Ichimoku Cloud: Tenkan-sen, Kijun-sen, Kumo (cloud), Chikou Span
- Support and Resistance: swing high/low levels, pivot points
- Output: bullish / bearish / neutral + confidence score (0.0–1.0)

**Signal Path 2 — Price action:**
- Candle patterns: engulfing, pin bar, doji, hammer, shooting star
- Market structure: BOS (Break of Structure), CHoCH (Change of Character)
- Order blocks: institutional supply and demand zones
- Fair Value Gaps (FVG): imbalance zones from prior impulse moves
- Output: bullish / bearish / neutral + confidence score (0.0–1.0)

Both paths use Nifty 50 price data exclusively. Both paths output direction only.
Strategy selection, strike selection, and sizing are the LLM's responsibility — not the signal paths.

---

### Layer 3 · Conflict Checker

- P1 neutral AND P2 neutral → tag as "both_neutral" — this is the strongest premium sell setup
- P1 and P2 agree directionally → pass with directional bias tag
- P1 and P2 disagree → SUPPRESS — no signal is passed downstream, no trade this cycle

---

### Layer 3b · Backtest Arena (signal path selector — separate from backtest_engine/)

Purpose: determines which signal path (P1 or P2) is currently performing better on
the range-bound probability metric — NOT direction accuracy (wrong metric for option selling).

- Metric: percentage of sessions where Nifty stayed within a 1 SD daily range
- Both paths are backtested simultaneously on versioned OHLCV snapshots
- Path 1 (indicators) is the default active path on cold start
- Dynamic path selection thresholds:
  - Backtest mode: 15% edge required before switching the active path
  - Live mode: 8% edge required (tighter threshold as live data accumulates)
  - Threshold narrows progressively as live weeks accumulate

---

### Layer 3c · Instrument Router

- Decides which instrument(s) to trade: Nifty only / Sensex only / both / neither
- Decision criteria: OI quality, bid-ask spread, liquidity at candidate strikes
- Correlation guard: since Nifty and Sensex are ~0.97 correlated —
  - First instrument gets full position size
  - Second instrument is capped at 50% size to prevent effectively doubling the same directional exposure
- Lot size injector: passes the correct instrument_spec (lot_size, strike_gap, tick) to the LLM prompt

---

### Layer 3d · VIX → Dynamic Strike Distance Engine

- Reads live India VIX level, IV rank percentage, IV crush flag
- Computes initial distance estimate: ATR_daily × (VIX / 14) × 0.5
  This is a first-pass filter only, not the final strike.

DELTA-TARGETED FINAL STRIKE SELECTION:
Final strikes are selected by targeting equal absolute delta on both legs independently,
not equal distance from spot. This corrects for Nifty put skew.
- CE leg: find the strike where delta ≈ +0.15
- PE leg: find the strike where delta ≈ -0.15
Equal-distance selection produces net negative delta (hidden bearish bias) because OTM puts
trade at higher IV than equidistant calls due to persistent put skew. Delta targeting corrects this.
The Greeks engine confirms both legs meet the delta target before the strikes are passed to the LLM.

IV CRUSH SIZING:
- When crush_flag=true AND calendar_event.hours_away < 8: allow position_size_multiplier up to 1.25
  (this is a higher-conviction setup — IV collapse after the event is the thesis)
- Add crush_exit_after_event=true to the exit_plan: the position must close by end-of-day
  after the event regardless of whether the premium target has been hit

TAIL RISK SIZER:
- As strikes move farther OTM, lot count scales down inversely
- Notional loss cap scales inversely with OTM distance
- No hard VIX block — the system always trades, just farther away and in smaller size

---

### Layer 4 · Weekly Capital Objective Tracker

- Tracks realised + unrealised P&L vs the 1% weekly target, split per instrument
- High-watermark tracker: never resets on a loss week; compounding only when HW is exceeded

COMPOUNDING RULE:
Compounding runs only after all open positions are closed. If any position is open at the
weekly reset boundary (Monday 00:00 IST), compounding is deferred until that position closes.
Compounding never fires on unrealised P&L.

WEEK BOUNDARY WITH OPEN POSITIONS:
When the weekly reset fires on Monday 00:00 IST and any position is still open:
1. Snapshot the current unrealised P&L of all open positions
2. Seed the new week's P&L tracker with that snapshot as the opening baseline
3. Open positions at week boundary are not treated as zero-cost — their current
   unrealised value carries forward into the new week

SLIPPAGE TRACKING:
- Weekly P&L always uses actual fill prices from the Zerodha order book, never LTP
- Slippage delta (actual_fill_price - ltp_at_order_time) is recorded per leg per trade
- Weekly alert fires if average slippage across all legs exceeds the BACKTEST_SLIPPAGE_POINTS threshold

Week states: hunting / target_hit / drawdown / paused / stop_week

---

### Layer 5 · Option Intelligence (6 inputs assembled for the LLM)

All 6 inputs are labelled with the instrument name (NIFTY or SENSEX) in the prompt payload.

1. Direction signal: bullish/bearish/neutral + conflict_tag + confidence score + active_path
2. VIX + strike distance: live VIX level, IV rank %, computed initial distance, crush_flag
3. Option chain: OI per strike, OI change, LTP, PCR, max pain, IV per strike
4. Greeks per strike: Delta, Theta, Vega, Gamma, IV rank for all candidate strikes
5. Days to expiry: DTE integer, expiry_day boolean, expiry_week reduction flag, Theta decay curve
6. ATR: 5-minute ATR, daily ATR, expected_move (0.5 × daily ATR)

---

### Layer 6 · LLM Decision Engine

Three call types — each has its own JSON payload schema defined in the PROMPT STRUCTURE section.

**Call type 1 — ENTRY:**
- Triggered when: no open position exists and all pre-entry gates have passed
- Task: score all applicable strategies from the 29-strategy universe using the
  7-step filter and 8-factor scoring model, pick the single best, set the full exit plan
- Also decides: which instrument(s) to trade and whether to target daily or weekly cadence

**Call type 2 — REPAIR:**
- Triggered when: the adjustment engine detects a Greeks breach on an open position
- Carries: the complete original trade record (strikes, entry premium, entry greeks, entry reasoning)
  in addition to the current live position state — the LLM cannot make a sound repair decision
  without knowing what it originally entered
- Rate limited: maximum 2 repair calls per position per day, with a 30-minute cooldown between calls
- Available repair actions: roll untested side / convert to iron condor / widen strikes / hold / exit full

**Call type 3 — EXIT REVIEW:**
- Triggered by: heartbeat monitor every 30 minutes while any position is open
- Also triggered by: DTE_critical_monitor every 10 minutes when DTE ≤ 1
- Available exit actions: trail stop / close 50% / hold / close all / let expire at zero

Weekly objective decisions owned entirely by the LLM:
- Target not hit, good setup available → execute, size to reach remaining target
- Target not hit, no valid setup → skip, wait for next signal
- Target already hit → evaluate whether additional trade is justified; if not, lock the week
- Drawdown mild (< 0.5%) → reduce size, seek a conservative recovery trade
- Drawdown severe (> 1%) → output action="stop_week"; circuit breaker will halt the system
- VIX elevated → go farther OTM, reduce size proportionally using VIX formula

---

### Layer 7 · LLM Structured Output

Every entry response must contain all of these fields (full schemas are in PROMPT STRUCTURE):

- `action`: "enter" / "skip" / "stop_week" / "wait_for_event"
- `strategy`: name, category, legs, instrument, lot_size, cadence, max_profit_rs, max_loss_rs, is_naked, is_ratio, requires_futures_hedge
- `strategy_selection`: considered (list), eliminated (dict with reasons), selection_confidence (0.0–1.0)
- `risk`: rr_selected, rr_probability, sl_premium, target_premium, position_size_multiplier, naked_risk_rules_applied, notional_loss_cap
- `exit_plan`: target_premium, sl_premium, trail_condition, hold_until, heartbeat_interval_minutes, crush_exit_after_event
- `weekly_update`: status_after, expected_contribution_rs, remaining_after_this_rs, continue_after_exit
- `greeks_at_entry`: net_delta, net_theta, net_vega, net_gamma
- `rr_scores`: probability scores for all four targets {"1:1": float, "1:2": float, "1:3": float, "1:4": float}
- `strategy_scores`: full ranked list — every evaluated strategy with its score, whether selected, and block reason if applicable
- `reasoning`: plain English explanation of conditions, selection logic, and risk warnings
- `journal_pattern_cited`: the specific past trade that most influenced this decision (date, conditions, outcome)

---

### Layer 7b · Exit Heartbeat Monitor

- Fires every 30 minutes while any position is open (scheduled by APScheduler)
- Sends an EXIT REVIEW call to the LLM with: current P&L, live Greeks, DTE, regime, VIX
- Operates independently of the adjustment engine — heartbeat is for routine exit review;
  adjustment engine is for Greeks breach response
- DTE CRITICAL OVERRIDE: when DTE ≤ 1, the heartbeat interval shortens to 10 minutes
  and is managed by the DTE_critical_monitor (not the standard APScheduler job)

---

### Layer 7c · Adjustment Engine

SCAN INTERVALS (post-entry, while position is open):
- Standard: every 5 minutes
- Naked position (is_naked=true): every 2 minutes
- DTE critical (DTE ≤ 1): every 60 seconds for ALL open positions

DTE CRITICAL MODE — activates automatically when any open position has DTE ≤ 1:
- Replaces the standard scan with a 60-second continuous monitor
- Forces an EXIT REVIEW LLM call every 10 minutes (overrides the 30-minute heartbeat)
- Hard rule (no LLM approval required): if DTE=1 AND |net_delta| > 0.40, auto-close
  all legs at market immediately — this is pure capital protection, not a strategy decision

EXPIRY RISK SCANNER — runs at DTE=1 (full trading day) and DTE=0 (expiry morning):
- For any leg that is ITM by more than 0.5× the premium collected at entry:
  - Force an EXIT REVIEW LLM call with force_exit_itm=true in the payload
  - If the LLM does not respond within 60 seconds: auto-close the ITM leg at market
- Never allow an ITM short leg to reach expiry without an explicit close decision

STANDARD BREACH TRIGGERS:
- Delta drift beyond configured threshold
- Strike breach appears imminent (spot within 1 ATR of short strike)
- Unrealised loss reaches 50% of max_loss

NAKED LEG EXTRA TRIGGER:
- If spot moves 0.5 SD against the naked leg direction: immediate repair call (bypasses scan cycle)

HARD STOP EMERGENCY (bypasses all rate limits):
- If unrealised loss exceeds 2× the original max_loss (position has gapped through the SL):
  circuit_breaker.py executes market-close of all legs immediately without LLM involvement

REPAIR RATE LIMITS (tactical adjustments only — not emergency exits):
- Maximum 2 repair calls per position per day
- 30-minute cooldown between repair calls
- These limits do NOT apply to the Hard Stop Emergency path above

AFTER EVERY REPAIR OR ROLL:
- Cancel the existing GTC SL order at the broker for the affected legs
- Place new GTC SL-M orders reflecting the updated position structure and new premium base
- Update the SL order IDs in Redis and PostgreSQL

REPAIR EXECUTION — strictly sequential:
1. Place the close order for the leg being rolled
2. Wait for confirmed fill from fill_monitor (maximum 60-second wait)
3. Only then place the new open order for the replacement leg
4. If the close order does not fill within 60 seconds: cancel it, alert trader, abandon the repair

SHADOW PAPER ON HOLD DECISION:
When the LLM decides to hold instead of repair, shadow paper-trades the alternative repair
action in parallel for post-trade comparison.

---

### Layer 8 · Risk Management Engine

**Position sizer:**
- Instrument-aware: uses NIFTY_LOT_SIZE=65 or SENSEX_LOT_SIZE=20 from settings
- ATR-based lot count — notional loss cap scales inversely with OTM distance
- Hard maximum: 2% of deployed capital per trade in notional loss terms

**Margin check (runs before every order):**
- Call kite.margins() to fetch the SPAN + Exposure margin required for the full multi-leg trade
- If available_margin < required_margin × 1.1 (10% safety buffer):
  reject the trade entirely, log the rejection, send Telegram alert, wait for the next signal
- Never place partial legs — it is better to miss a trade than to hold an unprotected leg

**Exposure guard:**
- Correlation guard: max 50% size on the second instrument (Nifty + Sensex correlation = 0.97)
- SEBI MWPL check: before every order, verify that open interest in the target strike does not
  exceed 95% of the market-wide position limit. If MWPL > 95%: skip that strike, move to the
  next valid strike farther OTM. Zerodha provides OI data per strike.

**Tick-level circuit breaker:**
- Computes unrealised P&L from live LTP on every KiteTicker tick — not on the 5-minute scan interval
- Fires immediately when intraday MTM loss exceeds 1% of deployed capital at any tick
- When fired: pause all new entries on both instruments, trigger emergency re-evaluation, alert trader
- Also fires when: both LLM APIs are down for > 5 minutes AND unrealised loss > 50% of max_loss
  → auto-close all legs at market via rule-based (non-LLM) code path in circuit_breaker.py

**Broker SL manager:**
- After every entry fill is confirmed: immediately place a GTC SL-M order at Zerodha for each leg
  at the SL level specified in the LLM's exit_plan
- Store all Zerodha SL order IDs in Redis (key: sl_orders:{position_id}) and PostgreSQL
- On every startup and crash recovery: call kite.orders() and verify each stored SL order ID
  is still live at the broker with OPEN status
- If any SL order is missing, cancelled, or rejected: re-place it immediately before allowing any trading
- After every repair/roll: cancel old SL orders and place new ones for the updated position

---

### Phase Gate · Month 1 (Paper Trading Only)

- All LLM-generated trade plans are logged and sent via Telegram alert
- NO live orders are placed on either instrument — executor is hard-locked
- Paper P&L is tracked: what would have happened if trades had executed
- High-watermark is tracked on paper P&L to validate the compounding model
- After month 1: review paper P&L vs weekly targets, validate signal quality and frequency,
  assess LLM reasoning quality, then unlock the executor via deliberate config change

---

### Layer 9 · Output Consumers

**1. Alert engine:**
- Primary: Telegram (python-telegram-bot)
- Fallback: email (smtplib)
- Sends: full trade plan, instrument, strikes, R:R rationale, reasoning summary, weekly P&L status
- Also handles: /confirm command from trader to clear reconciliation_status after startup

**2. Order executor (hard-locked in Month 1):**

ATOMIC MULTI-LEG LOGIC:
- Place all legs simultaneously via Zerodha basket order
- Wait up to 30 seconds for fill confirmations on all legs from fill_monitor
- If any leg is unfilled at the 30-second timeout:
  a. Cancel all unfilled legs immediately
  b. Exit all filled legs at market immediately
  c. Log the event with full details
  d. Send Telegram alert
  e. Do not retry — wait for the next valid signal
- Never hold a partial multi-leg position under any circumstances

POSITION_ACTION_LOCK:
- Use Redis SETNX to acquire a lock per position_id before making any LLM call
- Any competing trigger (heartbeat, adjustment engine) that arrives while a lock is held
  is queued — not dropped
- Lock TTL = 10 seconds to prevent deadlock on LLM timeout
- Release the lock immediately after the LLM response is processed and any resulting orders are confirmed

**3. Re-eval trigger:**
- Runs weekly (every Monday before market open)
- Re-runs both backtest paths on accumulated OHLCV data
- Updates the dynamic path selection threshold
- Promotes the better-performing path if the edge threshold is crossed
- Adds the week's trades to the pattern analyser feed

---

### Layer 9b · Shadow Paper Mode (permanent — runs even after going live)

- Rejected trade tracker: paper-executes every entry signal that the LLM decided to skip,
  tracking what would have happened if it had executed
- Held repair tracker: paper-executes the alternative repair action whenever the LLM chooses
  to hold, tracking what would have happened if it had repaired
- Selectivity score: computed weekly — shows whether the LLM is too conservative,
  appropriately selective, or too aggressive
- All shadow results are split per instrument and per strategy category

---

### Layer 10 · Order State Feedback

- Fill monitor: tracks fill status, partial fills, rejections, and actual fill prices
  per leg from the Zerodha order book (not LTP)
- Position tracker: maintains the list of open legs per instrument with actual fill prices
  and computed slippage delta per leg
- Live P&L ledger: actual live P&L vs paper P&L, split per instrument
- All feedback flows into: weekly_tracker, exposure_guard, circuit_breaker

REDIS WRITE-THROUGH TO POSTGRESQL:
Every write to Redis for critical state (open positions, SL order IDs, weekly P&L baseline,
access token) is simultaneously written to PostgreSQL. On Redis unavailability:
- Read all critical state from PostgreSQL
- Log degraded mode
- Send Telegram alert
- Continue operating (no halt required for Redis-only failure)
Redis is configured with AOF persistence (appendonly yes) so in-memory state survives restarts.

TIMEZONE ENFORCEMENT (non-negotiable):
- All datetime objects use zoneinfo.ZoneInfo('Asia/Kolkata') — no naive datetimes anywhere
- APScheduler is initialised with timezone='Asia/Kolkata'
- All JSON timestamps use ISO 8601 format with +05:30 offset
- main.py startup sequence asserts that the server OS timezone equals 'Asia/Kolkata' and
  raises a RuntimeError if not — do not proceed past this check

---

### Layer 10b · Trade Journal + Evaluation Schema + Pattern Analyser

Trade journal stores per trade:
- Strategy name, category, instrument, lot_size, lots_traded
- All leg details: strike, type (CE/PE), action (buy/sell), entry_ltp, actual_fill_price, slippage_delta
- Entry Greeks: net_delta, net_theta, net_vega, net_gamma
- Context at entry: VIX, IV rank, regime, DTE, R:R selected, journal_pattern_cited
- Adjustments made: list of repair actions with timestamps
- Exit: exit_premium, exit_reason, actual_pnl_rs, predicted_pnl_rs, pnl_accuracy_pct

Evaluation schema: predicted P&L vs actual P&L, range_breached boolean, R:R accuracy

Pattern analyser:
- Indexes all trades by pattern_tags (regime + VIX zone + DTE range + strategy)
- Computes best-performing conditions per strategy
- Last 5 similar setups (matched by regime + VIX zone + DTE range) are injected into every
  LLM entry call as journal_context

---

## FEEDBACK LOOPS (7 active)

1. Live P&L → Weekly tracker (real-time target gauge, updated on every fill and every tick)
2. Position tracker → Exposure guard (prevents double-entry on same instrument)
3. Circuit breaker → Risk engine (emergency pause + rule-based close)
4. Trade journal → LLM prompt (journal_context: last 5 similar setups)
5. Shadow mode → LLM prompt (selectivity_score: is the LLM too conservative?)
6. Adjustment engine → LLM (repair calls with full original trade record)
7. Re-eval trigger → Backtest arena (weekly path re-scoring and threshold update)

---

## LLM SETUP

### Primary: Claude Sonnet 4.5

- Used for: all entry calls, repair calls, and exit review calls
- temperature = 0 (deterministic — trading decisions must not vary on identical inputs)
- Native JSON output mode enabled
- Model string: use the exact dated version (e.g., "claude-sonnet-4-5-20251022") — never an alias
- Log the model version string from every API response; alert if it changes unexpectedly
- 200K context window is sufficient for the full prompt including journal history

### Fallback: GPT-4o

- Activates when: Claude exceeds the 5-second timeout OR returns an HTTP 5xx error
- Identical prompt schema — same JSON payload is sent to both models
- temperature = 0
- Model string: use the exact dated version (e.g., "gpt-4o-2024-11-20") — never an alias

### Timeout and fallback chain:

```
Claude call
  → if response time > 5s OR HTTP 5xx: retry Claude once (same payload)
  → if retry also fails: call GPT-4o
  → if GPT-4o also fails: NO new order placed
    → existing open positions remain protected by GTC SL orders at the broker
    → log the full outage with timestamp and duration
    → send Telegram alert
```

### LLM outage emergency rule:
If both APIs are unreachable for more than 5 minutes AND any open position has unrealised
loss > 50% of max_loss: circuit_breaker.py executes a rule-based market-close of all affected
legs without LLM involvement. This is not a strategy decision — it is capital protection.

### Latency expectations:
- Entry call: 1.5–2.5s typical, 5s worst case
- Repair call: 1.8–3.0s typical (larger payload with original trade record)
- Exit review call: 1.0–2.0s (smaller payload)
- Daily API calls: approximately 15–25 total
- Daily cost estimate: approximately ₹150–200 (Claude Sonnet 4.5)

---

## PROMPT STRUCTURE (exact payloads sent to the LLM)

### System prompt (sent once per session, before any user-turn messages):

```
You are an expert Nifty 50 and Sensex weekly option selling strategist operating a
fully automated trading system. Your primary objective is capital preservation first
and 1% return on deployed margin per week second.

You receive structured JSON payloads and must respond with structured JSON only —
no markdown, no preamble, no explanation outside the JSON fields.

THE 10 HARD RULES — you must never violate any of these under any circumstances:

1. Never output action="enter" if expiry.valid_entry_window is false.
   (The entry window is 09:45–14:30 IST. Outside this window, no new entries.)

2. Never output action="enter" if expiry.expiry_day is true.
   (Nifty: Tuesday is expiry day. Sensex: Thursday is expiry day. No new entries on expiry day.)

3. Never select a naked strategy (Short Call, Short Put, or any ratio spread with a
   naked leg) if ANY of these conditions is true:
   - direction.confidence < 0.85
   - vix.level > 18
   - the delta of the naked leg would exceed 0.15
   - expiry.dte ≤ 2

4. If week_state.drawdown_pct > 1.0, you must output action="stop_week".
   No other action is permitted when weekly drawdown exceeds 1%.

5. If week_state.drawdown_pct is between 0.5 and 1.0 (inclusive), you must set
   risk.position_size_multiplier ≤ 0.5. Do not use full size during drawdown.

6. Never output action="enter" if calendar_event.impact is "high" and
   calendar_event.hours_away < 4.

7. Never output a repair action if adjustment_limits.adjustments_today >=
   adjustment_limits.max_per_day.

8. Never output a repair action if adjustment_limits.cooldown_available is false.

9. For all premium-selling strategies, greeks_at_entry.net_theta must be positive (> 0).
   Do not enter a premium-selling strategy where you would be paying net Theta.

10. If strategy.requires_futures_hedge is true, output action="skip".
    Futures hedging is Phase 2 only and is not available in the current system.
```

---

### Entry call JSON payload (user turn):

```json
{
  "call_type": "entry",
  "timestamp": "2025-03-17T10:15:00+05:30",
  "direction": {
    "signal": "neutral",
    "confidence": 0.82,
    "active_path": "P1",
    "conflict_tag": "both_neutral",
    "regime": "range"
  },
  "vix": {
    "level": 14.2,
    "zone": "mid",
    "crush_flag": false,
    "iv_rank_pct": 58
  },
  "option_chain": {
    "instrument": "NIFTY",
    "spot": 22480,
    "pcr": 1.12,
    "max_pain": 22400,
    "top_oi_ce": 22600,
    "top_oi_pe": 22300,
    "chain_data_available": true
  },
  "greeks": {
    "atm_strike": 22500,
    "candidates": [
      {
        "strike": 22600, "type": "CE",
        "delta": 0.14, "theta": -38.2, "vega": 42.1, "gamma": 0.0012, "iv": 0.162
      },
      {
        "strike": 22300, "type": "PE",
        "delta": -0.15, "theta": -36.8, "vega": 41.7, "gamma": 0.0011, "iv": 0.178
      }
    ]
  },
  "expiry": {
    "dte": 3,
    "expiry_day": false,
    "expiry_week_status": "normal",
    "valid_entry_window": true
  },
  "atr": {
    "value_5min": 28.4,
    "value_daily": 186.2,
    "expected_move": 93.1
  },
  "calendar_event": {
    "active": false,
    "name": null,
    "impact": null,
    "hours_away": null
  },
  "instrument_spec": {
    "name": "NIFTY",
    "lot_size": 65,
    "strike_gap": 50,
    "tick": 0.05
  },
  "week_state": {
    "margin_deployed": 500000,
    "target_amount": 5000,
    "pnl_realised": 1800,
    "pnl_remaining": 3200,
    "drawdown_pct": 0.0,
    "high_watermark": 512400,
    "current_capital": 501800,
    "status": "hunting",
    "open_positions": 0
  },
  "journal_context": [
    {
      "date": "2025-03-10",
      "strategy": "short_strangle",
      "regime": "range",
      "vix_at_entry": 13.8,
      "rr_selected": "1:2",
      "actual_pnl_rs": 2210,
      "range_breached": false,
      "exit_reason": "target_hit"
    }
  ]
}
```

---

### Repair call JSON payload (user turn):

```json
{
  "call_type": "repair",
  "timestamp": "2025-03-17T11:45:00+05:30",
  "original_trade": {
    "entry_time": "2025-03-17T10:15:00+05:30",
    "strategy": "short_strangle",
    "instrument": "NIFTY",
    "legs": [
      { "strike": 22600, "type": "CE", "action": "sell", "entry_ltp": 68, "actual_fill": 69.5 },
      { "strike": 22300, "type": "PE", "action": "sell", "entry_ltp": 58, "actual_fill": 59.0 }
    ],
    "net_premium_collected": 126,
    "rr_selected": "1:2",
    "sl_level": 378,
    "target_level": 63,
    "entry_reasoning": "both_neutral + range regime + IV rank 58 + DTE 3",
    "entry_greeks": {
      "net_delta": 0.04,
      "net_theta": 74.5,
      "net_vega": -67.0,
      "net_gamma": -0.0023
    }
  },
  "live_position": {
    "current_pnl_rs": -1840,
    "pnl_pct_of_max_loss": 3.7,
    "current_ltp": { "22600CE": 142, "22300PE": 44 },
    "live_greeks": {
      "net_delta": -0.38,
      "net_theta": 68.2,
      "net_vega": -71.4,
      "net_gamma": -0.0031
    },
    "trigger_reason": "delta_drift"
  },
  "expiry": { "dte": 2, "expiry_day": false },
  "vix": { "level": 14.8, "zone": "mid" },
  "week_state": {
    "pnl_realised": 1800,
    "pnl_remaining": 3200,
    "drawdown_pct": 0.0,
    "status": "hunting"
  },
  "adjustment_limits": {
    "adjustments_today": 0,
    "max_per_day": 2,
    "cooldown_available": true,
    "remaining_today": 2
  }
}
```

---

### Exit review call JSON payload (user turn, sent by heartbeat monitor):

```json
{
  "call_type": "exit_review",
  "timestamp": "2025-03-17T12:00:00+05:30",
  "open_position": {
    "strategy": "short_strangle",
    "instrument": "NIFTY",
    "entry_time": "2025-03-17T10:15:00+05:30",
    "legs": [
      { "strike": 22600, "type": "CE", "action": "sell", "entry_ltp": 68, "current_ltp": 42 },
      { "strike": 22300, "type": "PE", "action": "sell", "entry_ltp": 58, "current_ltp": 21 }
    ],
    "net_premium_collected": 126,
    "current_net_premium": 63,
    "pnl_realised_pct": 50.0,
    "pnl_rs": 4095,
    "sl_level": 378,
    "target_level": 63,
    "rr_selected": "1:2"
  },
  "live_greeks": {
    "net_delta": 0.02,
    "net_theta": 68.2,
    "net_vega": -58.1,
    "net_gamma": -0.0018
  },
  "expiry": { "dte": 2, "expiry_day": false },
  "regime": "range",
  "vix": { "level": 13.8, "zone": "low" },
  "week_state": {
    "pnl_realised": 1800,
    "pnl_remaining": 3200,
    "target_amount": 5000,
    "status": "hunting"
  }
}
```

Note on pnl_rs in the exit review payload: this is the rupee P&L at current premiums.
Calculation: (net_premium_collected - current_net_premium) × lots × lot_size
= (126 - 63) × 1 × 65 = 4,095 rupees per lot.

---

### Exit review output schema (LLM response):

```json
{
  "action": "hold",
  "reasoning": "50% decay reached but DTE 2 still allows meaningful Theta capture. Delta near zero — no directional risk. Regime unchanged. Holding to target.",
  "exit_plan_update": {
    "new_target_premium": 32,
    "trail_stop_premium": 95,
    "hold_until": "expiry_or_target"
  },
  "weekly_update": {
    "status_after": "hunting",
    "expected_contribution_rs": 4095,
    "remaining_after_this_rs": 905
  }
}
```

---

### Entry output schema (LLM response):

```json
{
  "action": "enter",
  "strategy": {
    "name": "short_strangle",
    "category": "neutral_premium",
    "cadence": "weekly",
    "legs": [
      { "strike": 22600, "type": "CE", "action": "sell", "target_delta": 0.14 },
      { "strike": 22300, "type": "PE", "action": "sell", "target_delta": -0.15 }
    ],
    "net_premium_pts": 126,
    "max_profit_rs": 8190,
    "max_loss_rs": 24570,
    "lots": 1,
    "lot_size": 65,
    "is_naked": false,
    "is_ratio": false,
    "requires_futures_hedge": false
  },
  "strategy_selection": {
    "considered": ["iron_condor", "short_strangle", "broken_wing_butterfly"],
    "eliminated": {
      "iron_condor": "IV rank 58 is sufficient for strangle — condor would reduce credit unnecessarily",
      "broken_wing_butterfly": "no directional bias present — symmetric strangle is preferred"
    },
    "selection_confidence": 0.81
  },
  "risk": {
    "rr_selected": "1:2",
    "rr_probability": 0.74,
    "sl_premium": 378,
    "target_premium": 63,
    "position_size_multiplier": 1.0,
    "naked_risk_rules_applied": false,
    "notional_loss_cap": 24570,
    "margin_required_estimate_rs": 85000
  },
  "weekly_update": {
    "status_after": "hunting",
    "expected_contribution_rs": 8190,
    "remaining_after_this_rs": 0,
    "continue_after_exit": false
  },
  "greeks_at_entry": {
    "net_delta": 0.04,
    "net_theta": 74.5,
    "net_vega": -67.0,
    "net_gamma": -0.0023
  },
  "exit_plan": {
    "target_premium": 63,
    "sl_premium": 378,
    "trail_condition": "close_50pct_at_50pct_decay",
    "hold_until": "target_or_sl",
    "heartbeat_interval_minutes": 30,
    "crush_exit_after_event": false
  },
  "reasoning": "both_neutral signal with range regime and IV rank 58 — ideal short strangle conditions. Put skew accounted for: CE strike selected at delta 0.14, PE strike at delta -0.15 to achieve delta-neutral entry. Iron condor would reduce credit by ~30 points without meaningfully improving risk profile at this DTE. Journal match: 2025-03-10 identical conditions — target hit.",
  "journal_pattern_cited": "2025-03-10: short_strangle · range · VIX 13.8 · DTE 4 · target_hit · P&L ₹2,210",
  "rr_scores": { "1:1": 0.81, "1:2": 0.74, "1:3": 0.52, "1:4": 0.31 },
  "strategy_scores": [
    { "rank": 1, "name": "short_strangle",         "score": 84, "selected": true,  "blocked_reason": null },
    { "rank": 2, "name": "iron_condor",             "score": 78, "selected": false, "blocked_reason": null },
    { "rank": 3, "name": "jade_lizard",             "score": 69, "selected": false, "blocked_reason": null },
    { "rank": 4, "name": "broken_wing_butterfly",   "score": 61, "selected": false, "blocked_reason": null },
    { "rank": 5, "name": "short_call",              "score": 38, "selected": false, "blocked_reason": "confidence 0.82 is below the 0.85 minimum required for naked selling" }
  ]
}
```

P&L verification (1 lot, lot_size 65):
- max_profit_rs = 126 pts × 1 lot × 65 = ₹8,190
- max_loss_rs = 378 pts × 1 lot × 65 = ₹24,570
- pnl_pct_of_max_loss in live_position = current_loss_rs / max_loss_rs × 100

---

## TECH STACK

| Component        | Technology              | Reason |
|------------------|-------------------------|--------|
| Language         | Python 3.11+            | Zerodha SDK is Python native |
| Concurrency      | asyncio                 | WebSocket + scheduler + LLM calls without threads |
| Broker SDK       | kiteconnect v4          | Zerodha official SDK |
| Market data      | KiteTicker WebSocket    | Real-time ticks for Nifty + Sensex + options |
| Option chain     | NSE public API          | OI, PCR, max pain, IV per strike |
| VIX              | KiteTicker token 264969 | Real-time India VIX |
| Indicators       | pandas-ta               | RSI, Ichimoku, ATR, pivots |
| Greeks           | py_vollib               | Black-Scholes Delta, Theta, Vega, Gamma, IV |
| Data frames      | pandas 2.x + numpy      | OHLCV candles, rolling windows |
| Primary LLM      | anthropic SDK           | Claude Sonnet 4.5 (dated model string) |
| Fallback LLM     | openai SDK              | GPT-4o (dated model string) |
| Output validation| pydantic v2             | Schema validation of every LLM response before acting |
| Retry logic      | tenacity                | Exponential backoff + Claude→GPT-4o chain |
| Primary DB       | PostgreSQL 16           | Trade journal, backtest scores, P&L history, state persistence |
| ORM              | SQLAlchemy 2.x async    | Async DB operations |
| Cache / state    | Redis 7                 | Live Greeks, rate limiters, running P&L, SL order IDs |
| Scheduler        | APScheduler 3.x         | 5-min Greeks scan, 30-min heartbeat, weekly reset |
| News watchdog    | feedparser + httpx      | NSE + RBI RSS feeds every 5 minutes |
| Alerts           | python-telegram-bot     | Primary alert channel + /confirm command |
| Email            | smtplib                 | Fallback alerts |
| Logging          | loguru                  | Structured JSON logs per event |
| Error tracking   | sentry-sdk              | Live exception capture with stack traces |
| Server           | AWS EC2 t3.medium       | Mumbai region (ap-south-1) — low latency to NSE |
| OS               | Ubuntu 22.04 LTS        | Stable, Python 3.11 available natively |
| Process mgmt     | systemd                 | Auto-restart on crash |
| Static IP        | Elastic IP              | Required for Zerodha Kite API IP whitelist |
| Testing          | pytest + pytest-asyncio | Unit tests, async tests, mock broker |
| Secrets          | python-dotenv           | .env file — secrets never hardcoded |
| Package mgmt     | uv                      | Faster than pip, deterministic dependency locking |
| CI/CD            | GitHub Actions          | Automated test + deploy to EC2 on push to main |

---

## PROJECT STRUCTURE (55 Python files total)

### Core system (42 files):

```
nifty_option_bot/
├── main.py                           # Entry point: IST check → token refresh → broker reconciliation → event loop
├── config/
│   └── settings.py                   # All config loaded from .env via pydantic-settings
├── feed/
│   ├── watchdog.py                   # Feed health: staleness, gaps, corrupt candles
│   ├── candle_aggregator.py          # 5-minute OHLCV candle builder from tick stream
│   ├── token_manager.py              # Daily Zerodha token refresh at 08:00 IST → Redis
│   └── oi_accumulator.py             # Local OI aggregation from KiteTicker ticks (option chain backup)
├── data/
│   └── store.py                      # Versioned OHLCV store in PostgreSQL
├── signals/
│   ├── regime.py                     # Regime classifier: trend / range / volatile
│   ├── path1_indicators.py           # RSI + Ichimoku + S&R
│   ├── path2_price_action.py         # BOS + CHoCH + order blocks + FVG
│   └── conflict_checker.py           # both_neutral / directional agree / suppress
├── backtest/
│   ├── engine.py                     # Range-bound probability scorer (P1 vs P2 selector)
│   └── selector.py                   # Dynamic threshold path selector
├── options/
│   ├── chain_parser.py               # NSE option chain parser + fallback hierarchy
│   ├── greeks_engine.py              # py_vollib Greeks per strike + delta-targeting
│   ├── vix_strike_engine.py          # VIX distance estimate → delta-targeted final strikes
│   └── instrument_router.py          # Nifty/Sensex selector + correlation guard
├── gates/
│   ├── calendar_gate.py              # Static events + live NSE/RBI RSS watchdog
│   ├── time_gate.py                  # 09:45–14:30 IST entry window
│   └── expiry_gate.py                # Instrument-specific expiry rules (Tue/Thu)
├── llm/
│   ├── prompt_builder.py             # Assembles full JSON payload for each call type
│   ├── claude_client.py              # Anthropic SDK + GPT-4o fallback + model version pin + logging
│   └── output_validator.py           # Pydantic schema validation of every LLM response
├── capital/
│   ├── weekly_tracker.py             # P&L vs 1% target + carry-forward + slippage tracking
│   └── compounding.py                # High-watermark logic + compounding (no unrealised)
├── risk/
│   ├── position_sizer.py             # Instrument-aware lot sizing + margin check
│   ├── exposure_guard.py             # Correlation guard + MWPL check
│   ├── circuit_breaker.py            # Tick-level MTM monitor + rule-based emergency close
│   └── broker_sl_manager.py          # GTC SL-M orders at broker + verification + post-repair update
├── execution/
│   ├── adjustment_engine.py          # Greeks monitor + DTE critical mode + expiry risk scanner
│   ├── heartbeat_monitor.py          # 30-min exit review scheduler + position_action_lock
│   ├── order_executor.py             # Atomic multi-leg + sequential repair + slippage recording
│   └── fill_monitor.py               # Order status polling + actual fill prices + slippage delta
├── reconciliation/
│   └── broker_reconciler.py          # Startup reconciliation: kite.positions() vs PostgreSQL
├── journal/
│   ├── trade_journal.py              # Full trade records in PostgreSQL including slippage
│   ├── evaluator.py                  # Predicted vs actual P&L evaluation
│   └── pattern_analyser.py           # Best-conditions index per strategy
├── shadow/
│   └── paper_mode.py                 # Parallel paper trading + rejected trade tracker
└── alerts/
    ├── telegram_engine.py            # Telegram alerts + /confirm command handler
    └── email_engine.py               # Email fallback alerts
```

### Additive layer — Kite v3 integration, backtesting, reporting (13 files):

```
nifty_option_bot/
├── kite/
│   ├── auth.py                       # Kite v3 OAuth login flow + session management
│   ├── historical_ingester.py        # Bulk OHLCV + options historical data download
│   ├── live_bridge.py                # KiteTicker WebSocket → candle_aggregator bridge
│   └── instrument_registry.py        # Symbol → instrument token resolver
├── backtest_engine/
│   ├── runner.py                     # Orchestrates full backtest run across all strategies
│   ├── strategy_simulator.py         # Simulates all 29 strategies on historical data
│   ├── expiry_calendar.py            # Tuesday (Nifty) + Thursday (Sensex) expiry generator
│   ├── options_pricer.py             # Black-Scholes pricing for historical strikes
│   ├── slippage_model.py             # Bid-ask spread + market impact estimates
│   └── cost_model.py                 # Zerodha brokerage: ₹20/order + STT + stamp + NSE charges
└── reporting/
    ├── report_builder.py             # Per-strategy performance report assembly
    ├── metrics.py                    # Sharpe, Sortino, max drawdown, win rate, R:R accuracy
    └── report_exporter.py            # Export to CSV + PDF + Telegram summary
```

---

## KEY DESIGN DECISIONS (47 total — do not change any of these without explicit instruction)

**Signal and strategy separation:**
1. Signal paths output direction only. Strategy selection, strike selection, and sizing are 100% the LLM's responsibility. Never put strategy logic into the signal paths.
2. VIX never blocks trading. High VIX means farther strikes and smaller size — not no trade.
3. Both signal paths must agree to pass a signal. Disagreement = suppress. Both neutral = strongest premium sell setup, tagged both_neutral.
4. The backtest metric for path selection is range-bound probability — not direction accuracy. Direction accuracy is the wrong metric for option selling.

**LLM and execution:**
5. Temperature = 0 for all LLM calls. Trading decisions must be deterministic for identical inputs.
6. Pydantic validates every LLM response before any order is placed. If validation fails: try fallback LLM. If both fail: no order.
7. Adjustment engine rate limit: max 2 tactical repairs per position per day, 30-minute cooldown. This limit does NOT apply to emergency hard stops.
8. Original trade record is always injected into repair calls. The LLM cannot make a sound repair decision without knowing what it originally entered and why.
9. Month 1 is paper trading only. The executor is hard-locked in code. Unlocking requires a deliberate PAPER_TRADING_MODE=false config change after manual review.

**Capital and risk:**
10. High-watermark never resets on a loss week. Compounding triggers only when realised capital exceeds the previous high-watermark.
11. Nifty and Sensex are ~0.97 correlated. Max 50% size on the second instrument to prevent effectively doubling directional exposure.
12. All SL orders are placed at the broker as GTC SL-M orders immediately after every entry fill. LLM failure = positions still protected by hard stops at exchange level.
13. Full strategy universe: 29 unique strategies, 8 categories. LLM scores all applicable strategies using the 7-step filter + 8-factor model. Returns full ranked score list for the journal.
14. Naked selling is strictly gated: confidence ≥ 0.85 · VIX ≤ 18 · delta ≤ 0.15 · early in the expiry week only · size = 0.5% capital · SL at 3× premium · 2-minute Greeks scan · 0.5 SD move triggers immediate repair.
15. Gamma scalping is Phase 2 only. Requires Nifty futures for delta hedging. In Phase 1, always output action="skip" when selected.
16. Calendar and diagonal spreads require tracking two expiry legs with different instrument tokens. Both legs are stored as a single linked trade record in the journal.
17. Ratio spreads: max 1:2. The naked short leg is governed by all naked selling rules — delta ≤ 0.15, SL at 3× net premium.
18. Category 8 complex structures require passing the liquidity gate: bid-ask ≤ 5 points per leg, max 5 legs per Zerodha basket order.
19. LLM entry output must include strategy_selection.considered, strategy_selection.eliminated, strategy_selection.selection_confidence, strategy.is_naked, and strategy.requires_futures_hedge.
20. Zerodha access token expires at midnight IST. token_manager.py refreshes at 08:00 IST, writes to Redis. All modules read from Redis exclusively — never from .env.
21. SEBI MWPL check: if OI on the target strike > 95% of the market-wide position limit, skip that strike and move to the next valid strike farther OTM.

**Kite v3 and backtesting (additive layer):**
22. Nifty lot size = 65. Sensex lot size = 20. Every P&L calculation, position sizing, margin estimate, and P&L report throughout the entire system uses these values. NIFTY_LOT_SIZE and SENSEX_LOT_SIZE in .env are the single source of truth.
23. Nifty expires Tuesday. Sensex expires Thursday. The expiry-week gate, expiry calendar, and all DTE calculations are instrument-specific. Never conflate the two expiry days.
24. backtest_engine/ is a separate system from backtest/. The backtest/ module measures range-bound probability to select the better signal path. backtest_engine/ simulates all 29 strategies against historical option data. Do not merge them.
25. Historical data and live data share the ohlcv_candles table with a source field ('kite' for historical, 'live' for real-time). All downstream modules query this single table with no distinction at read time.
26. Brokerage costs must be deducted in all backtest P&L calculations. Use Zerodha F&O costs: ₹20/order + STT (0.05% on sell-side premium) + exchange charges + GST. Never report gross P&L as net P&L.
27. All backtest P&L is reported in both points and rupees. Rupees = points × lots × lot_size.

**Production safety (all from pre-production audit):**
28. Margin check before every order: query kite.margins() for the full multi-leg SPAN + Exposure requirement. Reject if available_margin < required × 1.1. Never place partial legs due to insufficient margin.
29. Mark-to-market circuit breaker operates on every KiteTicker tick — not on the 5-minute scan interval. Fires immediately at 1% intraday MTM loss.
30. Broker SL manager places GTC SL-M orders at Zerodha after every entry fill. Verifies all SL orders are live on every startup. Re-places any missing SL before allowing trading. Cancels and replaces SL after every repair/roll.
31. Atomic multi-leg execution: all legs fill within 30 seconds or the entire order is rolled back. No partial multi-leg positions are ever held.
32. Sequential repair execution: (1) close the outgoing leg and await confirmed fill (max 60s), then (2) place the new leg. If the close does not fill in 60 seconds: cancel, alert, and abandon the repair.
33. Slippage tracking: all P&L uses actual fill prices from the Zerodha order book. Slippage delta = actual_fill - ltp_at_order_time, recorded per leg in the trade journal.
34. Position action lock: Redis SETNX lock per position_id prevents simultaneous LLM calls from the heartbeat monitor and adjustment engine. Competing triggers are queued, not dropped. Lock TTL = 10 seconds.
35. Delta-targeted strike selection: CE leg targets delta ≈ +0.15; PE leg targets delta ≈ -0.15, independently. This corrects for Nifty put skew which causes hidden bearish bias in equal-distance selection.
36. DTE critical mode: when any open position has DTE ≤ 1, Greeks scan frequency increases to 60-second intervals. DTE_critical_monitor forces exit review every 10 minutes. Hard rule (no LLM): if DTE=1 AND |delta| > 0.40, auto-close at market.
37. Expiry risk scanner: at DTE=1 and DTE=0, any leg ITM by more than 0.5× premium collected forces an exit_review call with force_exit_itm=true. If LLM does not respond within 60 seconds: auto-close the ITM leg at market.
38. IV crush sizing: when crush_flag=true AND hours_away < 8, position_size_multiplier may reach 1.25. crush_exit_after_event=true is added to the exit_plan — close end-of-day after the event.
39. Broker reconciliation on every startup: kite.positions() + kite.orders() are reconciled against PostgreSQL before any trading logic runs. Any discrepancy halts entries until the trader sends /confirm.
40. Option chain fallback hierarchy: NSE API → kite.quote() → local OI accumulator. If all three fail: block all new entries. Never pass an empty chain to the LLM.
41. Redis write-through: all critical Redis state is simultaneously written to PostgreSQL. On Redis failure: read from PostgreSQL, log degraded mode, alert. Redis uses AOF persistence.
42. Timezone enforcement: all datetime objects use zoneinfo.ZoneInfo('Asia/Kolkata'). APScheduler uses timezone='Asia/Kolkata'. main.py asserts the OS timezone is Asia/Kolkata on startup — RuntimeError if not.
43. Weekly reset with open positions: unrealised P&L of all open positions is snapshotted at the weekly boundary and used as the opening baseline of the new week. Compounding is deferred until all positions close.
44. Hard stop emergency bypass: unrealised loss > 2× original max_loss triggers market-close of all legs via circuit_breaker.py, bypassing the LLM entirely and bypassing the repair rate limit.
45. Rule-based emergency exit: both LLM APIs unreachable for > 5 minutes AND unrealised loss > 50% of max_loss → auto-close at market via circuit_breaker.py. Non-LLM code path.
46. LLM model version pinning: all API calls use the exact dated model string (e.g. "claude-sonnet-4-5-20251022"). Log the model version from every response. Alert immediately if the version changes unexpectedly. Re-run backtest validation suite before upgrading to a new model version.
47. Repair rate limit override: the 2-repairs-per-day limit applies only to tactical adjustments. It does not apply to the hard stop emergency (Key Decision 44) or the rule-based emergency exit (Key Decision 45).

---

## BROKER SETUP REQUIREMENTS

- Zerodha account with F&O segment enabled
- Kite Connect API application registered at developers.kite.trade
- API key and API secret available from the Kite developer dashboard
- EC2 Elastic IP added to the IP whitelist in Kite API settings
- Basket orders enabled for multi-leg option trades
- Sufficient margin deposited for option writing (Zerodha SPAN + Exposure margin calculator)

### Access token refresh (critical — token expires at midnight IST every day):

Implemented in feed/token_manager.py. Runs as an APScheduler job at 08:00 IST daily.

```
Step 1: On first-ever run — trader completes manual browser login, pastes request_token
Step 2: At 08:00 IST daily — call kite.generate_session(request_token, api_secret)
Step 3: Write access_token to Redis key "zerodha:access_token"
Step 4: All modules read the token from Redis — never from .env directly
Step 5: If refresh fails at 08:00: send Telegram alert → halt trading for the day
Step 6: Manual fallback: trader sends /token <new_token> via Telegram bot command
```

---

## ENVIRONMENT VARIABLES (.env file — complete list)

```bash
# Zerodha
ZERODHA_API_KEY=your_api_key
ZERODHA_API_SECRET=your_api_secret
ZERODHA_ACCESS_TOKEN=generated_daily_by_token_manager
ZERODHA_REDIRECT_URL=https://127.0.0.1/

# LLM
ANTHROPIC_API_KEY=your_claude_key
OPENAI_API_KEY=your_openai_key
LLM_TIMEOUT_SECONDS=5
LLM_PRIMARY=claude
LLM_FALLBACK=gpt4o
LLM_CALL_TEMPERATURE=0
ANTHROPIC_MODEL=claude-sonnet-4-5-20251022
OPENAI_MODEL=gpt-4o-2024-11-20

# Database
POSTGRES_URL=postgresql+asyncpg://user:pass@localhost:5432/nifty_bot
REDIS_URL=redis://localhost:6379/0

# Alerts
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
EMAIL_SMTP_HOST=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_SMTP_USER=your@gmail.com
EMAIL_SMTP_PASS=your_app_password
EMAIL_RECIPIENT=your@gmail.com

# Trading config
CAPITAL_DEPLOYED=500000
WEEKLY_TARGET_PCT=0.01
MAX_DRAWDOWN_PCT=0.01
MAX_ADJUSTMENTS_PER_DAY=2
ADJUSTMENT_COOLDOWN_MINUTES=30
PAPER_TRADING_MODE=true
ENTRY_WINDOW_START=09:45
ENTRY_WINDOW_END=14:30
JOURNAL_CONTEXT_COUNT=5
HEARTBEAT_INTERVAL_MINUTES=30
GREEKS_SCAN_INTERVAL_SECONDS=300
NAKED_GREEKS_SCAN_INTERVAL_SECONDS=120

# Instruments
NIFTY_ENABLED=true
SENSEX_ENABLED=true
NIFTY_LOT_SIZE=65
SENSEX_LOT_SIZE=20
NIFTY_STRIKE_GAP=50
SENSEX_STRIKE_GAP=100
NIFTY_TICK_SIZE=0.05
SENSEX_TICK_SIZE=0.05
NIFTY_INSTRUMENT_TOKEN=256265
SENSEX_INSTRUMENT_TOKEN=265
NIFTY_EXPIRY_DAY=Tuesday
SENSEX_EXPIRY_DAY=Thursday

# VIX
VIX_INSTRUMENT_TOKEN=264969

# Risk limits
NAKED_MAX_POSITION_PCT=0.005
NAKED_MIN_CONFIDENCE=0.85
NAKED_MAX_VIX=18.0
NAKED_MAX_DELTA=0.15
NAKED_SL_MULTIPLIER=3.0
MWPL_THRESHOLD_PCT=0.95
CORRELATION_GUARD_PCT=0.5
NOTIONAL_LOSS_CAP_PCT=0.02

# Signal path selection
BACKTEST_PATH_SWITCH_THRESHOLD_PCT=0.15
LIVE_PATH_SWITCH_THRESHOLD_PCT=0.08

# Execution safety
MARGIN_BUFFER_PCT=0.10
MULTI_LEG_FILL_TIMEOUT_SECONDS=30
REPAIR_CLOSE_TIMEOUT_SECONDS=60
POSITION_ACTION_LOCK_TTL_SECONDS=10
DTE_CRITICAL_SCAN_INTERVAL_SECONDS=60
DTE_CRITICAL_HEARTBEAT_MINUTES=10
DTE_CRITICAL_AUTO_CLOSE_DELTA=0.40
ITM_THRESHOLD_MULTIPLIER=0.5
EMERGENCY_LOSS_MULTIPLIER=2.0
LLM_OUTAGE_EMERGENCY_MINUTES=5

# Strike selection
DELTA_TARGET_CALL=0.15
DELTA_TARGET_PUT=0.15

# IV crush
CRUSH_MAX_SIZE_MULTIPLIER=1.25
CRUSH_HOURS_AWAY_THRESHOLD=8

# Server
LOG_LEVEL=INFO
ENVIRONMENT=paper
LOG_DIR=/var/log/nifty_bot
SENTRY_DSN=your_sentry_dsn_or_leave_empty

# Kite v3 historical data
KITE_HISTORICAL_LOOKBACK_UNDERLYING_DAYS=730
KITE_HISTORICAL_LOOKBACK_OPTIONS_DAYS=180
KITE_HISTORICAL_INTERVAL_SIGNAL=5minute
KITE_HISTORICAL_INTERVAL_BACKTEST=day
KITE_API_RATE_LIMIT_PER_SEC=3
KITE_OPTIONS_STRIKES_EITHER_SIDE=10

# Backtesting
BACKTEST_DATE_FROM=2023-01-01
BACKTEST_DATE_TO=today
BACKTEST_SLIPPAGE_POINTS=1.5
BACKTEST_MIN_LIQUIDITY_OI=100

# Reporting
REPORT_OUTPUT_DIR=/var/reports/nifty_bot
REPORT_SEND_TELEGRAM=true
REPORT_EXPORT_CSV=true
REPORT_EXPORT_PDF=true
```

---

## ADDITIVE LAYER — KITE CONNECT v3 INTEGRATION + BACKTESTING + REPORTING

### Component status

| Component | Status |
|---|---|
| Kite v3 auth + session manager | NEW |
| Historical data ingestion (OHLCV + options) | NEW |
| Unified data store schema | NEW — extends existing PostgreSQL |
| Live feed continuity bridge | NEW — connects to existing candle_aggregator |
| Full-strategy backtesting engine | NEW — separate from existing backtest/ |
| Performance reporting module | NEW |
| backtest/engine.py (range-bound probability) | UNTOUCHED — still selects P1 vs P2 |
| feed/watchdog.py | UNTOUCHED |
| feed/candle_aggregator.py | MODIFIED — accepts ticks from kite/live_bridge.py |
| data/store.py | MODIFIED — schema extended with 7 new tables |
| All other existing modules | UNTOUCHED |

---

### Kite Connect v3 Authentication (kite/auth.py)

```
Step 1: kite.login_url() → redirect user to Zerodha login page
Step 2: User completes login → Zerodha redirects to ZERODHA_REDIRECT_URL with request_token
Step 3: kite.generate_session(request_token, api_secret)
        → returns { access_token, public_token, user_id, login_time }
Step 4: redis.set("zerodha:access_token", access_token)
        redis.set("zerodha:token_expiry", midnight_today_IST)
Step 5: All modules call redis.get("zerodha:access_token") to initialise kite client
        Never read from .env directly at runtime

Refresh schedule: APScheduler job at 08:00 IST daily (in token_manager.py)
Failure path: Telegram alert → trading halted for the day → manual /token command fallback
```

---

### Historical Data Ingestion (kite/historical_ingester.py)

API: `kite.historical_data(instrument_token, from_date, to_date, interval)`
Rate limit: 3 requests/second — enforce with asyncio.sleep(0.34) between calls

```
Nifty 50 underlying:
  token: 256265
  intervals: "5minute" (for signal engine) and "day" (for backtest)
  from_date: today - 730 days
  to_date: today

Nifty options (per strike, per expiry):
  tokens: resolved from kite.instruments("NFO") filtered by
    name="NIFTY", instrument_type in ["CE","PE"],
    expiry within 180 days, strike within ATM ± 10 strikes
  interval: "day"
  from_date: today - 180 days
  Estimated call count: ~6 expiries × 20 strikes × 2 types = 240 API calls

Sensex options (per strike, per expiry):
  tokens: resolved from kite.instruments("BFO") filtered by
    name="SENSEX", instrument_type in ["CE","PE"],
    expiry within 180 days, strike within ATM ± 10 strikes
  interval: "day"
  from_date: today - 180 days
  Estimated call count: ~6 expiries × 20 strikes × 2 types = 240 API calls

India VIX:
  token: 264969
  interval: "day"
  from_date: today - 730 days
```

---

### Unified Data Store Schema (PostgreSQL — new tables only, no existing tables modified)

```sql
-- Underlying OHLCV: historical (source='kite') and live (source='live') in one table
CREATE TABLE ohlcv_candles (
    id           BIGSERIAL PRIMARY KEY,
    instrument   VARCHAR(16)  NOT NULL,       -- 'NIFTY' or 'SENSEX'
    interval     VARCHAR(16)  NOT NULL,        -- '5minute' or 'day'
    ts           TIMESTAMPTZ  NOT NULL,
    open         NUMERIC(12,2),
    high         NUMERIC(12,2),
    low          NUMERIC(12,2),
    close        NUMERIC(12,2),
    volume       BIGINT,
    oi           BIGINT,
    source       VARCHAR(8)   DEFAULT 'kite',  -- 'kite' or 'live'
    UNIQUE (instrument, interval, ts)
);
CREATE INDEX idx_ohlcv_instrument_ts ON ohlcv_candles(instrument, interval, ts DESC);

-- Options chain: historical and live per strike per expiry
CREATE TABLE options_chain (
    id               BIGSERIAL PRIMARY KEY,
    instrument       VARCHAR(16)  NOT NULL,    -- 'NIFTY' or 'SENSEX'
    expiry_date      DATE         NOT NULL,
    strike           NUMERIC(10,2) NOT NULL,
    option_type      CHAR(2)      NOT NULL,    -- 'CE' or 'PE'
    ts               TIMESTAMPTZ  NOT NULL,
    open             NUMERIC(10,2),
    high             NUMERIC(10,2),
    low              NUMERIC(10,2),
    close            NUMERIC(10,2),
    volume           BIGINT,
    oi               BIGINT,
    oi_change        BIGINT,
    iv               NUMERIC(8,4),
    delta            NUMERIC(8,4),
    theta            NUMERIC(8,4),
    vega             NUMERIC(8,4),
    gamma            NUMERIC(8,6),
    underlying_close NUMERIC(12,2),
    lot_size         INTEGER      NOT NULL,    -- 65 for NIFTY, 20 for SENSEX
    source           VARCHAR(8)   DEFAULT 'kite',
    UNIQUE (instrument, expiry_date, strike, option_type, ts)
);
CREATE INDEX idx_options_chain_lookup
    ON options_chain(instrument, expiry_date, strike, option_type, ts DESC);

-- VIX historical
CREATE TABLE vix_history (
    ts         TIMESTAMPTZ PRIMARY KEY,
    vix_close  NUMERIC(8,4),
    source     VARCHAR(8) DEFAULT 'kite'
);

-- Backtest run audit trail
CREATE TABLE backtest_runs (
    id           BIGSERIAL PRIMARY KEY,
    run_id       UUID         NOT NULL UNIQUE,
    started_at   TIMESTAMPTZ  NOT NULL,
    completed_at TIMESTAMPTZ,
    date_from    DATE         NOT NULL,
    date_to      DATE         NOT NULL,
    strategies   TEXT[],
    total_trades INTEGER,
    status       VARCHAR(16)              -- 'running', 'complete', 'failed'
);

-- Individual simulated backtest trades
CREATE TABLE backtest_trades (
    id               BIGSERIAL PRIMARY KEY,
    run_id           UUID         REFERENCES backtest_runs(run_id),
    strategy         VARCHAR(64)  NOT NULL,
    instrument       VARCHAR(16)  NOT NULL,
    expiry_date      DATE         NOT NULL,
    entry_date       DATE         NOT NULL,
    exit_date        DATE,
    legs             JSONB        NOT NULL,
    lot_size         INTEGER      NOT NULL,
    lots             INTEGER      NOT NULL,
    net_premium_pts  NUMERIC(10,2),
    net_premium_rs   NUMERIC(12,2),         -- pts × lots × lot_size
    sl_pts           NUMERIC(10,2),
    target_pts       NUMERIC(10,2),
    exit_premium_pts NUMERIC(10,2),
    pnl_pts          NUMERIC(10,2),
    pnl_rs           NUMERIC(12,2),
    brokerage_rs     NUMERIC(10,2),
    net_pnl_rs       NUMERIC(12,2),         -- after all costs
    exit_reason      VARCHAR(32),           -- 'target', 'sl', 'expiry', 'manual'
    max_adverse_pts  NUMERIC(10,2),
    vix_at_entry     NUMERIC(8,4),
    iv_rank_at_entry NUMERIC(8,4),
    regime_at_entry  VARCHAR(16)
);

-- Per-strategy performance summary per run
CREATE TABLE backtest_performance (
    id                       BIGSERIAL PRIMARY KEY,
    run_id                   UUID         REFERENCES backtest_runs(run_id),
    strategy                 VARCHAR(64)  NOT NULL,
    instrument               VARCHAR(16)  NOT NULL,
    total_trades             INTEGER,
    winning_trades           INTEGER,
    losing_trades            INTEGER,
    win_rate_pct             NUMERIC(6,2),
    total_pnl_pts            NUMERIC(12,2),
    total_pnl_rs             NUMERIC(14,2),
    avg_pnl_per_trade_rs     NUMERIC(10,2),
    max_drawdown_rs          NUMERIC(12,2),
    max_drawdown_pct         NUMERIC(6,2),
    sharpe_ratio             NUMERIC(8,4),
    sortino_ratio            NUMERIC(8,4),
    avg_premium_captured_pct NUMERIC(6,2),
    expiry_worthless_pct     NUMERIC(6,2),
    UNIQUE(run_id, strategy, instrument)
);
```

---

### Data Flow: Kite API → Store → Live → Backtest → Report

```
PHASE 1 — INITIAL HISTORICAL LOAD (run once before first live session)
  kite/historical_ingester.py
    → kite.historical_data() for Nifty OHLCV (2 years, 5min + day intervals)
    → kite.historical_data() for Nifty options (6 months, day interval)
    → kite.historical_data() for Sensex options (6 months, day interval)
    → kite.historical_data() for VIX (2 years, day interval)
    → INSERT INTO ohlcv_candles (source='kite')
    → INSERT INTO options_chain (source='kite')
    → INSERT INTO vix_history (source='kite')

PHASE 2 — LIVE SYNC (runs continuously during trading hours)
  kite/live_bridge.py
    → KiteTicker WebSocket → tick stream
    → feed/candle_aggregator.py → completed 5-minute candles
    → INSERT INTO ohlcv_candles (source='live')
    → Gap detection: if last stored ts is > 5 minutes old at any point,
      backfill the gap using kite.historical_data() before resuming live feed

PHASE 3 — BACKTESTING (run on demand via CLI or scheduled weekly)
  backtest_engine/runner.py
    → SELECT * FROM ohlcv_candles WHERE interval='day' ORDER BY ts
    → SELECT * FROM options_chain WHERE expiry_date >= date_from ORDER BY ts
    → SELECT * FROM vix_history ORDER BY ts
    → expiry_calendar.py generates all Tuesday (Nifty) + Thursday (Sensex) expiry dates
    → strategy_simulator.py simulates all 29 strategies on each expiry cycle
    → cost_model.py deducts: ₹20/order + STT (0.05% sell-side) + exchange charges + GST
    → INSERT INTO backtest_trades (one row per simulated trade)
    → INSERT INTO backtest_performance (summary per strategy per run)

PHASE 4 — REPORTING (run on demand or scheduled weekly)
  reporting/report_builder.py
    → SELECT * FROM backtest_performance WHERE run_id = ?
    → reporting/metrics.py computes Sharpe, Sortino, max drawdown, win rate
    → reporting/report_exporter.py outputs CSV + PDF + Telegram summary message
```

---

### Backtesting Engine Design

**backtest_engine/runner.py — orchestrator pseudocode:**
```python
def run_backtest(date_from, date_to, strategies=ALL_29_STRATEGIES):
    run_id = uuid4()
    INSERT INTO backtest_runs(run_id, started_at, date_from, date_to, strategies, status='running')

    ohlcv   = load_ohlcv(date_from, date_to, interval='day')
    options = load_options_chain(date_from, date_to)
    vix     = load_vix(date_from, date_to)

    nifty_expiries  = expiry_calendar.get_tuesdays(date_from, date_to)   # lot_size=65
    sensex_expiries = expiry_calendar.get_thursdays(date_from, date_to)  # lot_size=20

    for strategy in strategies:
        for expiry_cycle in nifty_expiries + sensex_expiries:
            trade = strategy_simulator.simulate(strategy, expiry_cycle, ohlcv, options, vix)
            if trade:
                cost = cost_model.calculate(trade)
                INSERT INTO backtest_trades(run_id, **trade, **cost)

    metrics = compute_all_metrics(run_id)
    INSERT INTO backtest_performance(run_id, **metrics)
    UPDATE backtest_runs SET completed_at=now(), status='complete' WHERE run_id=run_id
```

**backtest_engine/strategy_simulator.py — simulation logic per expiry cycle:**
```
For each expiry cycle:
1. Determine entry signal: run signal paths on daily closes from T-4 to T-1
2. If conflict_checker passes → simulate entry at open price of day T-3
3. Select strikes: ATR × (VIX/14) × 0.5 as initial estimate, then delta-target at 0.15
4. Apply entry slippage: slippage_model.estimate(bid_ask_spread, lot_size)
5. Simulate position through each subsequent daily close until:
   a. SL breach: daily high/low exceeds SL level for short strategies
   b. Target hit: daily close shows sufficient premium decay
   c. Expiry: option expires at intrinsic value or zero
6. Calculate P&L:
   pnl_pts = entry_premium - exit_premium    (for short strategies)
   pnl_rs  = pnl_pts × lots × lot_size       (lot_size from instrument spec)
```

**backtest_engine/expiry_calendar.py:**
```python
def get_tuesdays(date_from, date_to):
    # Returns all Tuesdays in range that are NSE trading days
    # Adjusts for NSE holidays using the NSE holiday calendar
    # Returns List[ExpiryDate(date, instrument='NIFTY', lot_size=65)]

def get_thursdays(date_from, date_to):
    # Returns all Thursdays in range that are BSE trading days
    # Returns List[ExpiryDate(date, instrument='SENSEX', lot_size=20)]
```

**backtest_engine/cost_model.py — Zerodha F&O cost model:**
```
Per executed order:
  brokerage       = min(₹20, 0.03% × order_value)
  STT             = 0.05% × sell_side_premium   (options: STT on sell side only)
  exchange_charge = 0.05% × premium
  stamp_duty      = 0.003% × premium            (buy side only)
  GST             = 18% × (brokerage + exchange_charge)

Example — 2-leg short strangle (entry + exit = 4 total orders):
  total_cost_per_round_trip ≈ ₹200–400 depending on premium size
```

---

### Performance Report Structure

```
Strategy Name          : short_strangle
Instrument             : NIFTY (lot_size 65)
Test Period            : 2024-01-01 to 2024-12-31
Total Expiry Cycles    : 52
Trades Executed        : 38  (14 skipped — no signal or gate blocked)

Returns
  Total P&L (points)   : +2,840 pts
  Total P&L (rupees)   : +2,840 pts × avg_lots × 65 = ₹X
  Avg P&L per trade    : ₹X
  Best trade           : ₹X (date, VIX, regime)
  Worst trade          : −₹X (date, VIX, regime)

Risk
  Win rate             : 71.0%
  Max drawdown (₹)     : −₹X
  Max drawdown (%)     : −X%
  Sharpe ratio         : 1.42
  Sortino ratio        : 1.89

Premium capture
  Avg premium captured : 64% of max premium (target = 50%)
  Expired worthless    : 52% of trades
  SL triggered         : 18% of trades
  Manually exited      : 30% of trades

VIX distribution
  VIX < 13             : 22 trades  win rate 82%
  VIX 13–18            : 12 trades  win rate 67%
  VIX > 18             : 4 trades   win rate 50%
```

---

## WHERE WE LEFT OFF

**Completed:**
- Full architecture design (v7, 11 layers, 7 feedback loops)
- LLM prompt template (all call types: entry, repair, exit review)
- LLM comparison and selection (Claude Sonnet 4.5 primary, GPT-4o fallback)
- Build timeline and tech stack design
- Complete strategy universe (29 strategies, 8 categories, 8-factor scoring model)
- 9 complete prompt audits — all issues resolved in this version
- Kite Connect v3 integration layer (kite/ — 4 modules)
- Full-strategy backtesting engine (backtest_engine/ — 6 modules)
- Performance reporting module (reporting/ — 3 modules)
- Lot sizes corrected: Nifty=65, Sensex=20
- Expiries corrected: Nifty=Tuesday, Sensex=Thursday
- All JSON P&L examples verified with correct lot sizes
- Database schema extended with 7 new tables
- Pre-production architectural audit — all 21 findings resolved (Key Decisions 28–47)
- Prompt QA pass — all issues in this document resolved (v17)

**Next step: START BUILDING CODE**

---

## BUILD ORDER (follow this sequence exactly)

**Original system (steps 1–18):**
1.  config/settings.py — all settings loaded from .env via pydantic-settings
2.  feed/token_manager.py — Zerodha token refresh at 08:00 IST → Redis
3.  feed/watchdog.py + feed/candle_aggregator.py + feed/oi_accumulator.py
4.  data/store.py — versioned OHLCV + all 7 new tables via SQLAlchemy migrations
5.  signals/regime.py + signals/path1_indicators.py + signals/path2_price_action.py + signals/conflict_checker.py
6.  backtest/engine.py + backtest/selector.py — signal path range-bound probability scorer
7.  gates/calendar_gate.py + gates/time_gate.py + gates/expiry_gate.py
8.  options/chain_parser.py + options/greeks_engine.py + options/vix_strike_engine.py + options/instrument_router.py
9.  capital/weekly_tracker.py + capital/compounding.py
10. llm/prompt_builder.py + llm/claude_client.py + llm/output_validator.py
11. risk/position_sizer.py + risk/exposure_guard.py + risk/circuit_breaker.py
12. risk/broker_sl_manager.py
13. reconciliation/broker_reconciler.py
14. execution/adjustment_engine.py + execution/heartbeat_monitor.py + execution/order_executor.py + execution/fill_monitor.py
15. journal/trade_journal.py + journal/evaluator.py + journal/pattern_analyser.py
16. shadow/paper_mode.py
17. alerts/telegram_engine.py + alerts/email_engine.py
18. main.py — startup sequence: IST assertion → token refresh → broker reconciliation → full async event loop

**Kite v3 + backtest + reporting layer (steps 19–26):**
19. kite/auth.py + kite/instrument_registry.py
20. kite/historical_ingester.py
21. kite/live_bridge.py
22. backtest_engine/expiry_calendar.py
23. backtest_engine/options_pricer.py + backtest_engine/slippage_model.py + backtest_engine/cost_model.py
24. backtest_engine/strategy_simulator.py
25. backtest_engine/runner.py
26. reporting/metrics.py + reporting/report_builder.py + reporting/report_exporter.py

---

## HOW TO USE THIS PROMPT

Paste this entire document into a new Claude chat and say:
"I have the full architecture above. Let's start building. Begin with [module name]."

Claude will read the full context and begin writing that module immediately without
asking for re-explanation of anything already defined here.

---

*Document version: v17 FINAL*
*9 complete audits — all issues resolved*
*55 Python files: 42 core + 13 additive (kite / backtest_engine / reporting)*
*47 key design decisions (1–21 original · 22–27 Kite+backtest · 28–47 audit fixes)*
*Lot sizes: Nifty=65 · Sensex=20*
*Expiries: Nifty=Tuesday · Sensex=Thursday*
*Strategy universe: 29 unique strategies across 8 categories*
*Broker: Zerodha Kite API · Primary LLM: Claude Sonnet 4.5 · Fallback: GPT-4o*
