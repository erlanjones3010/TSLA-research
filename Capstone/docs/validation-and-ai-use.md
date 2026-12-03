# Validation and AI Use

**AI use:** I used Claude and Codex to help build and debug this system; its AI component uses Purdue GenAI Studio (Llama 3.3 70B) to read Tesla's 10-Q. The analysis and the decision are my own.

**Education, not investment advice.**

## What was reused (requirement 2)
| Reused | From | Change |
|---|---|---|
| `corporate/tesla_inputs.py`, `proforma.py`, `valuation.py` | Project 1 | None (imported as is) |
| `investment/config.py`, `engine.py` | Project 2 | `engine.py` data path repaired for the new folder layout |
| `data/prices.csv`, `data/dgs10_asof.csv` | Project 2 | None |
| New | — | `system.py` (integration), `ai_component.py` (AI + guard), `app.py`, `run_analysis.py`, `tests/test_system.py`, `data/tsla_prices.csv`, Tesla 10-Q |

## Sources and as-of dates
| Data | Source | As of / rule |
|---|---|---|
| Tesla financials and forecast drivers | Tesla FY2025 Form 10-K (accession 0001628280-26-003952), via Project 1 | FY2025 |
| Tesla Q3 2026 facts | Tesla Form 10-Q, quarter ended 2026-09-30, filed 2026-10-22 (accession 0001628280-26-066775), `data/tsla-20260930.htm`; passages the AI reads in `data/tsla-q3-2026-excerpt.txt` | Filed before the next rebalance; used for the trigger monitor |
| TSLA month-end prices | Yahoo Finance adjusted close, downloaded 2026-12-02, `data/tsla_prices.csv`. Check: Sep 1, 2026 close $356.09 equals Project 1's price | 2021-10-29 to 2026-09-30 |
| ETF prices, 10-year yield | Project 2 (Yahoo Finance; ALFRED DGS10 point in time) | 2026-09-30 yield 5.26% |

**Definitions:** Tesla expected return = (1 + cost of equity) × (DCF value ÷ price)^(1/5) − 1, so buying exactly at value earns the cost of equity. Cost of equity = shared 10-yr yield + 1.83 × 4.14%. Tesla risk = sample covariance of the trailing 24 monthly returns, annualized × 12, same as the ETFs.

## Tests (`python3 tests/test_system.py`)
| Test | What it checks | Result |
|---|---|---|
| test_reproduces_project1_known_answer | At Project 1's inputs the system returns $16.54 / $6.84 / $39.10 | PASS |
| test_buying_at_value_earns_cost_of_equity | Known answer for the expected-return formula | PASS |
| test_cross_component_shared_yield_moves_both_components | +1 point yield: Tesla value falls and Meridian's TLT return rises | PASS |
| test_cross_component_shared_yield_mismatch_is_flagged | The 47 bp gap between Project 1 (4.79%) and Meridian (5.26%) is flagged | PASS |
| test_cross_component_missing_yield_stops_both | A missing shared yield stops the system | PASS |
| test_tesla_never_exceeds_s6_cap | Tesla stays ≤ 8% even at a 200% expected return | PASS |
| test_decision_meets_mandate | Weights sum to 100%, reserve ≥ 3%, expected ≥ 6.5%, trade ≤ 25% | PASS |
| test_guard_rejects_invented_quote_and_number | Invented quotes, numbers and a "paid revenue" claim are all rejected | PASS |
| test_guard_accepts_saved_extraction | The saved Llama 3.3 result passes the guard | PASS |

## Generative-AI component (requirement 3)
- **Where:** `ai_component.py` → `run_extraction()` (the call) and `guard()` (the check).
- **Route:** Purdue GenAI Studio API, `https://genai.rcac.purdue.edu/api/chat/completions`, model `llama3.3:70b`, temperature 0. Key read from `.env` (not committed).
- **Work the code cannot do:** read the 10-Q's unstructured text and pick the sentence that answers each Project 1 trigger question (energy storage deployed, 2026 capex, autonomy status).
- **Guard:** an answer is used only if its quote appears word for word in the filing, its number appears in the quote, the value is in range, the "in excess of" flag matches, the autonomy status is one of three allowed answers, and a "paid revenue" status has a dollar figure. Failed answers are rejected, not used.
- **Load-bearing:** the accepted energy figure re-runs the Project 1 BASE forecast at the reported pace (value $15.91 → $14.16) and the accepted facts set the trigger statuses in the memo.
- **Saved result:** `output/ai_extraction.json` (model, time, prompt hash, raw output, every guard check, accepted facts).

**Accepted result (Llama 3.3 70B, 2026-12-02):** 36.0 GWh deployed through Q3 2026; 2026 capex "in excess of $20 billion" (floor); autonomy "launch or pilot disclosed, no revenue figure". All 10 guard checks passed.

### AI output I challenged or corrected
**Case:** the same prompt sent to a smaller model (Llama 3.2) on 2026-12-02 (`output/ai_challenge_runs.json`) returned **null for energy storage** even though the filing states "In 2026, we deployed 36.0 GWh…", and **null for autonomy**. The guard rejected both fields; only its capex answer passed.

**My check and disposition:** *[your words: what you checked, accepted / qualified / corrected / rejected, and why]*

## AI tools used
| Tool | Model / version | Date | Used for | How I checked it |
|---|---|---|---|---|
| Purdue GenAI Studio | llama3.3:70b (and llama3.2 for the challenge run) | 2026-12-02 | In-system AI component: reading the Q3 2026 10-Q | *[your check]* |
| Claude (Cowork) | claude-opus-5-5 | 2026-12-01 to *[date]* | Integration code, AI component, app, tests, document drafts | *[your check]* |
| Codex | OpenAI Codex CLI, *[model/version]* | *[dates]* | *[what you used it for]* | *[your check]* |

## Locked Changed-Input Record
*(Written with AI off and committed before the run.)*

**Changed input:** TSLA share price, from $354.81 to $100 (everything else at base)

**My prediction** (commit link: ___):
- Tesla expected return (BASE): now −39.4%/yr → approximately +10%/yr
- Tesla weight in Meridian: now 0% → 5%
- Meridian mix: SGOV 35% / VCIT 25% / SPY 35% / TSLA 5%
- Decision threshold: If Tesla's expected return exceeds 10% annually, I would change my recommendation to include a small allocation to Tesla.
- Why: A lower share price makes Tesla more attractive because investors are paying less for the same projected future cash flows. However, I would keep Tesla's weight relatively small because of its high volatility.

**Result after the run:** *[fill after]*

**What I learned:** *[fill after]*

## Reproducibility (cold run)
- *[cold-run result from a clean download of the repo]*

## Limitations
- Tesla's expected return assumes the price moves to the DCF value over 5 years.
- Tesla's risk and correlation come from 2021-2026 only; the forced-sleeve loss uses that history.
- Tesla is considered only at the 2026-09-30 decision (no point-in-time Tesla valuation for 2023-2025).
- The AI monitor reads one filing and can miss facts; it never uses an answer it cannot quote.
