# 50 High-Alpha Grok Trading Prompts

Copy-paste directly into **Grok (grok.com)**, **Grok 4.7 API**, or **Grok 4.20 Multi-Agent**. Replace `[TICKER]`, `[SECTOR]`, or `[URL]` with your target.

---

## I. Real-Time X Alpha Mining (`x_search`)

1. **Breaking Catalyst Triage:**
   > Search X posts from the last 4 hours for `$[TICKER]`. Separate primary verified catalysts (official announcements, filings, live on-chain tx hashes, reputable news wires) from recycled threads and engagement bait. Output: (1) Verified facts with links, (2) Estimated % already priced in, (3) Directional bias + invalidation.

2. **Signal-to-Shill Ratio Audit:**
   > Analyze the last 24h of X discussion on `$[TICKER]`. Estimate what fraction of engagement comes from builders, researchers, and established traders vs giveaway bots, reply-guys, and paid KOL shills. If shill ratio > 60%, flag as exit-liquidity risk.

3. **CT Narrative Velocity Scanner:**
   > Compare X mention velocity over the last 48h vs the prior 7 days across: AI Agents, Perp DEXs, RWA, High-Speed L1s, DePIN, and Memes. Rank from earliest organic `IGNITION` to late `CROWDED_TOP`. Identify the single strongest liquid leader in each top-2 sector.

4. **Silent Smart-Money Divergence:**
   > Find liquid crypto assets (>$50M daily volume) where institutional research accounts and on-chain trackers are quietly posting constructive data on X over the last 72h, while mainstream retail CT timelines are silent or bearish.

5. **Rumor Verification & Debunk:**
   > A rumor about `[EVENT/TICKER]` is circulating on X. Trace it back to the earliest originating post, verify against primary sources via web search, and assign a calibrated authenticity probability (0–100%).

6. **Macro Headline Shock Parser:**
   > Summarize the immediate market-moving takeaway from the latest `[CPI / FOMC / NFP / Earnings]` release using live X wires (`@DeItaone`, `@FirstSquawk`, `@NickTimiraos`). Compare actual vs consensus, identify the single biggest surprise component, and state how rates, DXY, QQQ, and BTC typically reprice over the next 4 hours.

7. **Developer & GitHub Momentum Check:**
   > Search X and the web for shipping updates, mainnet upgrades, fee-switch proposals, or major partnerships for `[PROTOCOL]` over the last 14 days. Separate actual shipped code from vague roadmap hype.

---

## II. Whale & On-Chain Forensics

8. **Exchange Flow Context Check:**
   > Whale trackers on X just flagged a large transfer of `$[TICKER]` to/from `[EXCHANGE]`. Verify via X and web search whether this is an internal custodian wallet migration, ETF settlement flow, VC unlock deposit, or discretionary whale accumulation/distribution.

9. **Upcoming Token Unlock Vulnerability:**
   > Check the next 30 days of token unlocks for `$[TICKER]`. Calculate unlock size as % of circulating supply AND as multiple of average daily spot volume. Check X for whether VC/team wallets have already started moving tokens on-chain.

10. **Protocol Exploit Emergency Triage:**
    > Search X security researchers (`@PeckShieldAlert`, `@CertiKAlert`, `@zachxbt`, `@lookonchain`) for any exploit, pause, or abnormal drain affecting `[PROTOCOL]` in the last 6 hours. Report confirmed dollar loss, whether mint/bridge is paused, and spillover risk to correlated tokens.

11. **Stablecoin & ETF Flow Pulse:**
    > Pull the latest 5-day BTC/ETH/SOL spot ETF net flow figures and stablecoin mint/burn updates discussed on X and financial news. Are net spot flows accelerating, stalling, or reversing relative to price?

12. **Treasury & Buyback Cashflow Audit:**
    > Gather the latest 30-day protocol revenue, fee burn, and token buyback numbers for `[PROTOCOL]` from X dashboards and web sources. Compute annualized P/F (Price-to-Fees) and compare against its top 3 competitors.

