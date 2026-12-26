-- All returned counts should be zero.
SELECT 'order_line_sales_disagreement' AS check_name,COUNT(*) AS violations
FROM commerce.fact_order o JOIN (SELECT order_id,SUM(net_sales) sales FROM commerce.fact_line GROUP BY order_id) l USING(order_id)
WHERE l.sales<>o.net_sales
UNION ALL
SELECT 'inconsistent_fact_dimensions',COUNT(*)
FROM commerce.fact_order o JOIN commerce.fact_line l USING(order_id)
WHERE o.customer_id<>l.customer_id OR o.order_date_key<>l.order_date_key OR o.order_status<>l.order_status
UNION ALL
SELECT 'late_order_flag_disagreement',COUNT(*)
FROM commerce.fact_order WHERE order_status='Delivered' AND is_on_time<>CASE WHEN delivered_date<=promised_date THEN 1 ELSE 0 END
UNION ALL
SELECT 'orders_without_lines',COUNT(*) FROM commerce.fact_order o
WHERE NOT EXISTS (SELECT 1 FROM commerce.fact_line l WHERE l.order_id=o.order_id);
