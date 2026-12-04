import numpy as np
import pandas as pd
from pathlib import Path

from src.alm_engine import (
    ALMMarketLiquidityEngine,
    BalanceSheetBucket,
    REAL_CETES_28D,
    example_balance_sheet_buckets,
    load_real_market_data,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_irrbb_sensitivity_direction():
    engine = ALMMarketLiquidityEngine(random_seed=42)
    buckets = [
        BalanceSheetBucket("0-3M", 0.125, 5000.0, 3000.0, 0.12, 0.12),
        BalanceSheetBucket("1-3Y", 2.000, 4000.0, 2500.0, 1.90, 1.40),
    ]
    res = engine.evaluate_irrbb(buckets, parallel_shock_bps=200.0)
    # Positive short-term gap => positive Delta NII under +200 bps rate hike
    assert res["total_delta_nii_mxn"] > 0
    # Longer asset duration than liability duration => negative Delta EVE under rate hike
    assert res["total_delta_eve_mxn"] < 0


def test_var_and_expected_shortfall_coherence():
    engine = ALMMarketLiquidityEngine(random_seed=123)
    returns = engine.rng.normal(0.0, 0.012, 500)
    res = engine.compute_var_and_es(returns, portfolio_value_mxn=1000000.0, confidence_level=0.99)
    # Expected Shortfall (CVaR) is coherent and strictly >= VaR at the same confidence level
    assert res["parametric_es_mxn"] >= res["parametric_var_mxn"]
    assert res["historical_es_mxn"] >= res["historical_var_mxn"]


def test_kupiec_backtest_basel_zones():
    engine = ALMMarketLiquidityEngine()
    pnl = np.full(250, 100.0)
    pnl[:2] = -500.0  # 2 exceptions in 250 days => GREEN zone
    res_green = engine.kupiec_pof_backtest(pnl, np.full(250, 300.0), confidence_level=0.99)
    assert res_green["exceptions"] == 2
    assert res_green["basel_traffic_light_zone"] == "GREEN"
    assert not res_green["reject_null_5pct"]


def test_lcr_regulatory_caps():
    engine = ALMMarketLiquidityEngine()
    res = engine.evaluate_lcr_liquidity(
        hqla_level1_mxn=1200.0,
        hqla_level2a_mxn=400.0,
        gross_stress_outflows_30d_mxn=1400.0,
        contractual_inflows_30d_mxn=300.0,
    )
    assert res["lcr_percentage"] > 100.0
    assert res["regulatory_compliant_100pct"] is True


# --- Real market data (Banxico CETES curve + IPC returns, downloaded 2026-12-04) ---


def test_real_cetes_curve():
    # Banxico primary auction, 1 Dec 2026 (settlement 3 Dec), SIE series
    # SF43936 / SF43939 / SF43942 / SF43945, cross-checked against Banxico's
    # own EIS page (tipcamb/llenarTasasInteresAction.do, fetched 2026-12-04).
    market = load_real_market_data(DATA_DIR)
    assert market["cetes_28d"] == REAL_CETES_28D == 0.0620
    assert market["curve_pct"] == {"28d": 6.20, "91d": 6.48, "182d": 6.65, "364d": 6.88, "728d": 7.77}


def test_real_ipc_returns_window():
    # 250 daily log returns of the IPC (^MXX), 2025-12-03 to 2026-12-02.
    market = load_real_market_data(DATA_DIR)
    returns = market["returns"]
    assert len(returns) == 250
    assert str(market["returns_dates"].iloc[0].date()) == "2025-12-03"
    assert str(market["returns_dates"].iloc[-1].date()) == "2026-12-02"
    assert abs(float(np.mean(returns)) - 0.000487) < 0.0001
    assert abs(float(np.std(returns, ddof=1)) - 0.010728) < 0.0005


def test_real_irrbb_figures():
    # Real discount rate (CETES 28d 6.20%) instead of the synthetic 10.50%:
    # Delta NII is rate-level blind in a gap model, so it stays -3.25; Delta
    # EVE deepens because a lower rate makes every duration longer.
    engine = ALMMarketLiquidityEngine(random_seed=42)
    market = load_real_market_data(DATA_DIR)
    res = engine.evaluate_irrbb(
        example_balance_sheet_buckets(),
        parallel_shock_bps=200.0,
        base_discount_rate=market["cetes_28d"],
    )
    # NOTE (units): the engine's *_mxn keys are raw MXN, so the expected
    # figures are written in raw MXN too (-3.25e6 = -$3.25 M). The staged
    # test compared them against million-scale literals and failed.
    assert abs(res["total_delta_nii_mxn"] - (-3.25e6)) < 0.01e6
    assert abs(res["total_delta_eve_mxn"] - (-206.35e6)) < 0.05e6
    assert abs(res["delta_eve_pct_of_equity"] - (-5.58)) < 0.01
    assert res["basel_iii_outlier_alert"] is False


def test_real_var_figures():
    # VaR/ES 99%, 1 day, portfolio MXN 22,500 M, on the 250 real IPC returns.
    # The real-data signature: historical VaR sits ABOVE parametric VaR --
    # real tails are fatter than the bell curve. Monte Carlo tolerance is
    # wider because it depends on the simulation draws (seed 42, 20k sims).
    engine = ALMMarketLiquidityEngine(random_seed=42)
    market = load_real_market_data(DATA_DIR)
    res = engine.compute_var_and_es(market["returns"], portfolio_value_mxn=22500e6)
    # Same units note as test_real_irrbb_figures: *_mxn keys are raw MXN.
    assert abs(res["parametric_var_mxn"] - 550.60e6) < 0.5e6
    assert abs(res["historical_var_mxn"] - 560.20e6) < 0.5e6
    assert abs(res["monte_carlo_var_mxn"] - 553.40e6) < 3.0e6
    assert res["historical_var_mxn"] > res["parametric_var_mxn"]
    assert res["parametric_es_mxn"] >= res["parametric_var_mxn"]
    assert res["historical_es_mxn"] >= res["historical_var_mxn"]
    assert res["monte_carlo_es_mxn"] >= res["monte_carlo_var_mxn"]


def test_real_kupiec_backtest_green():
    # Real P&L (real IPC returns x portfolio) against the real parametric VaR:
    # 3 breaches in 250 days vs 2.5 expected -- GREEN, no rejection at 5%.
    engine = ALMMarketLiquidityEngine(random_seed=42)
    market = load_real_market_data(DATA_DIR)
    var_res = engine.compute_var_and_es(market["returns"], portfolio_value_mxn=22500e6)
    pnl = market["returns"] * 22500e6
    res = engine.kupiec_pof_backtest(
        pnl, np.full(len(market["returns"]), var_res["parametric_var_mxn"])
    )
    assert res["exceptions"] == 3
    assert res["basel_traffic_light_zone"] == "GREEN"
    assert not res["reject_null_5pct"]
    assert res["p_value"] > 0.05


def test_lcr_unchanged_real_data():
    # LCR inputs are positions, not market prices, so no market feed moves
    # this number: it stays 143.12% with a 42.9-day stressed survival horizon.
    engine = ALMMarketLiquidityEngine()
    res = engine.evaluate_lcr_liquidity(3200e6, 950e6, 3600e6, 800e6)
    assert abs(res["lcr_percentage"] - 143.12) < 0.01
    assert res["regulatory_compliant_100pct"] is True
    assert abs(res["stressed_survival_horizon_days"] - 42.9) < 0.1
