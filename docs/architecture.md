# Architecture and data contract

## Deliberately small components

| Module | Responsibility |
|---|---|
| `data_generator.py` | Fixed-seed scenarios, primary-defect allocation, reconciliation validation, generation CLI |
| `database.py` | Write generated facts; load them with static SQL using SQLite read-only mode |
| `analytics.py` | Operational/category filters, ratio-of-sums KPIs, group summaries, calendar rolling windows |
| `insights.py` | Minimum-sample gates, adjacent and early-baseline comparisons, equipment peer screens, defect costs |
| `assistant.py` | Intent matching, supported examples, grounded templates, scope/date/limitations |
| `llm.py` | Optional external intent classifier returning an allowlisted enum; offline fallback |
| `roi.py` | Annualization, gross/net value, payback and first-year ROI |
| `app.py` | Presentation and Streamlit session state; cached database load; no arbitrary SQL |

## Fact tables

`production`: one row per day × inspection system × shift. Primary key: `batch_id`.

- `timestamp`: naive simulated local calendar timestamp at 06:00, 14:00 or 22:00. Shift 3 belongs to its start date. Production time zones and daylight-saving transitions are not modeled.
- `area`, `line`, `equipment`, `inspection_system`, `shift`, `product`: categorical dimensions.
- `units_inspected`, `first_pass_accepted`, `reworked_units`, `scrapped_units`: nonnegative integer unit counts.
- `cost_per_scrapped_unit`, `cost_per_reworked_unit`: synthetic USD unit assumptions by product, fixed over time.
- `scrap_cost`, `rework_cost`: extended costs calculated at batch grain.
- `downtime_minutes`: equipment downtime attributed to that batch/shift; not automatically monetized.

`defects`: one row per batch × primary defect category. Unique key: `(batch_id, defect_category)`. Zero-count categories are retained to make the category taxonomy stable.

- `defective_units = scrapped_units + reworked_units`.
- Each row has separate scrap/rework counts and costs; these reconcile back to its production batch.
- Counts represent primary defective units, not the total number of all possible defect observations.
- Joining six defect rows to one batch and then summing production would multiply its volume by six. The implementation never does this: production KPIs use the production fact; defect charts join only identifier dimensions with `many_to_one` validation.

`metadata`: generator version, synthetic flag and default seed. The CLI generates the canonical dataset. This table is basic provenance, not an audited data lineage system. Manually altered databases are outside the supported demo workflow.

## Injected scenarios

| Pattern | Injection | Intended demonstration |
|---|---|---|
| Gradual general FPY decline | Failure probability rises by 0.00013 per day | Weighted trends and aggregation can mask local changes |
| L03 deterioration | Additional failure probability rises by 0.0011 per day | Longer-horizon baseline screening |
| EQ-11 elevated scrap | Higher failure probability and 70% scrap share among failures | Equipment prioritization; not a causal diagnosis |
| Alignment Shift 3 issue | Added failure probability and alignment defect weight | Stratification by area and shift |
| Coating improvement | Probability drops at day 45, October 24 | Before/after observation, with causal limitations |

Equipment, line and inspection system have a one-to-one mapping. Product is randomly mixed across batches and unit costs differ. Do not infer a separable equipment or product effect from an aggregate association.

## Screening rules

Default unit gate: 1,000 per screened group. Trend windows also require seven production days. Adjacent windows are the latest 14 calendar days and preceding 14 calendar days, anchored on the latest observed selected production date. First-window comparisons are added when the selection is sufficiently longer, using non-overlapping early/latest windows and the same sample gates.

- Area FPY below 95%: review signal.
- Line defect increase of at least 1.5 percentage points: review signal.
- Site/area yield change of at least one percentage point: adjacent-window screen. Longer-horizon site FPY is also reported descriptively even below that threshold.
- Equipment scrap at least 1.5× the rate of the other selected equipment, and at least 0.5 percentage points higher: review signal. Peer production must also meet the unit gate.
- Highest selected primary-defect cost: investigation priority, not predicted savings.

These thresholds are demonstration assumptions, not process-specific validated limits. The screens do not adjust for multiple comparisons, serial correlation, clustering, or product mix. They are not SPC control limits, significance tests, trained ML or causal inference. Small samples are flagged; absence of an alert does not prove stability.

## Boundaries and failure behavior

No production database credentials, freeform SQL, model-generated SQL, arbitrary file uploads or machine-control path. The DB is generated only when missing or through the explicit CLI. After load, calculations operate on validated dataframes. Invalid facts raise errors rather than continuing with wrong metrics. Corrupt or outdated data should be regenerated explicitly and the app restarted; there is no schema migration system.

Changing filters/thresholds/mode clears chat history. Every answer includes a reporting period, scope, action and limitations. Unknown questions are declined with supported alternatives. Optional LLM output only selects a template. Offline calculations remain available after provider timeouts, invalid responses, missing configuration or unsupported models.
