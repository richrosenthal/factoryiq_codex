# Validation record

## Executed environment and results

Validated December 8, 2026 on macOS ARM with Python **3.14.6**, Streamlit **1.68.0**, pandas **3.1.2**, NumPy **2.5.5**, Plotly **6.9.0**, pytest **9.2.0**, and standard-library SQLite. Exact installed packages are recorded in `requirements-lock.txt`.

Executed from the repository:

```text
../.venv/bin/python -m src.data_generator
Generated 4,320 batches and 25,920 defect records

../.venv/bin/python -m pytest -q
...................................................                      [100%]
51 passed in 1.62s
```

Earlier iteration: 48 tests passed before adding optional-classifier tests. The final 51-test run includes the analytics/assistant enhancements, classifier tests and final chat-layout refinement. Tests were actually executed; this is not a planned-test checklist.

Server launched successfully using:

```bash
../.venv/bin/python -m streamlit run app.py --server.port 8501 --server.headless true --server.address 127.0.0.1
```

The local health endpoint `http://127.0.0.1:8501/_stcore/health` returned **`ok`**. The browser rendered the title, 90-day scope, eight KPI cards, Plotly charts, tabs and controls. Streamlit AppTest exercised initial load, asking an example question, changing an area filter, clearing stale chat, adjusting the ROI input and handling a partially entered date range without exceptions. Browser verification supplements AppTest; no claim of exhaustive cross-browser or mobile testing is made.

The two-page printable interview PDF was generated, both pages rendered to images and visually inspected for readable text, alignment and clipping. The bundled Poppler font configuration emitted warnings during rendering but produced both complete pages; no PDF layout issue was observed.

## Manually verifiable fixture

| Batch | Inspected | First-pass | Rework | Scrap | Scrap/unit | Rework/unit | Downtime min |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 90 | 6 | 4 | $10 | $2 | 10 |
| 2 | 200 | 160 | 24 | 16 | $20 | $3 | 20 |
| Total | 300 | 250 | 30 | 20 | — | — | 30 |

- FPY = `250 / 300 = 83.3333%`, **not** `(90% + 80%) / 2`.
- Scrap rate = `20 / 300 = 6.6667%`; rework rate = `30 / 300 = 10%`; defect rate = `50 / 300 = 16.6667%`.
- Scrap cost = `4 × $10 + 16 × $20 = $360`.
- Rework cost = `6 × $2 + 24 × $3 = $84`; combined quality cost = `$444`.
- Downtime = `30 / 60 = 0.5` equipment hours.
- A 20% scrap reduction over this fixture period = `$360 × 20% = $72`, not an annual saving.

The ROI fixture uses a 365-day baseline with $36,500 scrap and $7,300 rework, 20%/50% reductions, 10 engineering hours/month at $50/hour, $12,000 implementation and $1,200 annual operating cost. Expected annual gross value is `$7,300 + $3,650 + $6,000 = $16,950`; net is `$15,750`; monthly gross is `$1,412.50`; payback is `12,000 / 1,312.50 = 9.142857 months`; first-year ROI is `31.25%`.

## Coverage

- Weighted first-pass yield, scrap/rework/defect rates, costs and downtime.
- Fixed-seed reproducibility, 90-day/area/system dimensions and all injected scenarios.
- Production and defect reconciliation; rejection of duplicate keys, orphan records, negative/nonfinite values and fractional unit counts.
- SQLite round trip with unchanged manually verified costs.
- Inclusive end dates; all supported operational dimensions; category attribution without denominator loss; explicit empty selections.
- Empty/zero-production rates and group summaries; weighted rolling metrics over calendar gaps.
- Eight supported assistant intents; quantitative answer assertions; period/action/limitations; unsupported questions and invalid savings percentages.
- Minimum sample sizes and insufficient-history behavior; EQ-11, L03 and Coating signals.
- ROI arithmetic, zero investment, nonpositive benefits, invalid percentages and nonfinite inputs.
- Optional LLM disabled/no-network behavior, allowlisted intent parsing, request data minimization and invalid/API-error offline fallback. All API responses in tests are mocked.
- Streamlit rendering and user interactions described above.

## Canonical synthetic baseline

| Measure | Seed 42, full 90 days |
|---|---:|
| Inspected units | 1,604,739 |
| First-pass accepted | 1,537,936 |
| Reworked units | 42,011 |
| Scrapped units | 24,792 |
| First-pass yield | 95.837142% |
| Scrap rate | 1.544924% |
| Rework rate | 2.617934% |
| Scrap cost | $1,811,034 |
| Rework cost | $463,060 |
| Equipment downtime hours | 685.3945 |

EQ-11/L11: 5,944 scrapped out of 99,710 inspected (5.96%), $457,895 scrap cost. L03 defect rate rises from 3.07% in the first 14 days to 12.18% in the last 14. Coating FPY rises from 92.40% to 97.81% across those windows. These are injected synthetic patterns, not measured employer performance.

## Known limitations and unexecuted checks

- No real company data, systems, inspection images, production decisions or business outcomes were validated.
- Live OpenAI authentication, model compatibility, quotas, charges and provider failure behavior were not exercised with a real API key. Local mocks validate the interface contract and fallback logic only.
- Python 3.11+, other operating systems, cross-browser behavior, accessibility compliance and concurrent production-scale loads were not comprehensively tested.
- Statistical screens are heuristics; no causal identification, validated control limits, multiple-comparison correction or predictive-model performance claims.
- Single primary defect per rejected unit; recovered rework and scrap are mutually exclusive. Real reinspection/disposition lifecycles need a richer schema.
- Equipment and line are paired; product mix is uncontrolled in group comparisons. A high rate alone cannot identify the responsible physical cause.
- The category filter intentionally leaves production-rate denominators and ROI baselines unchanged.
- Annualization assumes the selected calendar-period activity persists. The large synthetic volumes and illustrative project costs can produce very short payback; they are not a realistic quote or a commitment of achievable benefits.
- No authentication/RBAC, approved enterprise hosting, audit logging, live integrations, data migration system or compliance certification is included.

Before a production pilot, use the separate roadmap to establish approved data, representative validation, operating ownership and acceptance criteria.
