# ALM, Market & Liquidity Risk Engine (IRRBB · VaR/ES · LCR)

> **Verified result** — example balance sheet ($22,500 M rate-sensitive assets, $18,800 M liabilities; parallel shock +200 bp; seed 42):
> - **ΔNII (12 months): −$3.25 M MXN** · **ΔEVE: −$198.32 M (−5.36% of equity)** — no Basel III 15% Tier-1 outlier alert
> - **VaR 99%, 1 day** (portfolio $22,500 M): parametric **$572.17 M** · historical **$511.16 M** · Monte Carlo **$575.91 M**; Expected Shortfall 99% (parametric) **$654.66 M**
> - **LCR (Basel III): 143.12%** — HQLA $4,007.5 M vs 30-day net outflows $2,800 M; stressed survival horizon **42.9 days**; complies with the 100% minimum
> - **Kupiec POF backtest (250 days): 2 exceptions → Basel GREEN zone**, no rejection at 5%
> - **4 pytest tests passing**

**Author:** Wembley Emmanuel Ibarra Tepato ([github.com/Wembley003](https://github.com/Wembley003))
**Focus:** Balance Sheet Risk (ALM / IRRBB), Market Risk (VaR & Expected Shortfall), and Basel III / CNBV Liquidity Stress Testing. I work in balance-sheet risk at Bancomext (Banco Nacional de Comercio Exterior, S.N.C.), a Mexican development bank — this engine answers the daily questions of that job: what happens to margin and capital if rates move 200 bp, how much can the book lose in a day, and how many days can the bank survive a stressed outflow.

## The problem it solves

A bank's balance sheet reprices at different speeds: assets and liabilities mature and reset at different dates. If rates rise 200 bp, the margin earned over the next year changes, the economic value of equity moves, and the liquidity buffer is tested at the same time. This engine computes all three answers — IRRBB, market risk and liquidity — on one example balance sheet, with the methods a risk committee actually uses: repricing gaps, ΔNII and ΔEVE, VaR and Expected Shortfall by three methods, Kupiec backtesting with the Basel traffic light, and the Basel III LCR with haircuts and caps.

## Results (example run, seed 42)

### IRRBB — repricing gap, ΔNII and ΔEVE under a +200 bp parallel shock

| Bucket | RSA (MXN M) | RSL (MXN M) | Gap (MXN M) | ΔNII (MXN M) | ΔEVE (MXN M) |
|---|---|---|---|---|---|
| 0-3M (TIIE 28d / Vista) | 4,500 | 5,200 | −700 | −12.25 | −0.36 |
| 3-6M | 3,200 | 2,800 | 400 | 5.00 | −2.53 |
| 6-12M | 2,900 | 2,100 | 800 | 4.00 | −10.90 |
| 1-3Y (Cartera Comercial USD/MXN) | 6,800 | 4,900 | 1,900 | 0.00 | −76.92 |
| 3-5Y (Fomento / Largo Plazo) | 5,100 | 3,800 | 1,300 | 0.00 | −107.60 |
| **Total** | **22,500** | **18,800** | **3,700** | **−3.25** | **−198.32** |

ΔEVE is −5.36% of equity ($3,700 M), below the Basel III 15% Tier-1 outlier threshold: no alert. The short-term negative gap (−$700 M at 0-3M) drives the ΔNII loss; the long buckets drive the ΔEVE loss through duration.

### Market risk — VaR and Expected Shortfall, 99%, 1 day (portfolio $22,500 M)

| Method | VaR (MXN M) | Expected Shortfall (MXN M) |
|---|---|---|
| Parametric (variance-covariance) | 572.17 | 654.66 |
| Historical simulation | 511.16 | 539.17 |
| Monte Carlo (20,000 sims) | 575.91 | 659.21 |

Expected Shortfall exceeds VaR at the same confidence level in all three methods, as a coherent risk measure should. Backtesting (Kupiec POF, 250 days): 2 exceptions against 2.5 expected → **Basel GREEN zone**, no rejection at 5%.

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

## Reproducibility

```bash
pip install -r requirements.txt
pytest -v   # 4 tests, all passing
```

The figures in the Results section come from the engine run on the example balance sheet (seed 42) and from the test suite: `tests/test_alm_engine.py` checks the direction of ΔNII/ΔEVE, ES ≥ VaR, the Kupiec GREEN zone with 2 exceptions in 250 days, and LCR above 100% with the regulatory caps applied.

---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

Supporting material for **Asset-Liability Committee (ALCO)** reporting in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_ALM_Liquidez_Buckets.csv`**: Star-schema analytical table across repricing maturity buckets, duration gaps, ΔNII, ΔEVE (±200 bps), 99% VaR / Expected Shortfall, and Basel III Liquidity Coverage Ratio (LCR).
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_ALM_IRRBB_VaR_LCR.dax`**: DAX measures for net repricing gap, ΔNII / ΔEVE sensitivity, Expected Shortfall, and LCR compliance flags.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_ALM_Riesgo.json`**: Institutional color palette and typography for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_ALM_Liquidez_IRRBB.twb`**: Tableau workbook with the repricing ladder, IRRBB sensitivity, and liquidity stress worksheets defined.

## Limitations

- The balance sheet, the return series and the LCR inputs are an **example** (fixed seed 42), not a real bank's positions: the point is that the methods and the arithmetic are verifiable, not that the numbers belong to any institution.
- No PD/LGD model is estimated here: probabilities come as inputs, as they would from a credit model upstream.
- The engine is a batch calculation over a CSV-scale example, not a streaming pipeline or a cluster job.

## Author

Wembley Emmanuel Ibarra Tepato — November 2026. Balance Risk Specialist, Bancomext.

## License

MIT.

---

## Contact

Do you run a bank, SOFOM or fintech and need to measure balance-sheet, market or liquidity risk? I offer credit-risk diagnostics and Power BI dashboards for lenders: <wembleibarra@gmail.com> · [LinkedIn](https://www.linkedin.com/in/wembley-ibarra) · [github.com/Wembley003](https://github.com/Wembley003)
