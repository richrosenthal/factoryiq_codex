# FactoryIQ — AI Manufacturing Intelligence Assistant

A local, working manufacturing intelligence prototype: reconciled production KPIs, transparent investigation signals, a grounded question interface, and a business-value calculator. **All manufacturing data is synthetic.** No employer data, credentials or paid services are required.

## Executive summary

Manufacturing teams often spend time reconciling inspection exports and explaining which quality problems deserve attention. FactoryIQ provides a consistent denominator, makes costly patterns visible, and links engineering investigation to a testable business case. It supports decisions; it does not diagnose root cause or control equipment.

The prototype combines a manufacturing dashboard, a grounded intelligence assistant and an ROI calculator to help engineers prioritize scrap and rework investigations and estimate potential cost avoidance and analysis capacity. These are illustrative opportunities, not demonstrated savings. Codex assisted development of the Python/Streamlit prototype, synthetic-data generator, automated tests and documentation; explicit KPI formulas, reproducible fixtures and human review remain the basis for evaluating its output.

The offline assistant uses deterministic intent matching and structured templates, not a generative AI model. Optional LLM mode classifies question intent only; the same local calculation and response code supplies every numerical answer. The analytics are statistical screening rules, not trained machine learning.

## Application screenshots

Actual application captures using the canonical seed-42 synthetic dataset, with external LLM mode disabled.

**Manufacturing dashboard** — weighted production and quality KPIs with a daily trend.

![Manufacturing dashboard showing synthetic production KPIs and first-pass yield](docs/images/manufacturing-dashboard.jpg)

**Intelligence assistant** — a verified answer with evidence, reporting scope and limitations.

![Offline intelligence assistant answering which production line has the highest scrap rate](docs/images/intelligence-assistant.jpg)

**ROI calculator** — hypothetical improvement inputs and annualized value; results are scenario estimates.

![ROI calculator showing hypothetical inputs, value and payback using synthetic costs](docs/images/roi-calculator.jpg)

## Portable setup (Python 3.11+)

Install Python 3.11 or newer and Git. Clone the repository, create a local virtual environment and install the dependencies. On macOS or Linux:

```bash
git clone https://github.com/richrosenthal/factoryiq_codex.git
cd factoryiq_codex
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

On Windows PowerShell, use the same clone and `cd` commands, then run the virtual environment's Python directly (activation is optional):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [FactoryIQ locally](http://127.0.0.1:8501) after starting the server. Stop it with Ctrl+C. If port 8501 is occupied, use `--server.port 8502` and open `http://127.0.0.1:8502`.

The portable requirements use compatible ranges. `requirements-lock.txt` records the exact packages installed for validation on macOS ARM / Python 3.14.6; it is an environment snapshot, not a guarantee of cross-platform or older-Python compatibility. Python 3.11 and Windows were not exercised here. See the [validation record](docs/validation.md) for actual checks.

The app generates its SQLite database automatically on first launch. `python -m src.data_generator` explicitly regenerates the synthetic DB and CSVs, replacing those generated artifacts. Restart the app after regeneration because data is cached. No uploads or company-data ingestion are implemented.

## Demonstration flow

1. **Performance:** inspect 90 days of volume, FPY, scrap, rework, costs, downtime, Pareto, area yield, equipment defects and shift performance.
2. **Investigation queue:** review EQ-11, L03 drift, the Coating improvement and high-cost defects. Expand threshold settings to show how screening works.
3. **Ask FactoryIQ:** select “Which production line has the highest scrap rate?” or ask about top defects, low yield, trends, equipment, shifts, priorities or scrap savings.
4. **Business value:** adjust reductions, monthly engineering hours, labor rate and costs; explain assumptions and payback.
5. **Methods & trust:** show denominators, filter scope, limitations and deployment boundaries.

## Data and KPI contract

The fixed seed is 42. Dates are **September 9–December 7, 2026**, inclusive: 4,320 batches, eight areas, 16 lines and inspection systems, three shifts, four products and six primary defect categories. Each line is paired with one equipment identifier and one inspection system. This makes line/equipment comparisons intentionally confounded.

Each batch satisfies `inspected = first-pass accepted + reworked + scrapped`. Reworked units represent recovered final dispositions; they cannot also be scrapped. Every rejected unit is assigned exactly one primary defect. This simplification is documented; real units can have several defect observations and rework attempts, which would need separate event and disposition records.