13. **Copy-Trade Wallet Trap Filter:**
    > Evaluate the public track record of `[WALLET/TRADER]` trending on X right now. Are followers consistently buying after a >5% pump into thin liquidity, or does this wallet hold multi-day swing winners?

14. **DeFi Yield & Depeg Tail-Risk Scan:**
    > Audit `[STABLECOIN / YIELD PROTOCOL]` for tail risks discussed by risk curators (Gauntlet, Chaos Labs, Steakhouse) on X over the past 30 days: collateral concentration, recursive leverage loops, redemption queue delays, or oracle vulnerabilities.

---

## III. Crypto Perps, Funding & Squeeze Hunting

15. **Funding × CT Sentiment Squeeze Check:**
    > `$[TICKER]` currently trades at `$[PRICE]` with 8h funding `[FUNDING]` and 24h change `[CHG]`. Search X for current trader positioning and sentiment. Are shorts trapped below resistance, or are late longs over-leveraged into supply?

16. **Liquidation Cascade Survival Test:**
    > `$[TICKER]` just dumped `[X]%` in 2 hours. Search X and news immediately: is this a pure derivatives leverage flush (no fundamental impairment) or a genuine fundamental shock? Only if pure leverage flush, map key bounce invalidation levels.

17. **Perp Basis & Carry Health:**
    > Compare perp funding rates, CME futures basis, and retail euphoria on X for BTC and ETH today. Is the current funding level sustainable spot-led demand or unsustainable leverage excess?

18. **Altcoin Relative Strength Matrix:**
    > During today's BTC pullback, scan X derivatives commentary and spot leadership to identify the top 5 liquid altcoins holding highest relative strength (shallowest drawdown + rising BTC-pair structure) that typically lead the rebound.

19. **Crowded Trade Consensus Stress-Test:**
    > What is the single most crowded consensus trade on Crypto Twitter right now? Present the exact positioning evidence on X, the mechanism by which it violently unwinds, and the cleanest asymmetric hedge.

20. **Weekend Liquidity Trap Warning:**
    > It is Friday evening UTC before CME futures close. Summarize key open macro/crypto catalysts scheduled over the weekend and assess whether current `$[TICKER]` positioning is primed for a Sunday-night stop-hunt.

21. **Chart Liquidity-Map Extraction (Multimodal):**
    > Search recent X posts with chart images (`filter:images`) for `$[TICKER]`. Identify the exact price levels where the majority of retail chartists are placing breakout triggers and stop-losses. Map where a stop-sweep liquidity grab is most likely to occur.

---

## IV. Polymarket & Prediction Market Edge

22. **Bayesian Posterior Estimator:**
    > Polymarket currently prices `[MARKET QUESTION]` at `[YES_PRICE]` YES. Using `x_search`, `web_search`, and `code_execution`, start from an explicit historical base rate, list every piece of fresh evidence with likelihood ratios, compute a calibrated posterior YES probability, and output quarter-Kelly stake size if `|edge| >= 6%`.

23. **Resolution Fine-Print Forensic Audit:**
    > Read the exact resolution criteria for `[POLYMARKET URL/TEXT]`. Hunt for edge cases, timezone cutoffs, official-source loopholes, or historical UMA dispute precedents that could cause this market to resolve opposite to casual trader expectations.

24. **Cross-Market Probability Arbitrage:**
    > Check related prediction markets on `[TOPIC]` across Polymarket and Kalshi. Use Python (`code_execution`) to verify whether mutually exclusive brackets sum to < 0.97 or > 1.04 after spread, or whether conditional probabilities violate Bayes' theorem.

25. **Event-Catalyst Calendar Sniper:**
    > List every scheduled binary catalyst over the next 7 days (court rulings, SEC deadlines, FOMC speakers, macro releases, major product launches) that has active liquid Polymarket markets (> $250k liquidity), and flag where X chatter suggests market odds are lagging.

