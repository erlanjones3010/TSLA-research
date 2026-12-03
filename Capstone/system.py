"""Capstone integration engine: joins Project 1 (Tesla valuation) and Project 2 (Meridian portfolio).

Reused code (disclosed in the README):
  corporate/  tesla_inputs.py, proforma.py, valuation.py  - Project 1, unchanged
  investment/ config.py, engine.py                       - Project 2 (engine data path repaired)
New code in this file: the shared risk-free input, the Tesla expected return, the Meridian
decision with a Tesla sleeve, the break-even price and the cross-component checks.
"""
import csv
import math
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "corporate"), str(HERE / "investment")]

import config as C          # noqa: E402  Project 2 mandate
import engine as E          # noqa: E402  Project 2 engine
import proforma as PF       # noqa: E402  Project 1 forecast
import valuation as V       # noqa: E402  Project 1 valuation

AS_OF = "2026-09-30"                 # decision date: last point-in-time yield in Project 2 data
HORIZON_YEARS = 5                    # Project 1 horizon is 3-5 years; price assumed to close the gap over 5
TSLA = "TSLA"
TSLA_ISSUER = "Tesla, Inc."          # nonexempt issuer: Lab 13 S6 caps it at 8%
ASSETS5 = C.ASSETS + [TSLA]
SCENARIOS = ("DOWNSIDE", "BASE", "UPSIDE")
P1_RISK_FREE = V.WACC_INPUTS["risk_free_rate"]["value"]       # 4.79%, Treasury par yield, 2026-09-01
SHARED_INPUT_TOLERANCE = 0.0025      # flag if the two components' risk-free rates differ by > 25 bp


# ---------------------------------------------------------------- shared input
def shared_risk_free(as_of=AS_OF, signal=None):
    """The one 10-year yield both components use: Project 2's point-in-time DGS10."""
    sig = signal or E.load_signal()
    rf, status = E.signal_on(as_of, sig)
    if rf is None or status != "ok":
        raise ValueError(f"Shared 10-year yield unavailable on {as_of} ({status}); both components stop.")
    return rf


def tsla_price(as_of=AS_OF, path=HERE / "data" / "tsla_prices.csv"):
    with open(path, newline="") as f:
        rows = {r["Date"]: float(r["TSLA"]) for r in csv.DictReader(f)}
    if as_of not in rows:
        raise ValueError(f"No TSLA price on {as_of}.")
    return rows[as_of]


# ---------------------------------------------------------------- corporate component (Project 1)
def wacc(rf, price, beta=None, erp=None):
    W = V.WACC_INPUTS
    beta = W["beta"]["value"] if beta is None else beta
    erp = W["equity_risk_premium"]["value"] if erp is None else erp
    coe = rf + beta * erp
    mve = price * V.DILUTED_SHARES
    total = mve + V.DEBT
    return mve / total * coe + V.DEBT / total * W["after_tax_cost_of_debt"]["value"]


def tesla_values(rf, price, beta=None, erp=None, growth=V.TERMINAL_GROWTH):
    """Value per share in each Project 1 scenario at this risk-free rate and price."""
    w = wacc(rf, price, beta, erp)
    out = {}
    for sc in SCENARIOS:
        fc = PF.run_forecast(sc)
        fcff = {y: fc[y]["FCFF"] for y in PF.YEARS}
        out[sc] = V.value_per_share(fcff, w, growth)
    return {"wacc": w, "values": out}


def cost_of_equity(rf, beta=None, erp=None):
    W = V.WACC_INPUTS
    return rf + (W["beta"]["value"] if beta is None else beta) * (W["equity_risk_premium"]["value"] if erp is None else erp)


def implied_return(value, price, ke, years=HORIZON_YEARS):
    """Expected annual return if the price closes the gap to the DCF value over `years` while the
    value itself compounds at the cost of equity (buying exactly at value earns ke). No dividend."""
    if value <= 0:
        return -1.0
    return (1 + ke) * (value / price) ** (1 / years) - 1


# ---------------------------------------------------------------- investment component (Project 2 + Tesla)
def load_returns5():
    dates, prices = E.load_prices()
    with open(HERE / "data" / "tsla_prices.csv", newline="") as f:
        t = {r["Date"]: float(r["TSLA"]) for r in csv.DictReader(f)}
    prices[TSLA] = [t[d] for d in dates]
    return dates, E.monthly_returns(prices)


