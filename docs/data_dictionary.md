# Data dictionary and KPI definitions

Original synthetic data, seed **260126**, observation cutoff **2025-12-31**, INR amounts with two decimals.

## Nine source datasets and relationships

| Source / rows | Grain and key | Fields / foreign keys |
|---|---|---|
| customers / 39,200 | registered customer / customer_id | joined_on, state, city, segment |
| categories / 8 | category / category_id | category_name |
| products / 640 | product / product_id | category_id → categories, product_name, unit_cost, list_price |
| sellers / 100 | seller / seller_id | seller_name, seller_state |
| orders / 112,000 | checkout / order_id | customer_id → customers, order_date, order_status, channel |
| order_items / 165,051 | line / (order_id,line_no) | order_id → orders; product_id → products; seller_id → sellers; quantity, unit_price, discount_amount, shipping_charge |
| payments / 112,000 | one payment record per order / payment_id | order_id → orders unique, payment_method, installments, paid_amount |
| shipments / 106,126 | one dispatched shipment / shipment_id | order_id → orders unique, promised_date, shipped_date, delivered_date nullable, carrier |
| reviews / 74,676 | optional delivered-order review / review_id | order_id → orders unique, rating 1–5, review_date |

Missing reviews are intentional, not rating zero. Cancelled/processing orders lack shipments; dispatched but undelivered orders lack delivery dates. Payments include shipping and may be recorded before delivery. Cancelled payments = 0 in this demo. Discount amount is total per line. All customer and merchant records are fictional.

## Dimensional warehouse

- dim_date: 731 daily dates (date_key integer YYYYMMDD, date, year, month_num, month YYYY-MM, quarter).
- dim_customer: 39,200 registered-customer entries with join date, geography and account segment.
- dim_product: 640 product rows, category attributes denormalized from categories.
- dim_seller: 100 sellers.
- fact_order: 112,000 checkout rows; one payment, shipping and review context per row; measures use order grain.
- fact_line: 165,051 checkout-line rows; product and seller references; quantity, unit price, line discount, shipping, delivered-only net sales, cost, profit.

~~~mermaid
erDiagram
 DIM_DATE ||--o{ FACT_ORDER : order_date_key
 DIM_DATE ||--o{ FACT_LINE : order_date_key
 DIM_CUSTOMER ||--o{ FACT_ORDER : customer_id
 DIM_CUSTOMER ||--o{ FACT_LINE : customer_id
 DIM_PRODUCT ||--o{ FACT_LINE : product_id
 DIM_SELLER ||--o{ FACT_LINE : seller_id
~~~

Power BI uses single-direction dimension-to-fact relationships, not a fact-to-fact relationship. SQL enforces fact_line.order_id FK separately. Product/category filters affect line measures only.

## Metrics

| Metric | Definition |
|---|---|
| Total orders | count of fact_order rows, all statuses |
| Delivered orders | count where order_status = Delivered |
| Cancellation rate | cancelled / all orders |
| Gross merchandise | quantity × price before discounts or shipping |
| Net merchandise | gross minus line discounts |
| Net sales | net merchandise only on delivered lines, excludes shipping/taxes; by order date |
| Gross profit / margin | delivered sales minus delivered item cost; margin = profit/sales |
| AOV | delivered sales / delivered orders |
| Purchasing customers | distinct with at least one delivered order in selected scope |
| Repeat customer rate | distinct purchasers with at least two delivered orders / all purchasing customers |
| RFM-style behavior snapshot | recency from 2025-12-31, frequency delivered orders, monetary delivered sales. Loyal = ≥3 orders and recency ≤90 days; Lapsed = recency >180; One-time = frequency 1; Returning = remaining purchasing customers |
| On-time delivery rate | delivered on/before promised date / delivered orders only |
| Average delivery days | average delivery date − order date, delivered only |
| Review rating | mean nonnull reviews; no missing-value imputation |
| Category orders | distinct order IDs within category; not additive across categories |
| YoY growth | (current period delivered sales − prior-year equivalent) / prior-year sales |

The RFM classification is fixed at cutoff; DAX repeat rate responds dynamically to filters. Quality gate rejects invalid data, rather than silently dropping rows. SQL constraints and QA recheck it.
