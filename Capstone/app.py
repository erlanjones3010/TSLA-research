"""Capstone: Integrated Financial Analysis System.  streamlit run app.py
Should the Meridian endowment (Project 2) hold Tesla (Project 1)? Education, not investment advice."""
import json

import altair as alt
import pandas as pd
import streamlit as st

import ai_component as A
import system as S

st.set_page_config(page_title="Meridian x Tesla System", page_icon="🧭", layout="wide")
NAVY, GREEN, RED, AMBER = "#2F7BBF", "#2E7D4F", "#B23A3A", "#C98A1B"
st.markdown("""<style>
.block-container{padding-top:3.2rem;max-width:1250px}
.banner{background:linear-gradient(120deg,#1F5F8B 0%,#163B57 100%);color:#fff;padding:1.3rem 1.8rem;border-radius:14px;margin-bottom:1.1rem}
.banner h1{color:#fff;font-size:1.8rem;margin:0 0 .3rem 0;padding:0}.banner p{color:#D7E3EE;margin:0;font-size:.92rem}
.card{background:rgba(127,127,127,.08);border:1px solid rgba(127,127,127,.28);border-radius:12px;padding:.9rem 1.1rem;min-height:118px}
.card .lbl{opacity:.7;font-size:.72rem;text-transform:uppercase;letter-spacing:.05em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .val{font-size:1.6rem;font-weight:700;margin-top:.15rem}.card .sub{font-size:.82rem;opacity:.7}
.pill{display:inline-block;padding:.12rem .7rem;border-radius:999px;font-weight:700;font-size:1.0rem;color:#fff;margin-top:.35rem}
.stTabs [data-baseweb="tab"]{font-size:1rem;font-weight:600}
</style>""", unsafe_allow_html=True)
st.markdown("""<div class="banner"><h1>Meridian × Tesla · Integrated Financial Analysis System</h1>
<p><b>AI use:</b> built with Claude and Codex; the AI monitor calls Purdue GenAI Studio (Llama 3.3 70B). The analysis and the decision are mine.
&nbsp;|&nbsp; <b>Education, not investment advice.</b></p></div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- driver panel
BASE_RF = S.shared_risk_free()
BASE_PRICE = round(S.tsla_price(), 2)
EXPOSED = [  # key, label, base, low, high, step, format, why the bounds
    ("rf", "Shared 10-yr yield (both components)", BASE_RF, 0.03, 0.07, 0.0025, "%.4f",
     "Base = Meridian's point-in-time yield on 2026-09-30. 3% to 7% spans 2021-2026 levels and a stress case."),
    ("price", "What-if TSLA share price ($)", BASE_PRICE, 5.0, 500.0, 0.5, "%.2f",
     "Base = Yahoo close on 2026-09-30. $5 is below every DCF scenario; $500 is above the highest 2021-2026 month-end close ($456.56)."),
    ("tsla_scenario", "Tesla scenario fed to Meridian", "BASE", None, None, None, None,
     "Project 1's three cash-flow scenarios."),
    ("beta", "Tesla beta", 1.83, 1.0, 2.5, 0.05, "%.2f",
     "Base = Yahoo 5Y monthly beta (Project 1). 1.0 = market risk; 2.5 = well above any 5-year estimate seen."),
    ("erp_tsla", "Equity risk premium (Tesla WACC)", 0.0414, 0.03, 0.06, 0.0025, "%.4f",
     "Base = Damodaran implied ERP, Sep 2026 (Project 1). 3%-6% covers the usual range of estimates."),
    ("horizon", "Years for price to reach value", 5, 3, 7, 1, None,
     "Project 1 horizon is 3-5 years; 7 adds a slower case."),
    ("tsla_cap", "Tesla cap in Meridian (S6 max 8%)", 0.08, 0.0, 0.08, 0.01, "%.2f",
     "Lab 13 S6 limits any single nonexempt issuer to 8%; the committee can only tighten it."),
]
BASE = {k: b for k, _, b, *_ in EXPOSED}
for k, v in BASE.items():
    st.session_state.setdefault(k, v)


def reset():
    for k, v in BASE.items():
        st.session_state[k] = v


with st.sidebar:
    st.markdown("### ⚙️ Driver panel")
    st.caption("Exposed drivers move inside defended bounds (hover ⓘ). Locked inputs come from the Lab 13 mandate, "
               "the Project 1 model and the 10-Q.")
    st.button("↺ Reset to base", on_click=reset, use_container_width=True)
    changed = [lbl for k, lbl, b, *_ in EXPOSED if st.session_state[k] != b]
    if changed:
        st.warning("Changed from base: " + "; ".join(changed))
    else:
        st.success("All drivers at base")
    for k, lbl, b, lo, hi, step, fmt, why in EXPOSED:
        tip = f"Base {b}. {why}"
        if k == "tsla_scenario":
            st.selectbox(lbl, ["DOWNSIDE", "BASE", "UPSIDE"], key=k, help=tip)
        elif k == "horizon":
            st.slider(lbl, lo, hi, step=step, key=k, help=tip)
        else:
            st.slider(lbl, float(lo), float(hi), step=float(step), key=k, help=tip, format=fmt)
    with st.expander("🔒 Locked inputs"):
        st.markdown("""- **Meridian mandate (Lab 13):** CPI + 4% = 6.5%; reserve ≥ 3%; long-only; issuer ≤ 8%; turnover ≤ 25%/yr; 90% liquid in 5 days; 12-month loss ≤ 10%
- **Tesla forecasts (Project 1):** FY2025 10-K inputs; BASE/DOWNSIDE/UPSIDE drivers; 3% terminal growth
- **Prices:** TSLA and four ETFs, Yahoo Finance month-ends; as of 2026-09-30
- **10-Q facts (AI, guarded):** Tesla Q3 2026 10-Q""")

ss = st.session_state
SET = {"rf_override": ss["rf"] if abs(ss["rf"] - BASE_RF) > 1e-9 else None,
       "price_override": ss["price"] if abs(ss["price"] - BASE_PRICE) > 1e-9 else None, "tsla_scenario": ss["tsla_scenario"],
       "beta": ss["beta"], "erp_tsla": ss["erp_tsla"], "horizon": ss["horizon"], "tsla_cap": ss["tsla_cap"]}


@st.cache_data(show_spinner="Running both components…")
def run(js):
    return S.run(json.loads(js))


out = run(json.dumps(SET, sort_keys=True))
d, tv = out["decision"], out["tesla"]
w = d["weights"]
used = out["scenario_used"]


def card(col, label, value, sub="", color=None):
    v = f'<span class="pill" style="background:{color}">{value}</span>' if color else f'<div class="val">{value}</div>'
    col.markdown(f'<div class="card"><div class="lbl">{label}</div>{v}<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def color_cells(v):
    if v in ("PASS", "Met", "Yes", "Accepted"):
        return "background-color:rgba(46,125,79,.22);color:#4CAF73;font-weight:700"
    if v in ("FAIL", "Not met", "No", "Rejected", "MISMATCH"):
        return "background-color:rgba(178,58,58,.22);color:#E06666;font-weight:700"
    if isinstance(v, str) and v.startswith("Watch"):
        return "background-color:rgba(201,138,27,.22);color:#E0A93B;font-weight:700"
    return ""


def styled(df, cols):
    sty = df.style
    return (getattr(sty, "map", None) or sty.applymap)(color_cells, subset=cols)


c = st.columns(5)
card(c[0], "As of", out["as_of"], f"10-yr yield {out['rf']:.2%} (shared)")
card(c[1], f"Tesla value ({used})", f"${tv['values'][used]:.2f}", f"price ${out['price']:.2f}")
card(c[2], "Tesla expected return", f"{out['tsla_returns'][used]:+.1%}", f"cost of equity {out['ke']:.1%}")
card(c[3], "Tesla weight in Meridian", f"{w['TSLA']:.0%}", f"S6 cap {ss['tsla_cap']:.0%}",
     RED if w["TSLA"] == 0 else GREEN)
ep = out["entry_prices"][used]
card(c[4], "Tesla enters below", f"${ep:.2f}" if ep else "never", f"{used} value · entry return {out['entry_return']:.0%}" if out["entry_return"] else "")
st.write("")

tabs = st.tabs(["🎯 Decision", "🏭 Tesla (corporate)", "📊 Meridian + Tesla (investment)", "🤖 AI monitor",
                "🔗 Cross-component test", "💾 Output"])

# ---------------------------------------------------------------- decision
with tabs[0]:
    st.markdown("#### What the system supports")
    st.markdown(f"""
**1. Action.** At a **\\${out['price']:.2f}** share price, Tesla's {used} value is **\\${tv['values'][used]:.2f}**, so the expected
return is **{out['tsla_returns'][used]:+.1%} a year**. Meridian's Lab 13 optimizer gives Tesla **{w['TSLA']:.0%}** and keeps the
lowest-risk mix that reaches 6.5%: **SGOV {w['SGOV']:.0%} · VCIT {w['VCIT']:.0%} · SPY {w['SPY']:.0%} · TLT {w['TLT']:.0%}**
(expected {d['expected_return']:.2%}, volatility {d['vol']:.1%}).

**2. Conditions.** Tesla would enter only above a {out['entry_return']:.0%} expected return, a price below **\\${ep:.2f}** on the {used}
case. The Project 1 triggers read from the Q3 2026 10-Q by the AI monitor are not met (see 🤖).

**3. System use.** The committee decision on whether to **approve, revise, defer or reject** this system is in `docs/decision-memo.md`.
""")
    st.markdown("#### What the system cannot establish")
    st.markdown("""- Whether Tesla's value converges to the DCF within the horizon: the expected return assumes it does.
- Tesla's long-run autonomy economics: the 10-Q discloses a launch, not revenue, and the DCF excludes it from BASE.
- Future correlations: Tesla's 55% volatility and its correlation with SPY come from 2021-2026 only.
- Anything the 10-Q does not say: the AI monitor reads one filing and rejects answers it cannot quote.""")

# ---------------------------------------------------------------- tesla
with tabs[1]:
    st.markdown("#### Project 1 valuation, re-run at the shared 10-year yield")
    p1 = out["p1_reference"]
    rows = [{"Scenario": sc, "Project 1 (rf 4.79%, $356.09)": f"${p1['values'][sc]:.2f}",
             f"Capstone (rf {out['rf']:.2%}, ${out['price']:.2f})": f"${tv['values'][sc]:.2f}",
             "Expected return a year": f"{out['tsla_returns'][sc]:+.1%}",
             "Enters Meridian below": f"${out['entry_prices'][sc]:.2f}" if out["entry_prices"][sc] else "never"}
            for sc in S.SCENARIOS]
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption(f"WACC {tv['wacc']:.2%} (Project 1: {p1['wacc']:.2%}). Expected return = (1 + cost of equity) × (value ÷ price)^(1/years) − 1: "
               "buying exactly at value earns the cost of equity. Project 1 column reproduces the Project 1 results.")
    adj = out["monitor"]["adjusted"]
    if adj:
        st.markdown(f"**AI-adjusted BASE:** at the energy-storage pace in the 10-Q ({adj['pace_gwh']:.0f} GWh for 2026 vs "
                    f"{adj['forecast_gwh']:.1f} in the BASE forecast), BASE value is **\\${adj['value']:.2f}**.")

# ---------------------------------------------------------------- meridian
with tabs[2]:
    st.markdown("#### Meridian's decision with Tesla allowed (Lab 13 rules)")
    cur = d["current"]
    tab = pd.DataFrame([{"Asset": a, "Today (drifted)": f"{cur[a]:.0%}", "Decision": f"{w[a]:.0%}",
                         "Expected return": f"{d['mu'][a]:+.2%}"} for a in S.ASSETS5])
    st.dataframe(tab, hide_index=True, use_container_width=True)
    st.caption(f"Lowest-volatility mix that meets every limit and reaches 6.5%; trade {d['trade']:.0%} (S7 limit 25%). "
               f"Tesla's volatility is {d['tsla_vol']:.0%} a year (2024-2026 window).")
    fs = out["forced"]
    st.markdown(f"#### If the committee forced a {fs['size']:.0%} Tesla sleeve (taken from SPY)")
    st.dataframe(pd.DataFrame([
        {"Measure": "Expected return", "Without Tesla": f"{fs['er'][0]:.2%}", "With 5% Tesla": f"{fs['er'][1]:.2%}",
         "Meets 6.5%?": "Yes" if fs["er"][1] >= 0.065 else "No"},
        {"Measure": "Volatility", "Without Tesla": f"{fs['vol'][0]:.1%}", "With 5% Tesla": f"{fs['vol'][1]:.1%}", "Meets 6.5%?": ""},
        {"Measure": "Worst 12-month loss, 2021-2026 history", "Without Tesla": f"{fs['worst_12m'][0]:.1%}",
         "With 5% Tesla": f"{fs['worst_12m'][1]:.1%}", "Meets 6.5%?": "S9 limit 10%"},
    ]), hide_index=True, use_container_width=True)

# ---------------------------------------------------------------- ai
with tabs[3]:
    ai = out["ai"]
    st.markdown("#### Generative-AI component: reading Tesla's Q3 2026 10-Q")
    st.caption("`ai_component.py` → `run_extraction()` sends the 10-Q passages to Purdue GenAI Studio; `guard()` accepts an answer "
               "only if its quote is word for word in the filing, its number is in the quote and it is within range.")
    if ai:
        st.markdown(f"**Model:** {ai['model']} · **Run:** {ai['run_at_utc']} UTC · **Source:** {ai['source']}")
        st.markdown("**Project 1 triggers, from the accepted facts**")
        st.dataframe(styled(pd.DataFrame(out["monitor"]["rows"]), ["status"]) if out["monitor"]["rows"] else pd.DataFrame(),
                     hide_index=True, use_container_width=True)
        st.markdown("**Guard checks**")
        st.dataframe(styled(pd.DataFrame([{"Field": c["field"], "Check": c["check"], "Result": "PASS" if c["pass"] else "FAIL"}
                                          for c in ai["checks"]]), ["Result"]), hide_index=True, use_container_width=True)
        with st.expander("Raw model output"):
            st.code(ai["raw_output"])
    key, _ = A.api_key()
    if key and st.button("Re-run AI extraction now (uses your GenAI Studio key)"):
        with st.spinner("Calling GenAI Studio…"):
            try:
                A.run_extraction()
                st.cache_data.clear()
                st.rerun()
            except Exception as e:
                st.error(f"AI call failed ({type(e).__name__}); the last saved, guarded result stays in use.")
    elif not key:
        st.info("No API key in .env: showing the last saved, guarded result (output/ai_extraction.json).")

# ---------------------------------------------------------------- cross-component
with tabs[4]:
    st.markdown("#### Cross-component checks")
    st.dataframe(styled(pd.DataFrame([{"Check": c[0], "Result": "PASS" if c[2] else "MISMATCH", "What the system does": c[3]}
                                      for c in out["checks"]]), ["Result"]), hide_index=True, use_container_width=True)
    st.markdown("#### One input, two components: the 10-year yield")
    rows = []
    for y in [0.03, 0.035, 0.04, 0.045, 0.05, 0.0526, 0.055, 0.06, 0.065, 0.07]:
        v = S.tesla_values(y, out["price"], ss["beta"], ss["erp_tsla"])["values"]["BASE"]
        mu = S.E.expected_returns(y, *S._rets_at())
        rows += [{"Yield": y, "Series": "Tesla BASE value ($/share)", "Value": v},
                 {"Series": "Meridian TLT expected return (%)", "Yield": y, "Value": mu["TLT"] * 100}]
    chart = alt.Chart(pd.DataFrame(rows)).mark_line(point=True, strokeWidth=2.5).encode(
        x=alt.X("Yield:Q", axis=alt.Axis(format="%"), title="Shared 10-year yield"),
        y=alt.Y("Value:Q", title=None), color=alt.Color("Series:N", legend=alt.Legend(orient="bottom")))
    st.altair_chart(chart.properties(height=320), use_container_width=True)
    st.caption("A higher yield lowers Tesla's value (higher WACC) and raises Meridian's bond returns. If the yield is missing or "
               "stale on the decision date, both components stop (tested in tests/test_system.py).")

# ---------------------------------------------------------------- output
with tabs[5]:
    record = {"as_of": out["as_of"], "drivers": SET, "shared_10yr_yield": out["rf"], "tsla_price": out["price"],
              "tesla_values": tv["values"], "tsla_expected_returns": out["tsla_returns"], "decision_weights": w,
              "entry_return": out["entry_return"], "entry_prices": out["entry_prices"],
              "triggers": out["monitor"]["rows"], "checks": [[c[0], c[2]] for c in out["checks"]]}
    st.download_button("⬇️ Download run record (JSON)", json.dumps(record, indent=2, default=str), "run_record.json")
    st.json(record, expanded=False)
    st.caption("python3 run_analysis.py writes the same results to output/results.md and output/results.json.")
