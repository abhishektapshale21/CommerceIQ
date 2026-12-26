# Build CommerceIQ step by step

## 1. Download and inspect the data

1. Clone/download the repository and extract to e.g. C:\CommerceIQ.
2. Download **CommerceIQ-synthetic-dataset.zip** from [Releases](https://github.com/abhishektapshale21/CommerceIQ/releases). Extract exactly nine CSVs into data/raw/. If the download isn't available, the deterministic generator reproduces them with the same seed.
3. Open a CSV in Excel or VS Code. Read [data dictionary](data_dictionary.md). Understand order grain vs line grain: order_id unique in orders, repeated in order_items. Foreign keys connect customers, categories, products, sellers, payments, shipments and reviews.
4. Mark dates, numeric columns and intentionally missing fields before making joins. The raw source is synthetic, not private real-commerce data.

Install Python 3.11+, Git, [PostgreSQL for Windows](https://www.postgresql.org/download/windows/), and [Power BI Desktop](https://www.microsoft.com/en-us/download/details.aspx?id=58494). Docker is optional.

## 2. Create Python environment

~~~powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# If you did not download the dataset:
python src/generate_data.py
~~~

If activation is prohibited, run .venv\Scripts\python.exe directly. The generator uses fixed seed 260126 and checks its date bounds. No external data API is needed.

## 3. Run and understand ETL

Read src/etl.py: raw_read() extracts and checks column schema; validate() checks keys, missingness, chronologies, payments and shipment/review cardinality; model() creates the six-dimensional tables, calculates delivered-only sales/cost/profit, and aggregates the data exactly once at order grain; write() outputs six curated CSVs; load_postgres() loads typed tables using COPY in a transaction. Test locally:

~~~powershell
python src/etl.py
python -m pytest -q
~~~

Check data/bi/quality_report.json. Expected fact_order 112,000 rows; fact_line 165,051. A duplicate should produce a QualityError. When experimenting, work on a **copy** of source files and use --raw path rather than changing your original download.

## 4. Create local PostgreSQL

### Native installation (if Docker isn't available)

Install PostgreSQL and pgAdmin; choose your local administrator password, use host localhost and port 5432 unless occupied. In pgAdmin, connect as local admin; create a login role named commerce and database commerceiq owned by it. GUI menus Login/Group Roles and Databases can do this. Alternatively execute separately:

~~~sql
CREATE ROLE commerce LOGIN PASSWORD 'replace_with_local_password';
CREATE DATABASE commerceiq OWNER commerce;
~~~

Use your own passwords; never commit actual credentials. Use the database owner role to create the demo schema, not a production superuser.

### Docker alternative

~~~powershell
docker compose up -d postgres
docker compose ps
~~~

The compose file binds localhost only and uses a local sample password. Use only one server on port 5432. Load the six tables:

~~~powershell
python src/etl.py --dsn "postgresql://commerce:commerce_local_demo@localhost:5432/commerceiq"
~~~

For the native setup substitute your own password and URL-encode special characters. ETL reloading truncates **only the six named commerce tables**; do not point it at production. The schema defines PostgreSQL numeric money, keys, checks, and indexes.

## 5. Run SQL analytics

From pgAdmin Query Tool in commerceiq or psql, run sql/analysis.sql:

~~~sql
SELECT * FROM commerce.v_kpis;
SELECT * FROM commerce.v_monthly_growth ORDER BY month;
SELECT * FROM commerce.v_category_performance ORDER BY net_sales_inr DESC;
SELECT * FROM commerce.v_customer_segments;
SELECT * FROM commerce.v_delivery_service WHERE delivered_orders>=100 ORDER BY on_time_pct;
SELECT * FROM commerce.v_review_by_delivery;
~~~

Try building views yourself: group monthly sales by date dimension, join product and line facts, aggregate orders per customer, create CASE behavior groups, and calculate carrier on-time counts. LAG supplies previous-month sales; NTILE splits RFM values into quintiles.

Run sql/quality_checks.sql. Every violation count should be 0. Verify both facts' sales:

~~~sql
SELECT (SELECT SUM(net_sales) FROM commerce.fact_order) order_grain,
       (SELECT SUM(net_sales) FROM commerce.fact_line) line_grain;
~~~

Both should yield **1451937892.75**. Multi-line orders can double-count order totals when joins are made at the wrong grain. Separate facts solve that.

## 6. Import into Power BI

The checked-in PBIP files contain a Power Query model, relationship metadata, DAX measures and four report pages. Desktop rendering and DAX execution were not tested in the build environment. Source validation succeeded with zero errors/warnings.

**Direct PostgreSQL import:**

~~~powershell
python src/build_semantic_model.py --postgres
~~~

Open powerbi/CommerceIQ.pbip in current Power BI Desktop. If the file format is not recognized, update Desktop; enable the PBIP/enhanced report format options when applicable, then restart. Use Transform Data > Manage Parameters to set DbServer (localhost:5432) and DbName (commerceiq). Enter your local database credentials and Refresh. This uses **Import**, not DirectQuery; the data is loaded into the model.

**Portable CSV alternative:**

~~~powershell
python src/build_semantic_model.py --data-dir (Resolve-Path .\data\bi).Path
~~~

Open PBIP and Refresh. The generator writes an absolute folder path before the report opens. Manage Parameters can update DataFolder. Do not rerun the model generator after making manual semantic-model edits without saving a copy. If your Desktop version does not support PBIP/PBIR, use a new blank PBIX and manual import of the same six tables from PostgreSQL or Text/CSV.

## 7. Set relationships, DAX and report

Create one-to-many single-direction relationships dim_date[date_key] → both fact date keys, dim_customer[customer_id] → both fact customer keys, dim_product[product_id] → fact_line, dim_seller[seller_id] → fact_line. Mark dim_date as date table based on the actual date column. Avoid fact-to-fact relationships. Use [the DAX catalogue](dax_measures.md) to create measures in the indicated tables if reconstructing manually.

~~~dax
Net Sales = SUM('fact_order'[net_sales])
Delivered Orders = CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[order_status] = "Delivered"))
Average Order Value = DIVIDE([Net Sales], [Delivered Orders])
Product Net Sales = SUM('fact_line'[net_sales])
~~~

