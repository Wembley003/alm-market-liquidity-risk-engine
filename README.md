# ALM, Market & Liquidity Risk Engine (IRRBB · VaR/ES · LCR)

> **Verified result — REAL market data** (example balance sheet: $22,500 M rate-sensitive assets, $18,800 M liabilities; parallel shock +200 bp):
> - **ΔNII (12 months): −$3.25 M MXN** · **ΔEVE: −$206.35 M (−5.58% of equity)** — no Basel III 15% Tier-1 outlier alert
> - **VaR 99%, 1 day** (portfolio $22,500 M): parametric **$550.60 M** · historical **$560.20 M** · Monte Carlo **$553.40 M**; Expected Shortfall 99% (parametric) **$632.40 M**
> - **LCR (Basel III): 143.12%** — HQLA $4,007.5 M vs 30-day net outflows $2,800 M; stressed survival horizon **42.9 days**; complies with the 100% minimum
> - **Kupiec POF backtest (250 days, real P&L): 3 exceptions → Basel GREEN zone**, no rejection at 5%
> - **10 pytest tests passing** (4 method unit tests + 6 real-data tests)

**Author:** Wembley Emmanuel Ibarra Tepato ([github.com/Wembley003](https://github.com/Wembley003))
**Focus:** Balance Sheet Risk (ALM / IRRBB), Market Risk (VaR & Expected Shortfall), and Basel III / CNBV Liquidity Stress Testing. I work in balance-sheet risk at Bancomext (Banco Nacional de Comercio Exterior, S.N.C.), a Mexican development bank — this engine answers the daily questions of that job: what happens to margin and capital if rates move 200 bp, how much can the book lose in a day, and how many days can the bank survive a stressed outflow.

## Real data — what changed

The market inputs are now real, public data (downloaded 2026-12-04; full provenance in [`data/DATA_SOURCES.md`](data/DATA_SOURCES.md)). The balance-sheet *positions* are still an example — no public feed publishes a bank's own book — and the README says so wherever it matters.

| Market input | Before (synthetic) | Now (real) |
|---|---|---|
| Discount rate | 10.50% (round number) | **CETES 28d, 6.20%** — Banxico primary auction, 1 Dec 2026, SIE series SF43936, confirmed on Banxico's own EIS page |
| CETES curve | — | **28d 6.20% · 91d 6.48% · 182d 6.65% · 364d 6.88%** (auction 1 Dec 2026; 364d from 26 Nov) + Bonos 3y 8.00%; TIIE 28d 6.5147% (fixing 4 Dec 2026) |
| Return series (VaR) | 250 draws from N(0.0003, 0.0115), seed 42 | **250 daily log returns of the IPC (^MXX, BMV)**, 2025-12-03 → 2026-12-02; mean +0.0487%/day, sd 1.0728%/day |
| CETES 28d history | — | **157 weekly observations**, 2023-12-07 → 2026-12-03 (SIE SF43936), cross-checked against FRED INTGSTMXM193N (monthly T-bill yields, IMF) |

### Results, before vs after

| Figure | Synthetic (Nov 2026) | Real data (Dec 2026) | Why it moved |
|---|---|---|---|
| ΔNII (+200 bp) | −$3.25 M | **−$3.25 M** | Unchanged: a gap model is blind to the level of rates — it only sees gaps and the shock |
| ΔEVE (+200 bp) | −$198.32 M (−5.36%) | **−$206.35 M (−5.58%)** | Lower discount rate (6.20% vs 10.50%) makes every duration longer, so the same shock costs ~$8 M more |
| VaR 99% parametric | $572.17 M | **$550.60 M** | Real IPC volatility (1.0728%/day) is lower than the assumed 1.15% |
| VaR 99% historical | $511.16 M | **$560.20 M** | Real tails are fatter than the bell curve: history now bites harder than the normal model |
| VaR 99% Monte Carlo | $575.91 M | **$553.40 M** | Same method, real μ/σ instead of assumed ones |
| Kupiec POF | 2 exceptions | **3 exceptions** (vs 2.5 expected) | Real P&L vs real VaR — GREEN either way, no rejection at 5% |
| LCR | 143.12% | **143.12%** | Unchanged: HQLA and outflows are positions, not market prices — no market feed moves this number |

### What could NOT be fetched without registration (blocked, documented)

- **Banxico SIE-API** (`SieAPIRest/service/v1/series/...`): the only bulk route to the full CETES curve — it requires a token. No token was created or used. Unblock: free registration (email only) at `banxico.org.mx/SieAPIRest/service/v1/token`; the series are SF43936 / SF43939 / SF43942 / SF43945. Until then, the curve snapshot comes from Banxico's public EIS page (latest values only) and the weekly history from the SIE-sourced table.
- **Banxico SIE web UI**: rejects direct GET/POST with HTTP 400 (needs a browser session).
- **Banxico DgieWS SOAP** (the old no-token service): retired, HTTP 404.
- **Stooq** (IPC download): now behind a JavaScript proof-of-work challenge; Yahoo Finance was used instead for the same IPC series.
- **FRED**: carries no CETES auction curve — its closest series (INTGSTMXM193N, monthly T-bill yields, through Sep 2026) is used only as a cross-check of the level.

## The problem it solves

A bank's balance sheet reprices at different speeds: assets and liabilities mature and reset at different dates. If rates rise 200 bp, the margin earned over the next year changes, the economic value of equity moves, and the liquidity buffer is tested at the same time. This engine computes all three answers — IRRBB, market risk and liquidity — on one example balance sheet, with the methods a risk committee actually uses: repricing gaps, ΔNII and ΔEVE, VaR and Expected Shortfall by three methods, Kupiec backtesting with the Basel traffic light, and the Basel III LCR with haircuts and caps.

## Results (real-data run)

### IRRBB — repricing gap, ΔNII and ΔEVE under a +200 bp parallel shock

| Bucket | RSA (MXN M) | RSL (MXN M) | Gap (MXN M) | ΔNII (MXN M) | ΔEVE (MXN M) |
|---|---|---|---|---|---|
| 0-3M (TIIE 28d / Vista) | 4,500 | 5,200 | −700 | −12.25 | −0.38 |
| 3-6M | 3,200 | 2,800 | 400 | 5.00 | −2.64 |
| 6-12M | 2,900 | 2,100 | 800 | 4.00 | −11.34 |
| 1-3Y (Cartera Comercial USD/MXN) | 6,800 | 4,900 | 1,900 | 0.00 | −80.04 |
| 3-5Y (Fomento / Largo Plazo) | 5,100 | 3,800 | 1,300 | 0.00 | −111.96 |
| **Total** | **22,500** | **18,800** | **3,700** | **−3.25** | **−206.35** |

ΔEVE is −5.58% of equity ($3,700 M), below the Basel III 15% Tier-1 outlier threshold: no alert. The short-term negative gap (−$700 M at 0-3M) drives the ΔNII loss; the long buckets drive the ΔEVE loss through duration. Discount rate: real CETES 28d, 6.20%.

### Market risk — VaR and Expected Shortfall, 99%, 1 day (portfolio $22,500 M)

| Method | VaR (MXN M) | Expected Shortfall (MXN M) |
|---|---|---|
| Parametric (variance-covariance) | 550.60 | 632.40 |
| Historical simulation | 560.20 | 660.42 |
| Monte Carlo (20,000 sims, seed 42) | 553.40 | 636.14 |

Expected Shortfall exceeds VaR at the same confidence level in all three methods, as a coherent risk measure should. Note the real-data signature: historical VaR now sits *above* parametric VaR, because the IPC's realized tails are fatter than the normal curve assumes. Backtesting (Kupiec POF, 250 days, real P&L): 3 exceptions against 2.5 expected (LR 0.0949, p 0.7580) → **Basel GREEN zone**, no rejection at 5%.

### Liquidity — LCR (Basel III)

| Item | Value |
|---|---|
| HQLA Level 1 | $3,200.0 M |
| HQLA Level 2A (after 15% haircut and 40% cap) | $807.5 M |
| Total HQLA | $4,007.5 M |
| Gross stressed outflows (30d) | $3,600.0 M |
| Net cash outflows (30d, inflows capped at 75%) | $2,800.0 M |
| **LCR** | **143.12%** (minimum 100%: complies) |
| Stressed survival horizon | 42.9 days |

## What the engine does

1. **Interest Rate Risk in the Banking Book (IRRBB / ALM):**
   - Repricing gap analysis across maturity buckets (`0-3M`, `3-6M`, `6-12M`, `1-3Y`, `3-5Y`).
   - Net Interest Income sensitivity (ΔNII) over a 12-month horizon under parallel rate shocks (±200 bps in TIIE / SOFR).
   - Economic Value of Equity sensitivity (ΔEVE) using modified duration and the Basel III 15% Tier-1 outlier alert.
2. **Market & FX Risk (VaR vs. Expected Shortfall / CVaR):**
   - Simultaneous estimation of 99% 1-day Value at Risk and Expected Shortfall across **Parametric (Variance-Covariance)**, **Historical Simulation**, and **Monte Carlo** methods.
3. **Regulatory Model Validation (Kupiec POF Backtesting):**
   - Likelihood Ratio test (LR_POF ~ χ²₁) for exception frequency validation and automatic classification into the **Basel Traffic Light Zones** (*Green, Yellow, Red*).
4. **Liquidity Risk (Basel III LCR & Survival Horizon):**
   - High-Quality Liquid Assets (HQLA) calculation with Level 2A haircuts (15%) and concentration caps (40%), plus 75% inflow caps and stressed survival days.

## Data layout (Bronze → Silver → Gold)

```
data/
├── DATA_SOURCES.md                  # provenance: URLs, series, rows, download date, blocked routes
├── bronze/                          # raw, exactly as published
│   ├── cetes_curva_subasta_2026-12-01.csv   # Banxico auction curve (8 rows)
│   ├── cetes_28d_weekly_history.csv         # CETES 28d weekly, 157 rows
│   ├── ipc_daily_closes.csv                 # IPC closes, 733 rows
│   └── fred_tbill_yield_mxm_monthly.csv     # FRED cross-check, 480 rows
├── silver/
│   └── ipc_daily_log_returns.csv    # 250 daily log returns (engine input)
└── gold/
    └── alm_results_real_data.json   # engine output on the real inputs
```

## Reproducibility

```bash
pip install -r requirements.txt
python -m src.alm_engine   # prints the full real-data run as JSON
pytest -v                  # 10 tests, all passing
```

The figures in the Results section come from the engine run on the real market data above and from the test suite: `tests/test_alm_engine.py` checks the direction of ΔNII/ΔEVE, ES ≥ VaR, the Kupiec GREEN zone with 3 real exceptions in 250 days, LCR above 100% with the regulatory caps applied, and the real-data figures themselves (CETES curve values, IPC window, ΔEVE −206.35, VaR 550.60/560.20/553.40).

---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

Supporting material for **Asset-Liability Committee (ALCO)** reporting in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_ALM_Liquidez_Buckets.csv`**: Star-schema analytical table across repricing maturity buckets, duration gaps, ΔNII, ΔEVE (±200 bps), 99% VaR / Expected Shortfall, and Basel III Liquidity Coverage Ratio (LCR).
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_ALM_IRRBB_VaR_LCR.dax`**: DAX measures for net repricing gap, ΔNII / ΔEVE sensitivity, Expected Shortfall, and LCR compliance flags.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_ALM_Riesgo.json`**: Institutional color palette and typography for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_ALM_Liquidez_IRRBB.twb`**: Tableau workbook with the repricing ladder, IRRBB sensitivity, and liquidity stress worksheets defined.

Note: the BI module is a separate illustrative dataset (cutoff 2026-09-30, its own buckets and LCR 123.40%) — it was not regenerated in this migration, which covers the engine and its market inputs.

## Limitations

- The balance sheet, its buckets and durations, and the LCR inputs are an **example**, not a real bank's positions: the point is that the methods and the arithmetic are verifiable, not that the positions belong to any institution. The *market* inputs — the CETES curve, the TIIE fixing and the IPC returns — are real and sourced in `data/DATA_SOURCES.md`.
- The VaR return series is the IPC (Mexican equity market) as the market-risk factor for the example portfolio: a proxy, stated as such, not a claim that the portfolio holds equities.
- No PD/LGD model is estimated here: probabilities come as inputs, as they would from a credit model upstream.
- The engine is a batch calculation over CSV-scale data, not a streaming pipeline or a cluster job.

## Author

Wembley Emmanuel Ibarra Tepato — December 2026. Balance Risk Specialist, Bancomext.

## License

MIT.

---

## Contact

Do you run a bank, SOFOM or fintech and need to measure balance-sheet, market or liquidity risk? I offer credit-risk diagnostics and Power BI dashboards for lenders: <wembleibarra@gmail.com> · [LinkedIn](https://www.linkedin.com/in/wembley-ibarra) · [github.com/Wembley003](https://github.com/Wembley003)
