"""Capstone tests.  python3 tests/test_system.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ai_component as A  # noqa: E402
import system as S        # noqa: E402

RF = S.shared_risk_free()
PRICE = S.tsla_price()


def test_reproduces_project1_known_answer():
    # Known answer: at Project 1's inputs (rf 4.79%, $356.09) the BASE value is $16.54
    v = S.tesla_values(S.P1_RISK_FREE, 356.09)["values"]
    assert round(v["BASE"], 2) == 16.54 and round(v["DOWNSIDE"], 2) == 6.84 and round(v["UPSIDE"], 2) == 39.10


def test_buying_at_value_earns_cost_of_equity():
    ke = S.cost_of_equity(RF)
    assert abs(S.implied_return(100, 100, ke) - ke) < 1e-12


def test_cross_component_shared_yield_moves_both_components():
    up = S.tesla_values(RF + 0.01, PRICE)["values"]["BASE"]
    base = S.tesla_values(RF, PRICE)["values"]["BASE"]
    rets, i = S._rets_at()
    assert up < base and S.E.expected_returns(RF + 0.01, rets, i)["TLT"] > S.E.expected_returns(RF, rets, i)["TLT"]


def test_cross_component_shared_yield_mismatch_is_flagged():
    check = S.cross_component_checks(RF, PRICE)[0]
    assert abs(RF - S.P1_RISK_FREE) > S.SHARED_INPUT_TOLERANCE and check[2] is False


def test_cross_component_missing_yield_stops_both():
    try:
        S.shared_risk_free("2026-10-31")
    except ValueError:
        return
    raise AssertionError("a missing shared yield must stop the system")


def test_tesla_never_exceeds_s6_cap():
    for e in (-0.4, 0.3, 1.0, 2.0):
        w = S.meridian_decision(e, RF, {"limits": {"turnover_max": 1.0}})["weights"]
        assert w["TSLA"] <= 0.08 + 1e-9


def test_decision_meets_mandate():
    d = S.meridian_decision(-0.39, RF)
    w = d["weights"]
    assert abs(sum(w.values()) - 1) < 1e-9 and w["SGOV"] + w["TLT"] >= 0.03 - 1e-9
    assert d["expected_return"] >= 0.065 - 1e-9 and d["trade"] <= 0.25 + 1e-9


def test_guard_rejects_invented_quote_and_number():
    ex = A.build_excerpt()
    bad = {"energy_storage_gwh_ytd": 52.0, "energy_quote": "In 2026, we deployed 52.0 GWh of energy storage.",
           "capex_2026_usd_billion": 25, "capex_is_minimum": False,
           "capex_quote": "We currently expect our capital expenditures to be in excess of $20 billion in 2026",
           "autonomy_status": "paid autonomy revenue figure disclosed", "autonomy_quote": "Cybercab is profitable."}
    acc, checks = A.guard(bad, ex)
    assert acc == {}, acc


def test_guard_accepts_saved_extraction():
    rec = A.load_saved()
    assert rec and rec["accepted"].get("energy_storage_gwh_ytd") == 36.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