For the delivery rating chart use calculated column Delivery Timeliness = IF(ISBLANK('fact_order'[is_on_time]), "Not delivered", IF('fact_order'[is_on_time]=1,"On time","Late")). Data model includes it.

| Page | Slicers | KPI and charts |
|---|---|---|
| Sales Overview | Year, state | Net sales, orders, AOV, margin, cancellation; monthly trend and channel bars |
| Product Performance | Year, category | Product sales/profit/margin, units; category bar, detail table |
| Customer Segmentation | Year, state | Buying customers, repeat buyers/rate, AOV; behavior segment and state bars |
| Delivery Analytics | Year, carrier | On-time rate, delivery days, rating, delivered orders; carrier rates, ratings by timeliness, state/carrier table |

Use month YYYY-MM on line chart. Filter categories only with line-grain measures. Repeat customer rate responds dynamically; RFM behavior classification is fixed at 2025-12-31. Use slicers or click chart bars to filter related visuals.

## 8. Validate Desktop and demo

With all slicers cleared, expect 112,000 orders, sales ₹1,451,937,892.75, gross margin 26.58%, AOV ₹13,770.54. Customers 35,443 and repeat 76.55%. Delivery 105,438 delivered; on time 79.90%; mean days 5.77, review rating 4.01. Year 2024 sales ₹633,182,763.35 versus 2025 ₹818,755,129.40. Electronics category sales ₹1,031,623,923.95. RoadExpress on-time 64.79%.
Save as PBIP/PBIX after successful local refresh. Publishing to Power BI service is optional and may involve licensing or account requirements; no paid deployment is needed.

Read [business findings](business_insights.md), then rehearse [25 questions](interview_qa.md). Explain synthetic provenance honestly, demonstrate a SQL integrity query and a report slicer, and describe future improvements rather than claiming production results.