def cov5(rets, end, window):
    cols = {a: rets[a][end - window:end] for a in ASSETS5}
    mu = {a: sum(cols[a]) / window for a in ASSETS5}
    return {(a, b): sum((x - mu[a]) * (y - mu[b]) for x, y in zip(cols[a], cols[b])) / (window - 1) * 12
            for a in ASSETS5 for b in ASSETS5}


def vol(w, cov):
    return math.sqrt(max(sum(w[a] * w[b] * cov[a, b] for a in ASSETS5 for b in ASSETS5), 0.0))


def er(w, mu):
    return sum(w[a] * mu[a] for a in ASSETS5)


def grid5(step=C.GRID_STEP):
    n = round(1 / step)
    for combo in product(range(n + 1), repeat=4):
        last = n - sum(combo)
        if last >= 0:
            yield dict(zip(ASSETS5, [k / n for k in (*combo, last)]))


def mandate_ok(w, lim, tsla_cap):
    reserve = w["SGOV"] + w["TLT"]
    return (reserve >= lim["reserve_min"] - 1e-9 and w[TSLA] <= tsla_cap + 1e-9
            and min(w.values()) >= -1e-9)


def meridian_decision(tsla_er, rf, s=None):
    """Meridian's lowest-risk mix that reaches the objective, with Tesla allowed up to the S6 cap,
    at the decision date. Returns weights, expected return, volatility and the trade from today's mix."""
    s = s or {}
    lim = {**C.LIMITS, **s.get("limits", {})}
    tsla_cap = s.get("tsla_cap", lim["issuer_max"])
    objective = s.get("objective", C.OBJECTIVE_RETURN)
    window = s.get("window", C.ESTIMATION_WINDOW_MONTHS)
    dates, rets = load_returns5()
    i = dates.index(AS_OF)
    mu = E.expected_returns(rf, rets, i, s)
    mu[TSLA] = tsla_er
    cov = cov5(rets, i, window)
    # today's holdings: Project 2's constrained portfolio drifted to the as-of date (no Tesla yet)
    p2 = E.backtest(*E.load_prices()[:1], E.monthly_returns(E.load_prices()[1]), E.load_signal(),
                    "constrained", s)
    current = {**p2["final_weights"], TSLA: 0.0}
    ok = [w for w in grid5() if mandate_ok(w, lim, tsla_cap)
          and sum(abs(w[a] - current[a]) for a in ASSETS5) / 2 <= lim["turnover_max"] + 1e-9]
    meets = [w for w in ok if er(w, mu) >= objective - 1e-12]
    pick = min(meets, key=lambda w: (vol(w, cov), -er(w, mu))) if meets else None
    return {"weights": pick, "expected_return": er(pick, mu) if pick else None,
            "vol": vol(pick, cov) if pick else None, "current": current, "mu": mu,
            "tsla_vol": math.sqrt(cov[TSLA, TSLA]), "objective_met": pick is not None,
            "trade": sum(abs(pick[a] - current[a]) for a in ASSETS5) / 2 if pick else None}


def tsla_entry_return(rf, s=None, lo=-0.5, hi=2.0):
    """Lowest Tesla expected return at which Meridian's optimizer gives Tesla any weight, judged as a
    pure allocation question (turnover limit set aside). None if it never enters below `hi`."""
    s = {**(s or {}), "limits": {**(s or {}).get("limits", {}), "turnover_max": 1.0}}
    if meridian_decision(hi, rf, s)["weights"][TSLA] == 0:
        return None
    for _ in range(25):
        mid = (lo + hi) / 2
        if meridian_decision(mid, rf, s)["weights"][TSLA] > 0:
            hi = mid
        else:
            lo = mid
    return hi


def entry_price(value, entry_er, ke, years=HORIZON_YEARS):
    """Share price at which the DCF value implies the entry return."""
    if entry_er is None or value <= 0:
        return None
    return value * ((1 + ke) / (1 + entry_er)) ** years


