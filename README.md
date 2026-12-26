# CommerceIQ — E-Commerce Business Intelligence & Reporting System

**112,000 orders · 9 relational source files · PostgreSQL dimensional warehouse · native Power BI report**

CommerceIQ turns nine operational e-commerce datasets into a reproducible dimensional warehouse and four-page interactive business intelligence report. It demonstrates data validation, ETL, analytics SQL, DAX, customer segmentation and logistics analysis.

> **Data provenance:** Every record is original synthetic demonstration data generated with fixed seed 260126. No actual customer information or commercial company results are used. Amounts are INR; observation window: Jan 2024–Dec 2025.

![SQL-derived analytics preview, not a Power BI screenshot](docs/analytics_preview.svg)

## Verified results

| KPI | Result |
|---|---:|
| Total orders | 112,000 |
| Delivered orders | 105,438 |
| Cancelled orders | 5,507 |
| Delivered net merchandise sales | ₹1,451,937,892.75 |
| Gross profit | ₹385,980,832.64 |
| Gross margin | 26.58% |
| Average order value | ₹13,770.54 |
| Cancellation rate | 4.92% |
| Purchasing customers | 35,443 |
| Repeat customer rate | 76.55% |
| On-time delivery rate | 79.90% |
| Average delivery time | 5.77 days |
| Average review rating | 4.01 / 5 |

Computed by loading all 112,000 orders in the PostgreSQL 17.5 engine compiled to WebAssembly. All six Python tests passed; four SQL QA checks returned zero violations. Order-grain and line-grain sales reconcile exactly. Results, engine and monthly analysis: [verified_results.json](docs/verified_results.json).

## Architecture

~~~mermaid
flowchart LR
 A["Nine synthetic raw CSVs"] --> B["Python + pandas ETL and validation"]
 B --> C["Four dimensions and two facts"]
 C --> D["PostgreSQL warehouse"]
 C --> E["Curated CSV staging"]
 D --> F["SQL analytical views"]
 D --> G["Power BI semantic model / DAX"]
 E --> G
 G --> H["Sales | Products | Customers | Delivery"]
~~~

The Power BI project defaults to portable CSV import, and supports direct PostgreSQL import from the same warehouse. Separate facts prevent order totals being repeated per product line.

## Quick start

Download the source and the dataset ZIP from [CommerceIQ Releases](https://github.com/abhishektapshale21/CommerceIQ/releases). Extract the nine raw CSVs directly into data/raw/. Alternatively generate them locally; no Kaggle account or data API is required.

~~~powershell
git clone https://github.com/abhishektapshale21/CommerceIQ.git
cd CommerceIQ
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/generate_data.py
python src/etl.py
~~~

If PowerShell activation is restricted, use .venv\Scripts\python.exe instead. The generator writes the nine source files, so skip it if using the downloaded ZIP.

Start a local PostgreSQL instance (Docker is optional; the native installation procedure is explained in the guide):

~~~powershell
docker compose up -d postgres
python src/etl.py --dsn "postgresql://commerce:commerce_local_demo@localhost:5432/commerceiq"
docker compose exec postgres psql -U commerce -d commerceiq -c "SELECT * FROM commerce.v_kpis;"
~~~

The password above is a sample local-only demo value; do not reuse it for real systems. Run sql/analysis.sql and sql/quality_checks.sql from pgAdmin or psql.

## Power BI report

The native Power BI Project includes a TMSL model (model.bim) and four PBIR pages (29 visuals). Connect to the local warehouse:

~~~powershell
python src/build_semantic_model.py --postgres
~~~

Or import the prepared ETL CSVs with no running database:

~~~powershell
python src/build_semantic_model.py --data-dir (Resolve-Path .\data\bi).Path
~~~

Open **powerbi/CommerceIQ.pbip** in current Power BI Desktop. Set source parameters if required, enter local database credentials if using PostgreSQL, and Refresh. Four pages: Sales Overview, Product Performance, Customer Segmentation and Delivery Analytics. Each has slicers, DAX KPI cards and charts/tables. See [build guide](docs/build_guide.md), including manual reconstruction if a source format is unsupported.

**Verification boundary:** Microsoft's official Power BI report CLI performed schema-aware PBIR source validation: zero errors, zero warnings. This Linux environment cannot render Power BI Desktop or execute the DAX engine; the included SVG is a preview from verified SQL results, not a Desktop screenshot. The native project is provided for local refresh and validation, not a fabricated PBIX.

## Tests

~~~powershell
python -m pytest -q
npm install --no-save --no-package-lock @electric-sql/pglite@0.3.14
node tests/test_sql.mjs
~~~

SQL validation uses PostgreSQL compiled to WASM; compose.yaml targets native PostgreSQL 16 and has not been run in this environment. Six staged tables have constraints and typed money. Quality checks reject duplicates, orphan records, bad dates and reconciliation differences.

## Project map

| Path | Purpose |
|---|---|
| src/generate_data.py | Original nine-table synthetic data generator |
| src/etl.py | Validations, two fact grains, CSV export and PostgreSQL COPY |
| sql/ | Warehouse schema, views, analysis and QA queries |
| powerbi/ | Native source report and semantic model |
| docs/ | Step-by-step tutorial, data dictionary, metrics, DAX, 25 Q&A |
| tests/ | Python and PostgreSQL integration tests |

## Business observations

- Electronics represented approximately 71% of net delivered revenue; Fashion had greater unit volume.
- Mobile App accounted for ₹82.26 crore in net revenue; investigate acquisition cost before changing budgets.
- RoadExpress delivered on time 64.79% vs SwiftShip 85.77%; investigate equivalent lanes.
- Late shipments' ratings averaged 2.92 vs 4.29 on-time; this is an association in designed synthetic data, not evidence of causality.

Read [business insights](docs/business_insights.md) and rehearse [25 interview questions](docs/interview_qa.md). Do not misrepresent synthetic data as real sales.

## Limitations

This is a reproducible teaching warehouse. It omits returns/refunds, taxes, true shipping costs, inventory and marketing attribution; "gross profit" is merchandise sales less item cost, not operating profit. Sales time analysis groups delivered transactions by order date (not accounting recognition date). Real-world deployment needs source freshness, access controls, incremental loads, SCDs, actual data validation and Desktop refresh verification.
