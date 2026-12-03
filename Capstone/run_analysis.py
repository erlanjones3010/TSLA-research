"""Run the capstone system without the app and save the results.   python3 run_analysis.py
Writes output/results.md (readable) and output/results.json."""
import json
from datetime import datetime
from pathlib import Path

import system as S

OUT = Path(__file__).resolve().parent / "output"


def main():
    out = S.run()
    d, tv, w = out["decision"], out["tesla"], out["decision"]["weights"]
    L = [f"# Results — Meridian × Tesla integrated system", "",
         f"Run: {datetime.now():%Y-%m-%d %H:%M}  |  As of: {out['as_of']}  |  Shared 10-yr yield: {out['rf']:.2%} (point in time)"
         f"  |  TSLA price: ${out['price']:.2f}", "",
         "Inputs: Project 1 Tesla model (FY2025 10-K; BASE/DOWNSIDE/UPSIDE; beta 1.83; ERP 4.14%; terminal growth 3%); "
         "Project 2 Meridian mandate (Lab 13: objective 6.5%, reserve ≥ 3%, issuer ≤ 8%, turnover ≤ 25%/yr, "
         "liquidity ≥ 90%, 12-month loss ≤ 10%); horizon 5 years; Tesla Q3 2026 10-Q read by the AI monitor.", "",
         "## Tesla (corporate component)", "",
         "| Scenario | Project 1 value (rf 4.79%) | Value at shared yield | Expected return/yr | Enters Meridian below |",
         "|---|---|---|---|---|"]
    for sc in S.SCENARIOS:
        ep = out["entry_prices"][sc]
        L.append(f"| {sc} | ${out['p1_reference']['values'][sc]:.2f} | ${tv['values'][sc]:.2f} | "
                 f"{out['tsla_returns'][sc]:+.1%} | {'$%.2f' % ep if ep else 'never'} |")
    L += ["", f"WACC {tv['wacc']:.2%} (Project 1: {out['p1_reference']['wacc']:.2%}); cost of equity {out['ke']:.2%}; "
          f"entry return {out['entry_return']:.1%}.", "",
          "## Meridian with Tesla allowed (investment component)", "",
          "| Asset | Today (drifted) | Decision | Expected return |", "|---|---|---|---|"]
    for a in S.ASSETS5:
        L.append(f"| {a} | {d['current'][a]:.1%} | {w[a]:.0%} | {d['mu'][a]:+.2%} |")
    fs = out["forced"]
    L += ["", f"Decision expected return {d['expected_return']:.2%}, volatility {d['vol']:.2%}, trade {d['trade']:.0%}. "
          f"Tesla volatility {d['tsla_vol']:.0%}.", "",
          f"Forced 5% Tesla sleeve: expected return {fs['er'][0]:.2%} → {fs['er'][1]:.2%}; volatility {fs['vol'][0]:.2%} → "
          f"{fs['vol'][1]:.2%}; worst 12-month loss (2021-2026) {fs['worst_12m'][0]:.1%} → {fs['worst_12m'][1]:.1%}.", "",
          "## AI monitor (Tesla Q3 2026 10-Q, guarded)", ""]
    ai = out["ai"]
    if ai:
        L.append(f"Model {ai['model']}, run {ai['run_at_utc']} UTC; accepted: {json.dumps(ai['accepted'])}")
        L.append("")
        for r in out["monitor"]["rows"]:
            L.append(f"- {r['trigger']}: **{r['status']}** ({r['evidence']})")
        adj = out["monitor"]["adjusted"]
        if adj:
            L.append(f"- AI-adjusted BASE value at the reported energy pace: ${adj['value']:.2f}")
    L += ["", "## Cross-component checks", ""]
    for c in out["checks"]:
        L.append(f"- {'PASS' if c[2] else 'MISMATCH'}: {c[0]} — {c[3]}")
    OUT.mkdir(exist_ok=True)
    (OUT / "results.md").write_text("\n".join(L) + "\n")
    (OUT / "results.json").write_text(json.dumps({k: v for k, v in out.items() if k not in ("ai",)}, indent=2, default=str))
    print("\n".join(L))


if __name__ == "__main__":
    main()