def forced_sleeve(tsla_er, rf, size=0.05, s=None):
    """What a committee-forced Tesla sleeve does: today's mix with `size` moved from SPY into Tesla."""
    s = s or {}
    dates, rets = load_returns5()
    i = dates.index(AS_OF)
    mu = E.expected_returns(rf, rets, i, s)
    mu[TSLA] = tsla_er
    cov = cov5(rets, i, s.get("window", C.ESTIMATION_WINDOW_MONTHS))
    base = meridian_decision(tsla_er, rf, s)["weights"]
    forced = dict(base)
    forced["SPY"] -= size
    forced[TSLA] += size
    # worst rolling 12-month loss of each mix over the price history
    def worst(w):
        val, path = 1.0, [1.0]
        for k in range(len(dates) - 1):
            val *= 1 + sum(w[a] * rets[a][k] for a in ASSETS5)
            path.append(val)
        return -min(path[k] / path[k - 12] - 1 for k in range(12, len(path)))
    return {"size": size, "base": base, "forced": forced,
            "er": (er(base, mu), er(forced, mu)), "vol": (vol(base, cov), vol(forced, cov)),
            "worst_12m": (worst(base), worst(forced)),
            "s6_ok": forced[TSLA] <= C.LIMITS["issuer_max"] + 1e-9}


# ---------------------------------------------------------------- AI-fed trigger monitor (Project 1 triggers)
def trigger_monitor(ai, rf, price):
    """Uses the guarded AI extraction from Tesla's Q3 2026 10-Q. Only accepted fields are used."""
    from copy import deepcopy
    acc = (ai or {}).get("accepted", {})
    base = PF.SCENARIO_DRIVERS["BASE"]
    gwh25 = PF.BASE_ENERGY_GWH
    g26 = base["energy_gwh_growth"]["values"][2026]
    forecast_fy26 = gwh25 * (1 + g26)
    rows = []
    out = {"rows": rows, "adjusted": None}
    if "energy_storage_gwh_ytd" in acc:
        ytd = acc["energy_storage_gwh_ytd"]
        pace = ytd / 0.75                                   # three quarters reported
        gap = ytd / (forecast_fy26 * 0.75) - 1
        rows.append({"trigger": "Toward initiate: energy storage well above forecast (Project 1)",
                     "evidence": f"{ytd:.1f} GWh through Q3 vs {forecast_fy26 * 0.75:.1f} GWh BASE pace ({gap:+.0%})",
                     "status": "Met" if gap > 0.10 else "Not met", "source": "AI extraction, guarded"})
        # re-run Project 1 BASE with 2026 energy growth at the reported pace
        d = deepcopy(base)
        d["energy_gwh_growth"]["values"][2026] = pace / gwh25 - 1
        fc = PF.run_forecast("BASE", d)
        fcff = {y: fc[y]["FCFF"] for y in PF.YEARS}
        out["adjusted"] = {"growth_2026": pace / gwh25 - 1, "value": V.value_per_share(fcff, wacc(rf, price), V.TERMINAL_GROWTH),
                           "pace_gwh": pace, "forecast_gwh": forecast_fy26}
    if "capex_2026_usd_billion" in acc:
        cx = acc["capex_2026_usd_billion"]
        model_cx = base["capex"]["values"][2026] / 1000
        rows.append({"trigger": "Do not initiate: severe cash drain from capex (Project 1)",
                     "evidence": f"Tesla expects {'more than ' if acc.get('capex_is_minimum') else ''}${cx:.0f}B in 2026; model uses ${model_cx:.1f}B",
                     "status": "Watch: guidance is a floor near the model" if acc.get("capex_is_minimum") and cx <= model_cx else
                               ("Met" if cx > model_cx else "Not met"), "source": "AI extraction, guarded"})
    if "autonomy_status" in acc:
        rows.append({"trigger": "Condition to initiate: Robotaxi/FSD paid revenue at scale (Project 1)",
                     "evidence": acc["autonomy_status"],
                     "status": "Met" if acc["autonomy_status"].startswith("paid") else "Not met",
                     "source": "AI extraction, guarded"})
    return out


