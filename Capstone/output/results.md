# Results — Meridian × Tesla integrated system

Run: 2026-12-02 23:49  |  As of: 2026-09-30  |  Shared 10-yr yield: 5.26% (point in time)  |  TSLA price: $354.81

Inputs: Project 1 Tesla model (FY2025 10-K; BASE/DOWNSIDE/UPSIDE; beta 1.83; ERP 4.14%; terminal growth 3%); Project 2 Meridian mandate (Lab 13: objective 6.5%, reserve ≥ 3%, issuer ≤ 8%, turnover ≤ 25%/yr, liquidity ≥ 90%, 12-month loss ≤ 10%); horizon 5 years; Tesla Q3 2026 10-Q read by the AI monitor.

## Tesla (corporate component)

| Scenario | Project 1 value (rf 4.79%) | Value at shared yield | Expected return/yr | Enters Meridian below |
|---|---|---|---|---|
| DOWNSIDE | $6.84 | $6.75 | -48.9% | $4.83 |
| BASE | $16.54 | $15.91 | -39.4% | $11.39 |
| UPSIDE | $39.10 | $37.11 | -28.2% | $26.55 |

WACC 12.77% (Project 1: 12.30%); cost of equity 12.84%; entry return 20.7%.

## Meridian with Tesla allowed (investment component)

| Asset | Today (drifted) | Decision | Expected return |
|---|---|---|---|
| SGOV | 37.8% | 35% | +3.74% |
| TLT | 0.0% | 0% | +5.26% |
| VCIT | 0.0% | 25% | +6.26% |
| SPY | 62.2% | 40% | +9.26% |
| TSLA | 0.0% | 0% | -39.35% |

Decision expected return 6.58%, volatility 5.64%, trade 25%. Tesla volatility 55%.

Forced 5% Tesla sleeve: expected return 6.58% → 4.15%; volatility 5.64% → 6.73%; worst 12-month loss (2021-2026) 10.1% → 13.1%.

## AI monitor (Tesla Q3 2026 10-Q, guarded)

Model llama3.3:70b, run 2026-12-02 23:42:09 UTC; accepted: {"energy_storage_gwh_ytd": 36.0, "capex_2026_usd_billion": 20.0, "capex_is_minimum": true, "autonomy_status": "launch or pilot disclosed, no revenue figure"}

- Toward initiate: energy storage well above forecast (Project 1): **Not met** (36.0 GWh through Q3 vs 43.8 GWh BASE pace (-18%))
- Do not initiate: severe cash drain from capex (Project 1): **Watch: guidance is a floor near the model** (Tesla expects more than $20B in 2026; model uses $20.5B)
- Condition to initiate: Robotaxi/FSD paid revenue at scale (Project 1): **Not met** (launch or pilot disclosed, no revenue figure)
- AI-adjusted BASE value at the reported energy pace: $14.16

## Cross-component checks

- MISMATCH: Shared 10-yr yield: Project 1 used 4.79% (Sep 1); Meridian's point-in-time yield is 5.26% (Sep 30) — Mismatch above 25 bp: the system re-values Tesla at Meridian's yield so both components use one rate.
- PASS: +1 point yield: Tesla value falls and Meridian's bond returns rise — Both components react to the shared input in the expected direction.
