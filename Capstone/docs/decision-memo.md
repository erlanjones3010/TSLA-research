# Decision Memo — Should Meridian Hold Tesla? (Integrated System)

**AI use:** I used Claude and Codex to help build and debug this system; its AI component uses Purdue GenAI Studio (Llama 3.3 70B) to read Tesla's 10-Q. The analysis and the decision are my own. Full AI-use record: `docs/validation-and-ai-use.md`.

**Education, not investment advice.**

**To:** Meridian Investment Committee  **Mandate:** Lab 13 (CPI + 4% = 6.5%, 7-year horizon, annual rebalancing, issuer limit 8%)  **As of:** 2026-09-30 (10-yr yield 5.26%, TSLA $354.81)

## My recommendation
**1. Action — Do not add Tesla.** Do not add Tesla to the portfolio. Keep its weight at 0% unless the price drops below $11.39 in the base case or $27 in the upside case.

**2. The system — Approve.** I would approve the system because it uses the same inputs, checks AI responses, and follows Meridian's investment rules. It cannot predict Tesla's future stock price or guarantee the success of its self-driving technology. It also has limited historical data.

## What the system shows
| | Result |
|---|---|
| Tesla value (Project 1 model at the shared 10-yr yield) | DOWNSIDE $6.75 · BASE $15.91 · UPSIDE $37.11 vs price $354.81 |
| Tesla expected return, price moving to value over 5 years | BASE −39.4%/yr (DOWNSIDE −48.9%, UPSIDE −28.2%); cost of equity 12.8% |
| Meridian's decision with Tesla allowed (≤ 8%) | **0% Tesla**; SGOV 35% · VCIT 25% · SPY 40%; expected 6.58%, volatility 5.6% |
| When Tesla would enter | Expected return above ~21%: a price below **$11.39** (BASE) or **$26.55** (UPSIDE) |
| Forced 5% Tesla sleeve | Expected return 6.58% → 4.15% (misses 6.5%); volatility 5.6% → 6.7%; worst 12-month loss 10.1% → 13.1% (S9 limit 10%) |
| AI monitor (Q3 2026 10-Q) | Energy storage 36.0 GWh through Q3 vs 43.8 BASE pace (−18%); capex "in excess of $20B" vs model $20.5B; Robotaxi/Cybercab launched, no revenue figure. Project 1 initiate conditions: not met. AI-adjusted BASE value $14.16 |
| Cross-component check | Project 1 used a 4.79% risk-free rate, Meridian's point-in-time yield is 5.26% (47 bp apart): the system re-values Tesla at one shared yield |

## Range, assumptions and sensitivities
**Range, not a point:** Tesla's value runs **$6.75 to $37.11** across the Project 1 scenarios against a **$354.81** price, so the expected return is **−28% to −49% a year**. Tesla would enter Meridian only at a price of roughly **$5 to $27**. The Tesla weight is **0% in every case tested below**.

**Material assumptions:** the price moves to the DCF value over 5 years; Tesla's cost of equity = shared 10-yr yield + 1.83 × 4.14%; Tesla's risk and correlation come from 2021-2026 monthly returns; the Lab 13 rules hold (6.5% objective, 8% issuer cap, 25% turnover).

| Change (all else at base) | Tesla value (scenario used) | Tesla expected return | Tesla weight | Enters below |
|---|---|---|---|---|
| Base case (yield 5.26%, beta 1.83, ERP 4.14%, 5 years) | $15.91 | -39.4% | 0% | $11.39 |
| Shared yield 4.79% (Project 1's rate) | $16.54 | -39.1% | 0% | $13.43 |
| Shared yield 6.26% (+1 point) | $14.78 | -39.7% | 0% | $6.47 |
| Beta 1.5 | $17.94 | -38.6% | 0% | $12.07 |
| ERP 5.5% | $13.47 | -40.1% | 0% | $10.74 |
| Horizon 3 years | $15.91 | -59.9% | 0% | $13.02 |
| UPSIDE scenario fed to Meridian | $37.11 | -28.2% | 0% | $26.55 |

## What the system cannot establish
- Whether Tesla's price will move to the DCF value within 5 years.
- Tesla's autonomy economics: the 10-Q discloses a launch, not revenue.
- Future risk and correlation beyond the 2021-2026 history.
- Anything the 10-Q does not say; the AI monitor rejects answers it cannot quote.

## Main risk
The risk of my recommendation is missing a Tesla rally. Meridian is an endowment with a return target and a loss limit, so I'd rather miss a rally than break the rules for a stock that's priced far above its value.

## Triggers that would reverse it
I would reconsider my decision if Tesla's price drops below the entry price, energy storage grows faster than expected, Robotaxi starts making significant revenue, or Treasury yields fall enough to improve Tesla's value.

## Committee ask
I want the committee to approve 35% SGOV, 25% VCIT, 40% SPY, and 0% Tesla as the target for the December rebalance. I also want the committee to approve the system as a tool to help make investment decisions.

## AI use and checks
Named tools, the GenAI Studio component, its guard, the challenged AI output and the Locked Changed-Input Record are in `docs/validation-and-ai-use.md`.