26. **Near-Certainty Bond Tail-Risk Sentinel:**
    > I am considering buying `[MARKET]` at 95¢ YES resolving in `[N]` days. Play ruthless devil's advocate: search X and web for every conceivable legal, technical, or procedural way this resolves NO or gets delayed.

27. **Calibration Post-Mortem:**
    > Here are my last 20 prediction market forecasts and outcomes: `[PASTE TABLE]`. Use `code_execution` to compute my Brier score, calibration curve by bucket, and identify whether I am systematically overconfident on breaking X news.

---

## V. Multi-Agent Debate & Equities / Macro

28. **Full 4-Agent Committee Debate (Grok 4.20):**
    > Convene Harper (X/Web Researcher), Benjamin (Quant), Lucas (Contrarian Bear), and Captain (PM) to evaluate `[LONG/SHORT] $[TICKER]` at `$[PRICE]`. Require Lucas to spend at least 40% of the analysis attacking the thesis. Output strict JSON with entry, SL, TP, win probability, and GO/NO-GO.

29. **Post-Earnings Guidance Nuance Parser:**
    > Search X analyst reactions and earnings call transcripts for `$[EQUITY]` reported today. Ignore headline EPS noise — focus strictly on forward gross margin, capex/demand inflection, and institutional desk tone. Score PEAD drift potential from -2 to +2.

30. **Unusual Options Flow Disambiguator:**
    > Unusual options scanners on X just flagged `[CONTRACT DETAILS]` on `$[EQUITY]`. Cross-check news, upcoming catalysts, short interest, and IV rank to assess whether this is directional informed buying, earnings vol straddle leg, or hedge against stock.

31. **Cross-Asset Macro Regime Dashboard:**
    > Pull current market consensus on US 10Y yields, DXY, HY credit spreads, gold, and BTC from X macro desks and web data. Classify today's regime (`Risk-On Expansion`, `Inflation Shock`, `Growth Scare`, `Liquidity Crunch`) and recommend portfolio gross exposure cap (20%–60%).

32. **Sector Pair-Trade Generator:**
    > Identify one high-conviction market-neutral pair trade (Long strongest structural winner / Short weakest laggard) within `[AI INFRA / L1s / PERP DEXS / SEMIS]`. Include fundamental catalyst spread, correlation risk, and exact stop ratio.

33. **Black-Swan Hedging Menu:**
    > Given my current portfolio `[LIST POSITIONS]`, identify the top 2 correlated tail risks that could wipe out >15% in 48 hours and propose the cheapest convex hedge (OTM puts, inverse perp pair, or cash trigger).

---

## VI. Quantitative Strategy Design & Backtest Roasting

34. **Convert Discretionary Edge into Strict Rules:**
    > Turn this discretionary trading idea into an unambiguous algorithmic spec with zero subjective parameters: `[DESCRIBE IDEA]`. Define exact entry formula, `lag=1` execution bar, position sizing, stop-loss, time-stop, and transaction cost assumptions.

35. **Brutal Backtest Roast (Anti-Slop Audit):**
    > Audit this Python backtest script ruthlessly for all 12 quant failure modes: lookahead bias, survivorship bias, missing fees/slippage/funding, X-search hindsight contamination, parameter overfitting, and regime dependence. Point to exact line numbers: `[PASTE CODE]`.

36. **Walk-Forward Robustness Spec:**
    > Design a purged walk-forward validation harness for `[STRATEGY]` with 6-month training / 2-month out-of-sample rolling windows, parameter stability heatmap (±20% perturbations), and Deflated Sharpe Ratio check.

37. **Transaction Cost Sensitivity Calculator:**
    > Using `code_execution`, model how `[STRATEGY]`'s annual net Sharpe degrades across 5, 10, 20, and 35 bps round-trip execution costs given annual turnover of `[X]`x. Find the exact breakeven cost ceiling.

