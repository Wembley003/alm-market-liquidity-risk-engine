# Data sources — real market data (downloaded 2026-12-04)

All market inputs to this engine are real, public data. Nothing in `data/` is
simulated. The balance-sheet *positions* (buckets, HQLA, outflows) are still an
example — no public feed publishes a bank's own book — and the README says so.

## Bronze (raw, as downloaded)

| File | Source | Series / symbol | Rows | Downloaded |
|---|---|---|---|---|
| `bronze/cetes_curva_subasta_2026-12-01.csv` | Banco de México, subasta primaria de valores gubernamentales — **fetched directly from Banxico's own EIS page** (`banxico.org.mx/tipcamb/llenarTasasInteresAction.do`, HTTP 200, 2026-12-04): "Government securities auction's latest results, 12/01/2026". SIE series SF43936, SF43939, SF43942, SF43945; TIIE 28d SF60648 (fixing 4 Dec 2026, same page); tasa objetivo SF61745 | CETES 28/91/182/364/728 d, Bonos 3y, TIIE 28d, tasa objetivo | 8 | 2026-12-04 |
| `bronze/cetes_28d_weekly_history.csv` | Same Banxico SIE series SF43936 (CETES 28 d, subasta semanal), weekly history embedded in the SIE-sourced table at columnadigital.com/datos/cetes-hoy | CETES 28 d, % anual | 157 (2023-12-07 → 2026-12-03) | 2026-12-04 |
| `bronze/fred_tbill_yield_mxm_monthly.csv` | FRED (St. Louis Fed), series INTGSTMXM193N, "Government Securities: Treasury Bills Yields, Percent per Annum for Mexico" (source: IMF), `fred.stlouisfed.org/graph/fredgraph.csv?id=INTGSTMXM193N` — independent monthly cross-check of the CETES 28 d level (Jul 2026 6.23%, Aug 6.21%, Sep 6.29%, vs weekly CETES 28 d 6.13–6.49% in the same months) | T-bill yield, % p.a., monthly | 480 (1986-10 → 2026-09) | 2026-12-04 |
| `bronze/ipc_daily_closes.csv` | Yahoo Finance chart API, `^MXX` (Índice de Precios y Cotizaciones, Bolsa Mexicana de Valores), `query1.finance.yahoo.com/v8/finance/chart/%5EMXX` | IPC daily close, MXN | 733 (2024-01-02 → 2026-12-02) | 2026-12-04 |

Cross-checks on the CETES curve (all agree, all cite Banxico SIE):
Excélsior (3 dic 2026), Imagen Radio, Milenio, MercadosMexico, cetes.app,
asesorlandero.com.mx — subasta 1 dic 2026: 28 d 6.20%, 91 d 6.48%,
182 d 6.65%, 364 d 6.88% (subasta 26 nov), 728 d 7.77%. TIIE 28 d 6.5147%
is the 4 Dec 2026 fixing published on Banxico's own EIS page.

## Silver (cleaned, reproducible)

| File | Transformation | Rows |
|---|---|---|
| `silver/ipc_daily_log_returns.csv` | Last 251 closes → 250 daily log returns, `ln(C_t / C_{t-1})`, window 2025-12-03 → 2026-12-02. Mean +0.0487%/day, sd 1.0728%/day, min −3.09%, max +3.60%. | 250 |

## Gold (engine output on the real inputs)

| File | Content |
|---|---|
| `gold/alm_results_real_data.json` | ΔNII, ΔEVE, VaR/ES (3 methods), Kupiec POF, LCR — computed by an independent verification script using the same textbook formulas as the engine (it reproduces the old synthetic figures exactly: ΔNII −3.25, ΔEVE −198.32, LCR 143.12%). `python -m src.alm_engine` regenerates the identical JSON from the files above. |

## What is real and what is still an example

- **Real:** the discount rate (CETES 28 d, 6.20% — the short-end anchor of the
  curve, replacing the synthetic 10.50%), the return series (250 real IPC daily
  log returns, replacing `N(0.0003, 0.0115)` draws), and therefore VaR/ES and
  the Kupiec backtest (real P&L vs real VaR: 3 exceptions in 250 days).
- **Still an example:** the balance-sheet positions — RSA/RSL per bucket,
  effective durations, HQLA and stressed outflows. No public source publishes
  a specific bank's book at bucket granularity, so these stay labelled as an
  example. Consequence, stated plainly: ΔNII (−$3.25 M) does not move with the
  rate level in a gap model — it depends on gaps and the shock only — and the
  LCR (143.12%) does not move either, because its inputs are positions, not
  market prices. ΔEVE does move: a lower discount rate makes every duration
  longer, so the same +200 bp shock costs more (−$206.35 M vs −$198.32 M).

## Blocked routes (tried 2026-12-04, not used)

- **Banxico SIE-API** (`SieAPIRest/service/v1/series/...`): requires a token.
  No token was created or used. **This is the only bulk route to the CETES
  curve: there is no anonymous bulk download or open-data file for it.**
  Unblock: the user registers (free, email only) at
  `banxico.org.mx/SieAPIRest/service/v1/token` and the SIE series SF43936 /
  SF43939 / SF43942 / SF43945 can then be pulled in full. Until then, the
  curve snapshot above comes from Banxico's public EIS page (latest values
  only, no history) and the weekly history from the SIE-sourced table.
- **Banxico SIE web UI** (`SieInternet/consultarDirectorioInternetAction.do`,
  `accion=consultarSeries`): rejects direct GET/POST with HTTP 400
  ("caracter no válido en uno de los campos del formulario") — the form needs
  a browser session. Not pursued further.
- **Banxico DgieWS SOAP** (`DgieWSWeb/DgieWS`, `tasasDeInteresBanxico`):
  retired — HTTP 404 from GlassFish.
- **Stooq** (`stooq.com/q/d/l/?s=%5Emxx`): now behind a JavaScript
  proof-of-work challenge; curl cannot fetch it. Yahoo Finance was used
  instead for the same IPC series.
- **FRED as a curve source**: FRED carries no CETES auction curve. Its
  closest series, INTGSTMXM193N (T-bill yields, IMF), is monthly only, ends
  Sep 2026, and has no 28/91/182/364 split — useful as a cross-check of the
  level (see Bronze), not as the curve itself. FRED's 3-month interbank
  series IR3TIB01MXM156N is likewise monthly through Oct 2026.
