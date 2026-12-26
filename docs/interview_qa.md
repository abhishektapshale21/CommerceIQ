# Top 25 CommerceIQ interview questions and answers

These answers are a learning aid. Reproduce and understand each step before presenting the work independently.

**1. Explain CommerceIQ in 60 seconds.**  
An e-commerce BI demonstration using nine relational synthetic datasets and 112,000 orders. Python/pandas validates and transforms data into six dimensional reporting tables, PostgreSQL stores it and computes reusable SQL views, and a four-page Power BI project uses DAX for sales, product, customer and delivery analytics.

**2. What problem does it solve?**  
Operational data is spread across product, customer, payment and shipment files. Reusable validated tables and metrics avoid inconsistent manual spreadsheets and support business decisions.

**3. What is the dataset?**  
Original synthetic e-commerce data, seed 260126, 2024–2025. 112,000 orders, 165,051 lines, 39,200 customers, 640 products, 100 sellers, eight categories, 112,000 payments, 106,126 shipments, 74,676 reviews. No actual customer records.

**4. Why use synthetic data?**  
It is reproducible, has no private customer information, and allows technically realistic integrity and reporting demonstrations. It cannot support actual market conclusions.

**5. Explain keys and relationships.**  
orders.order_id is unique; order_items uses composite key (order_id,line_no). All items reference valid products/sellers/orders; products reference categories; orders reference customers; payments, shipments, reviews reference an order.

**6. What is ETL?**  
Extract source CSVs; transform by validating schema, keys, dates, payments and building dimensions/facts; load via CSV export and PostgreSQL COPY transaction.

**7. OLTP vs OLAP?**  
OLTP prioritizes transactional writes and normalized operational data. OLAP supports aggregation and reporting over historical data. The raw files model operational entities; the reporting warehouse is OLAP.

**8. Why a star schema and two fact tables?**  
One order fact for order-level and delivery metrics; one line fact for product/quantity metrics; four conformed dimensions. Wrong-grain joins would double-count totals on multi-line orders.

**9. How do you handle duplicates, nulls and data quality?**  
Reject duplicate/foreign-key violations, invalid dates, discount or payment differences. Legitimately missing shipment/review fields stay null; they're not replaced with zero. PostgreSQL constraints revalidate.

**10. Explain net sales and gross profit.**  
Delivered merchandise sales = quantity × unit price minus line discount; cancelled, shipped and processing orders contribute zero delivered revenue. Gross profit = delivered sales minus item cost. No shipping fees/tax or operating expense included.

**11. Why aren't sales and paid amount equal?**  
Paid amount includes freight and may represent orders still in fulfillment. Net sales excludes freight and includes delivered merchandise only.

**12. How is double-counting prevented?**  
Aggregate lines once to order totals, attach one payment/shipment/review, separate grain measures, check both fact sales totals reconcile exactly to ₹1,451,937,892.75.

**13. Give a useful join query.**  
SELECT p.category_name,SUM(l.net_sales) FROM commerce.fact_line l JOIN commerce.dim_product p USING(product_id) GROUP BY p.category_name; it gives category contribution without repeating order totals.

**14. Where did you use window functions?**  
LAG provides previous month's sales for MoM growth; NTILE(5) assigns RFM quintiles. Segment labels use independent CASE conditions.

**15. Why PostgreSQL and NUMERIC?**  
Transactional COPY, FKs, checks, analytical SQL, indexes and Power BI connectivity. NUMERIC(14,2) avoids binary floating-point money errors in the warehouse.

**16. Power Query vs DAX?**  
Power Query imports/transforms the six tables at refresh. DAX measures calculate aggregated values within the user's report filter context.

**17. Measures vs calculated columns?**  
Measures respond to slicers and visual context. Calculated columns evaluate per row at refresh. The Behavior Segment column uses a fixed observation cutoff; repeat measures change with filters.

**18. Explain CALCULATE and DIVIDE.**  
CALCULATE changes filter context; KEEPFILTERS intersects existing filters. Delivered Orders filters orders to Delivered. DIVIDE safely handles zero denominators; AOV = DIVIDE([Net Sales],[Delivered Orders]).

**19. Explain RFM.**  
Recency is days since last delivered order at 31 Dec 2025, frequency counts delivered orders, monetary is delivered sales. SQL computes quintiles and explicit loyal/lapsed/one-time/returning business groups. It is rule-based segmentation, not ML clustering.

**20. Explain AOV and repeat customer rate.**  
AOV = delivered sales/delivered orders = ₹13,770.54. Repeat = customers with ≥2 delivered orders / purchasing customers = 76.55% for full two-year scope; not cohort retention.

**21. How do you measure delivery performance?**  
Delivered on/before promised date / delivered orders. Processing/cancelled/shipped without delivery aren't counted late. Default on-time rate 79.90%; average elapsed days 5.77.

**22. What are key findings?**  
Synthetic Electronics revenue ~71%; overall delivered sales ₹145.19 crore, margin 26.58%. RoadExpress SLA 64.79% vs SwiftShip 85.77%; late ratings 2.92 vs on-time 4.29. These reflect the generator and illustrate recommendations, not real-world causation.

**23. How do filters interact?**  
Date/customer dimensions filter both facts one way; product/seller only filter line fact. Use order measures for order KPIs and line measures for product visuals; avoid summing distinct category order counts.

**24. How was it tested?**  
Six Python tests passed; full PostgreSQL 17.5 compiled-to-WASM warehouse load succeeded, zero violations in four SQL quality checks, fact sales reconcile. Microsoft's official PBIR source validator returned zero errors and warnings. Power BI Desktop refresh/render/DAX execution was not run.

**25. What would you improve in production?**  
Incremental/idempotent ETL, orchestration, staging/quarantine, slowly changing dimensions, return/refund/inventory/campaign tables, delivery-date calendar, data lineage/freshness, credentials/RLS/security, actual data and Power BI refresh tests, and controlled experimentation.