| KPI | Calculation | Denominator / interpretation |
|---|---|---|
| Production volume | Sum inspected units | Unique original inspection units, excluding repeat inspections |
| First-pass yield | Sum first-pass accepted / sum inspected | All inspected units in operational selection |
| Scrap rate | Sum scrapped / sum inspected | Same denominator |
| Rework rate | Sum reworked / sum inspected | Same denominator |
| Defect rate | Sum (scrapped + reworked) / sum inspected | Distinct primary defective units; `1 − FPY` |
| Scrap cost | Sum scrap units × unit scrap cost | USD, modeled material/conversion value |
| Rework cost | Sum rework units × unit rework cost | USD, modeled direct recovery labor/consumables |
| Quality cost | Scrap cost + rework cost | Two mutually exclusive dispositions |
| Downtime | Sum minutes / 60 | Equipment hours; parallel equipment hours are additive |
| Rolling FPY | Trailing seven-calendar-day accepted / inspected | Ratio of sums, not average of daily percentages |
| Defect Pareto | Count by primary category; cumulative selected count / total selected defect count | Defects in selected attribution scope |

Zero-production rates are undefined and displayed as N/A. This is not OEE: planned time, ideal cycle time and availability/performance denominators are not modeled.

Dates, area, line, equipment and shift filter the full production cohort. **The category filter affects attribution charts, top defects and defect-cost priorities only**; it does not remove accepted units or alter the headline production rates, equipment rate rankings, or ROI baseline. Each answer repeats this scope. Empty sidebar multiselects mean “all.” Internally the filter API distinguishes `None` (all) from `[]` (none).

## Architecture

```mermaid
flowchart LR
    G[Fixed-seed synthetic generator] --> V[Reconciliation validation]
    V --> DB[(SQLite: production + defects)]
    DB -->|Static read-only SELECTs| F[Operational filters]
    F --> A[pandas weighted KPIs]
    F --> D[Defect attribution filters]
    A --> I[Threshold and baseline screens]
    D --> I
    A --> U[Streamlit + Plotly]
    I --> U
    A --> R[ROI scenarios]
    R --> U
    Q[User question] --> M[Offline intent matching]
    Q -. Explicit opt-in: question only .-> L[OpenAI intent enum]
    M --> T[Local response templates]
    L --> T
    A --> T
    D --> T
    T --> U
```

See [architecture and data dictionary](docs/architecture.md), [validation](docs/validation.md), and [production roadmap](docs/production_roadmap.md).

## Optional OpenAI mode

Disabled by default. No OpenAI SDK is required: a small standard-library HTTPS client calls the Responses API. Use an approved model with structured-output support available to your account; no model access is assumed. Configure these variables **in the environment of the terminal that starts Streamlit**, then restart the server:

| Variable | Value for optional external classification |
|---|---|
| `FACTORYIQ_ENABLE_LLM` | `true` (default: disabled) |
| `OPENAI_MODEL` | Your approved model ID |
| `OPENAI_API_KEY` | Your API key, kept outside version control |

[`.env.example`](.env.example) contains placeholders only and is a configuration reference; `.env` files are **not automatically loaded**. No environment configuration is needed for the offline demo. Never commit keys. Enable “Use external LLM to classify questions” in the assistant tab after configuration. Only the current question and fixed intent schema leave the computer; dataset rows, metrics and chat history are not sent. Question text can itself contain sensitive information: use synthetic questions only. API charges may apply.

The model can select an allowlisted intent; it cannot generate displayed statistics, execute SQL, change the database, call tools or control equipment. Strict enum validation, incomplete/refusal handling and a 20-second timeout fall back to offline templates. `store=false` is requested; it is not a blanket promise about provider retention, compliance or residency. Misclassification remains possible, and supported question scope stays deliberately narrow. Live API integration was not exercised with a real key; mocked tests cover request and fallback behavior.

Implementation reference: [OpenAI Structured Outputs documentation](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses), consulted December 8, 2026.

## Business value and boundaries

The ROI calculator annualizes the selected costs using `cost / selected calendar days × 365`. It adds hypothetical avoided scrap, avoided rework and separate reporting/analysis capacity. Engineering hours must exclude direct rework labor already counted in rework cost. Downtime, throughput and FPY gains are not added again. Capacity value is not necessarily cash savings. The UI documents net savings, payback and first-year ROI, including undefined cases.

FactoryIQ is **not production validated, enterprise ready, or claimed to be ITAR compliant**. It has no authentication, RBAC, enterprise audit log or live MES integration. Bind it to localhost. Real deployment requires appropriate security, IT, legal, export-control and operational approvals; classification and approved-tool decisions belong to those owners. See the roadmap for access control, IP protection, human review, governance, validation, monitoring and integrations.

