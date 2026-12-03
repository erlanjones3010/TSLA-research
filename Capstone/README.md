# Meridian × Tesla — Integrated Financial Analysis System (FIN 43900 Capstone)

**AI use:** I used Claude (Anthropic) and Codex (OpenAI) to help build and debug this system. The system's AI component calls Purdue GenAI Studio (Llama 3.3 70B) to read Tesla's 10-Q. The analysis and the decision are my own. Full AI-use record: `docs/validation-and-ai-use.md`.

**Education, not investment advice.**

## Decision and intended user

**Intended user:** the investment committee of the Meridian endowment (the Lab 13 client), advised by the lead analyst.

**Two-part decision:** (1) should Meridian add a Tesla (TSLA) position, how much and under what conditions, inside the Lab 13 mandate; and (2) should the committee **approve, revise, defer or reject** this system for decision use. The recommendation is in `docs/decision-memo.md`.

## Run it

The system is in the `Capstone` folder of this repo. Clone or download the repo, then:

```bash
cd Capstone
pip install -r requirements.txt
streamlit run app.py
```

Optional: `python3 run_analysis.py` (writes `output/results.md`) and `python3 tests/test_system.py` (runs the tests). **No API key is needed to run the app:** it uses the last saved, guarded AI result in `output/ai_extraction.json`. To re-run the AI call, copy `.env.example` to `.env` and add a Purdue GenAI Studio key after `GENAI_API_KEY=` (never commit `.env`).

## How the two components connect

| Component | Reused from | What it does here |
|---|---|---|
| **Corporate:** Tesla valuation | Project 1 (`corporate/tesla_inputs.py`, `proforma.py`, `valuation.py`, unchanged) | Re-runs the Tesla DCF at the shared 10-year yield and the Sep 30, 2026 price; turns value into an expected return |
| **Investment:** Meridian portfolio | Project 2 (`investment/config.py`, `engine.py`; data path repaired) | Adds Tesla as a fifth asset (capped at 8% by Lab 13 S6) and picks the lowest-risk mix that reaches 6.5% |
| **Material inputs passed between them** | — | Tesla's expected return (corporate → investment) and the **10-year yield** shared by Tesla's WACC and Meridian's expected returns |
| **Generative-AI component** | New: `ai_component.py` → `run_extraction()` and `guard()` | Reads Tesla's Q3 2026 10-Q through GenAI Studio and extracts the facts behind the Project 1 triggers; the guard accepts only answers quoted word for word with matching numbers in range |
| **Integration code** | New: `system.py` | Shared yield, Tesla expected return, Meridian decision with Tesla, entry price, forced-sleeve test, trigger monitor, cross-component checks |

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit app (driver panel with Reset; six tabs) |
| `system.py` | Integration engine |
| `ai_component.py` | Generative-AI component and its guard |
| `run_analysis.py` | Same analysis without the app; writes `output/` |
| `corporate/` | Project 1 Tesla model (reused) |
| `investment/` | Project 2 Meridian mandate and engine (reused) |
| `data/` | ETF and TSLA prices, point-in-time 10-year yield, Tesla Q3 2026 10-Q and the excerpt the AI reads |
| `output/` | `results.md`, `results.json`, `ai_extraction.json` (guarded AI result), `ai_challenge_runs.json` |
| `tests/test_system.py` | Known-answer, cross-component, mandate and AI-guard tests |
| `docs/` | Decision memo, validation and AI-use record, launch-post draft, transcripts |

## Data sources

| Data | Source | As of |
|---|---|---|
| Tesla financials and forecasts | Tesla FY2025 Form 10-K (via Project 1) | FY2025 |
| Tesla Q3 2026 facts (AI monitor) | Tesla Form 10-Q, quarter ended 2026-09-30, filed 2026-10-22 (SEC EDGAR) | 2026-09-30 |
| TSLA month-end prices | Yahoo Finance adjusted close (`data/tsla_prices.csv`); Sep 1, 2026 close $356.09 matches Project 1 | 2021-10 to 2026-09 |
| SGOV, TLT, VCIT, SPY month-end prices | Yahoo Finance (via Project 2) | 2021-10 to 2026-09 |
| 10-year Treasury yield, point in time | ALFRED DGS10 (via Project 2) | 2026-09-30: 5.26% |

## Known limitations

- Tesla's expected return assumes the price moves to the DCF value over 5 years; that may not happen.
- Tesla's risk and correlation come from 2021-2026 monthly returns only.
- The Tesla valuation is a September 2026 snapshot; earlier Meridian decisions (2023-2025) had no point-in-time Tesla valuation, so Tesla is considered only at the 2026-09-30 decision.
- The AI monitor reads one filing's passages; it rejects any answer it cannot quote, so it can miss facts (see the Llama 3.2 run).