38. **Regime Decomposition Analysis:**
    > Split this trade log `[PASTE CSV/SUMMARY]` into bull trend, bear trend, and high-vol chop regimes. Tell me which single regime is responsible for >70% of drawdowns and propose a clean 1-parameter filter to avoid it without curve-fitting.

39. **Alpha Decay & Horizon Optimizer:**
    > For an X-catalyst signal on `$[TICKER]`, write Python code to measure cumulative abnormal return at +15m, +1h, +4h, +12h, +24h, and +72h after trigger so I stop holding trades past their alpha half-life.

40. **Cointegration & Pairs Screening Script:**
    > Write a clean, zero-lookahead Python script using Engle-Granger cointegration + rolling Hurst exponent (<0.45) to screen 15 crypto perp pairs and filter out broken/trending spreads before mean-reversion entry.

41. **Vectorized Volatility Targeting Module:**
    > Write a drop-in Python function that scales any strategy's daily target weights to maintain a constant 25% annualized portfolio volatility with a 1.5x leverage cap and 5% minimum rebalance deadband to minimize fee churn.

42. **Execution Slippage Estimator:**
    > Given orderbook depth `$[DEPTH_2PCT]` and my target order size `$[SIZE]`, model TWAP vs passive limit-chase execution to estimate realistic market impact and optimal slice duration.

---

## VII. Risk Management, Sizing & Post-Trade Psychology

43. **Quarter-Kelly & Risk-of-Ruin Stress Test:**
    > My strategy has win rate `[W]%`, avg win `[AVG_W]R`, avg loss `1R`. Using `code_execution`, run a 10,000-path Monte Carlo simulation (including 2x fat-tail losing streaks) to report 95th-percentile max drawdown and optimal safe risk-per-trade %.

44. **Portfolio Correlation Shock Test:**
    > Here are my open positions: `[LIST]`. Estimate their crisis-regime correlation matrix (when BTC drops -8% in a day). What is my *true* single-factor beta exposure, and which position should I trim first?

45. **Pre-Trade Devil's Advocate Gate:**
    > I am about to enter `[SIDE] $[TICKER]` at `$[ENTRY]`, stop `$[SL]`, target `$[TP]`, size `[SIZE]%`. Give me the 5 sharpest reasons this trade hits my stop-loss within 24 hours. Be brutal, not polite.

46. **Live-Bot Production Readiness Audit:**
    > Audit my trading bot deployment plan for operational failure modes: API rate limits, websocket disconnects, partial fills, orphaned stop-loss orders, duplicate retry orders, clock drift, and runaway LLM API spend loops.

47. **xAI API Cost Optimizer:**
    > Audit my Grok bot polling loop (`[FREQUENCY]`, `[MODEL]`, `[TOOLS]`). Calculate monthly token + `x_search` tool bill and redesign it as a two-tier cascade (`grok-4.3` cheap scanner -> `grok-4.7` / `grok-4.20-multi-agent` escalation + prompt caching) to slash costs by >75%.

48. **Post-Trade Journal Pattern Extractor:**
    > Analyze these 30 closed trades `[PASTE JOURNAL]`. Group by setup type, holding period, time of day, and whether I broke my rules. Tell me the ONE behavioral leak costing me the most money right now.

49. **Drawdown Recovery Protocol:**
    > My account is down `[X]%` from peak equity over the last 10 days. Design a strict mechanical de-risking & re-scaling ladder (e.g., cut risk-per-trade in half until 50% of drawdown is recovered) so I cannot tilt-blow the account.

50. **Weekly Quant Desk Review:**
    > Act as my Chief Risk Officer. Review this week's live paper PnL, Sharpe, hit rate, max adverse excursion (MAE), and API cost `[PASTE SUMMARY]`. Decide which bot gets more capital, which gets throttled, and which gets killed.
