-- Operational outcomes are measured as of 2025-12-31 in the synthetic demo.
CREATE OR REPLACE VIEW commerce.v_kpis AS
WITH c AS (
 SELECT customer_id,COUNT(*) AS delivered_orders
 FROM commerce.fact_order WHERE order_status='Delivered' GROUP BY customer_id
)
SELECT COUNT(*) AS orders,
 COUNT(*) FILTER (WHERE order_status='Delivered') AS delivered_orders,
 COUNT(*) FILTER (WHERE order_status='Cancelled') AS cancelled_orders,
 SUM(net_sales) AS net_sales_inr,
 SUM(gross_profit) AS gross_profit_inr,
 ROUND(SUM(gross_profit)/NULLIF(SUM(net_sales),0)*100,2) AS gross_margin_pct,
 ROUND(SUM(net_sales)/NULLIF(COUNT(*) FILTER (WHERE order_status='Delivered'),0),2) AS aov_inr,
 ROUND(COUNT(*) FILTER (WHERE order_status='Cancelled')*100.0/NULLIF(COUNT(*),0),2) AS cancellation_pct,
 (SELECT COUNT(*) FROM c) AS purchasing_customers,
 ROUND((SELECT COUNT(*) FROM c WHERE delivered_orders>=2)*100.0/NULLIF((SELECT COUNT(*) FROM c),0),2) AS repeat_customer_pct,
 ROUND(AVG(is_on_time)*100,2) AS on_time_pct,
 ROUND(AVG(delivery_days),2) AS avg_delivery_days,
 ROUND(AVG(rating),2) AS avg_review_rating
FROM commerce.fact_order;

CREATE OR REPLACE VIEW commerce.v_monthly_sales AS
SELECT d.month,COUNT(*) AS total_orders,
 COUNT(*) FILTER(WHERE f.order_status='Delivered') AS delivered_orders,
 SUM(f.net_sales) AS net_sales_inr, SUM(f.gross_profit) AS gross_profit_inr,
 ROUND(SUM(f.net_sales)/NULLIF(COUNT(*) FILTER(WHERE f.order_status='Delivered'),0),2) AS aov_inr
FROM commerce.fact_order f JOIN commerce.dim_date d ON d.date_key=f.order_date_key
GROUP BY d.month;
CREATE OR REPLACE VIEW commerce.v_monthly_growth AS
SELECT *,ROUND((net_sales_inr-LAG(net_sales_inr) OVER (ORDER BY month))*100.0/
                    NULLIF(LAG(net_sales_inr) OVER (ORDER BY month),0),2) AS mom_sales_pct
FROM commerce.v_monthly_sales;

CREATE OR REPLACE VIEW commerce.v_product_performance AS
SELECT p.category_id,p.category_name, p.product_id, p.product_name,
 SUM(l.quantity) FILTER(WHERE order_status='Delivered') AS delivered_units,
 COUNT(DISTINCT l.order_id) FILTER(WHERE order_status='Delivered') AS product_orders,
 SUM(l.net_sales) net_sales_inr,SUM(l.gross_profit) gross_profit_inr,
 ROUND(SUM(l.gross_profit)/NULLIF(SUM(l.net_sales),0)*100,2) AS gross_margin_pct
FROM commerce.fact_line l JOIN commerce.dim_product p USING(product_id)
GROUP BY p.category_id,p.category_name,p.product_id,p.product_name;

CREATE OR REPLACE VIEW commerce.v_category_performance AS
SELECT p.category_name,SUM(l.net_sales) AS net_sales_inr,SUM(l.gross_profit) AS gross_profit_inr,
 SUM(l.quantity) FILTER(WHERE order_status='Delivered') AS units,
 COUNT(DISTINCT l.order_id) FILTER(WHERE order_status='Delivered') AS orders_with_category
FROM commerce.fact_line l JOIN commerce.dim_product p USING(product_id) GROUP BY p.category_name;
-- Order counts across categories are not additive because one order can span categories.

CREATE OR REPLACE VIEW commerce.v_customer_rfm AS
WITH a AS (
 SELECT customer_id, MAX(d.date) AS last_purchase,
  COUNT(*) AS frequency, SUM(net_sales) AS monetary
 FROM commerce.fact_order f JOIN commerce.dim_date d ON f.order_date_key=d.date_key
 WHERE order_status='Delivered' GROUP BY customer_id
), scored AS (
 SELECT *, DATE '2025-12-31'-last_purchase AS recency_days,
 NTILE(5) OVER (ORDER BY last_purchase,customer_id) recency_score,
 NTILE(5) OVER (ORDER BY frequency,customer_id) frequency_score,
 NTILE(5) OVER (ORDER BY monetary,customer_id) monetary_score
 FROM a
)
SELECT s.*, c.state,c.segment,
 CASE WHEN frequency>=3 AND recency_days<=90 THEN 'Loyal'
      WHEN recency_days>180 THEN 'Lapsed'
      WHEN frequency=1 THEN 'One-time'
      ELSE 'Returning' END AS behavior_segment
FROM scored s JOIN commerce.dim_customer c USING(customer_id);
-- RFM scores group the demo population into deterministic quintiles; behavior labels
-- use transparent independent business rules rather than the ordinal score.

CREATE OR REPLACE VIEW commerce.v_customer_segments AS
SELECT behavior_segment, COUNT(*) AS customers, SUM(monetary) AS net_sales_inr,
 ROUND(AVG(frequency),2) AS avg_delivered_orders, ROUND(AVG(recency_days),2) AS avg_recency_days
FROM commerce.v_customer_rfm GROUP BY behavior_segment;

CREATE OR REPLACE VIEW commerce.v_channel_performance AS
SELECT channel,COUNT(*) AS all_orders,COUNT(*) FILTER(WHERE order_status='Delivered') delivered_orders,
 SUM(net_sales) net_sales_inr,ROUND(AVG(CASE WHEN order_status='Cancelled' THEN 1.0 ELSE 0 END)*100,2) cancellation_pct
FROM commerce.fact_order GROUP BY channel;
CREATE OR REPLACE VIEW commerce.v_delivery_service AS
SELECT c.state,f.carrier, COUNT(*) AS delivered_orders,
 ROUND(AVG(is_on_time)*100,2) AS on_time_pct,
 ROUND(AVG(delivery_days),2) AS avg_delivery_days,ROUND(AVG(rating),2) AS avg_review_rating,
 COUNT(rating) AS reviewed_orders
FROM commerce.fact_order f JOIN commerce.dim_customer c USING(customer_id)
WHERE f.order_status='Delivered' GROUP BY c.state,f.carrier;
CREATE OR REPLACE VIEW commerce.v_review_by_delivery AS
SELECT CASE is_on_time WHEN 1 THEN 'On time' ELSE 'Late' END AS delivery_group,
 COUNT(*) delivered_orders, COUNT(rating) reviewed_orders,
 ROUND(AVG(rating),2) avg_review_rating
FROM commerce.fact_order WHERE order_status='Delivered' GROUP BY is_on_time;
