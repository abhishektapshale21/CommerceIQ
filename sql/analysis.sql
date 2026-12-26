-- Start here after loading schema, facts and analytical views.
SELECT * FROM commerce.v_kpis;
SELECT * FROM commerce.v_monthly_growth ORDER BY month;
SELECT * FROM commerce.v_category_performance ORDER BY net_sales_inr DESC;
SELECT * FROM commerce.v_product_performance ORDER BY net_sales_inr DESC LIMIT 10;
SELECT * FROM commerce.v_customer_segments ORDER BY net_sales_inr DESC;
SELECT * FROM commerce.v_channel_performance ORDER BY net_sales_inr DESC;
SELECT * FROM commerce.v_delivery_service WHERE delivered_orders>=100 ORDER BY on_time_pct ASC;
SELECT * FROM commerce.v_review_by_delivery;
-- Guard against duplication and verify both fact tables reconcile.
SELECT (SELECT SUM(net_sales) FROM commerce.fact_order) AS order_grain_sales,
       (SELECT SUM(net_sales) FROM commerce.fact_line) AS line_grain_sales;