# ---------------------------------------------------------------- cross-component checks
def cross_component_checks(rf, price, s=None):
    checks = []
    gap = abs(rf - P1_RISK_FREE)
    checks.append(("Shared 10-yr yield: Project 1 used %.2f%% (Sep 1); Meridian's point-in-time yield is %.2f%% (Sep 30)"
                   % (P1_RISK_FREE * 100, rf * 100), gap * 1e4, gap <= SHARED_INPUT_TOLERANCE,
                   "Mismatch above 25 bp: the system re-values Tesla at Meridian's yield so both components use one rate."))
    up, base = tesla_values(rf + 0.01, price), tesla_values(rf, price)
    mu_base = E.expected_returns(rf, *_rets_at(), s)
    mu_up = E.expected_returns(rf + 0.01, *_rets_at(), s)
    direction = up["values"]["BASE"] < base["values"]["BASE"] and mu_up["TLT"] > mu_base["TLT"]
    checks.append(("+1 point yield: Tesla value falls and Meridian's bond returns rise", 1.0, direction,
                   "Both components react to the shared input in the expected direction."))
    return checks


def _rets_at():
    dates, prices = E.load_prices()
    return E.monthly_returns(prices), dates.index(AS_OF)


# ---------------------------------------------------------------- one call for the app and the report
def run(s=None):
    s = s or {}
    rf = s.get("rf_override") or shared_risk_free()
    price = s.get("price_override") or tsla_price()
    tv = tesla_values(rf, price, s.get("beta"), s.get("erp_tsla"))
    p1 = tesla_values(P1_RISK_FREE, V.WACC_INPUTS["share_price"]["value"])
    ke = cost_of_equity(rf, s.get("beta"), s.get("erp_tsla"))
    H = s.get("horizon", HORIZON_YEARS)
    rets = {sc: implied_return(v, price, ke, H) for sc, v in tv["values"].items()}
    used = s.get("tsla_scenario", "BASE")
    dec = meridian_decision(rets[used], rf, s)
    entry = tsla_entry_return(rf, s)
    return {"as_of": AS_OF, "rf": rf, "price": price, "tesla": tv, "p1_reference": p1,
            "tsla_returns": rets, "scenario_used": used, "decision": dec, "entry_return": entry,
            "entry_prices": {sc: entry_price(v, entry, ke, H) for sc, v in tv["values"].items()},
            "ke": ke, "forced": forced_sleeve(rets[used], rf, 0.05, s),
            "checks": cross_component_checks(rf, price, s),
            "monitor": trigger_monitor(_ai(), rf, price), "ai": _ai()}


def _ai():
    import ai_component as A
    return A.load_saved()


if __name__ == "__main__":
    out = run()
    print("as of", out["as_of"], "rf %.2f%%" % (out["rf"] * 100), "TSLA $%.2f" % out["price"])
    print("WACC %.2f%%" % (out["tesla"]["wacc"] * 100), {k: round(v, 2) for k, v in out["tesla"]["values"].items()})
    print("P1 reference", {k: round(v, 2) for k, v in out["p1_reference"]["values"].items()}, "wacc %.2f%%" % (out["p1_reference"]["wacc"] * 100))
    print("TSLA implied returns", {k: round(v, 4) for k, v in out["tsla_returns"].items()})
    d = out["decision"]
    print("Decision", {a: round(x, 2) for a, x in d["weights"].items()}, "ER %.2f%%" % (d["expected_return"] * 100), "vol %.2f%%" % (d["vol"] * 100), "trade %.2f" % d["trade"], "TSLA vol %.1f%%" % (d["tsla_vol"] * 100))
    print("current", {a: round(x, 3) for a, x in d["current"].items()})
    print("entry return", out["entry_return"], "entry prices", out["entry_prices"])
    for c in out["checks"]: print(c[2], c[0], round(c[1], 1))
    for r in out["monitor"]["rows"]: print("TRIGGER", r["status"], "|", r["trigger"], "|", r["evidence"])
    print("AI-adjusted BASE", out["monitor"]["adjusted"])
    fs = out["forced"]; print("ke %.2f%%" % (out["ke"]*100), "forced 5%:", "ER", [round(x,4) for x in fs["er"]], "vol", [round(x,4) for x in fs["vol"]], "worst12m", [round(x,4) for x in fs["worst_12m"]], "S6", fs["s6_ok"])
