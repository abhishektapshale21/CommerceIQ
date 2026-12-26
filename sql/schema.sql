-- CommerceIQ dimensional warehouse, PostgreSQL 16+.
-- Each fact has an explicit grain; dimensions are shared, never join order totals
-- onto item-level reports then SUM them. Amounts are INR NUMERIC(14,2).
CREATE SCHEMA IF NOT EXISTS commerce;
CREATE TABLE IF NOT EXISTS commerce.dim_date (
 date_key INTEGER PRIMARY KEY, "date" DATE NOT NULL UNIQUE, "year" INTEGER NOT NULL,
 month_num INTEGER NOT NULL CHECK(month_num BETWEEN 1 AND 12),
 "month" TEXT NOT NULL, quarter TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS commerce.dim_customer (
 customer_id INTEGER PRIMARY KEY, joined_on DATE NOT NULL, state TEXT NOT NULL,
 city TEXT NOT NULL, segment TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS commerce.dim_product (
 product_id INTEGER PRIMARY KEY, category_id INTEGER NOT NULL, category_name TEXT NOT NULL,
 product_name TEXT NOT NULL, unit_cost NUMERIC(14,2) NOT NULL CHECK(unit_cost>=0),
 list_price NUMERIC(14,2) NOT NULL CHECK(list_price>=unit_cost));
CREATE TABLE IF NOT EXISTS commerce.dim_seller (
 seller_id INTEGER PRIMARY KEY, seller_name TEXT NOT NULL, seller_state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS commerce.fact_order (
 order_id INTEGER PRIMARY KEY,
 order_date_key INTEGER NOT NULL REFERENCES commerce.dim_date(date_key),
 customer_id INTEGER NOT NULL REFERENCES commerce.dim_customer(customer_id),
 order_status TEXT NOT NULL CHECK(order_status IN('Delivered','Cancelled','Shipped','Processing')),
 channel TEXT NOT NULL, payment_method TEXT NOT NULL, installments INTEGER NOT NULL CHECK(installments>=1),
 gross_amount NUMERIC(14,2) NOT NULL, discount_amount NUMERIC(14,2) NOT NULL,
 shipping_charge NUMERIC(14,2) NOT NULL, net_merchandise NUMERIC(14,2) NOT NULL,
 paid_amount NUMERIC(14,2) NOT NULL, net_sales NUMERIC(14,2) NOT NULL,
 cost_of_goods NUMERIC(14,2) NOT NULL, gross_profit NUMERIC(14,2) NOT NULL,
 carrier TEXT NOT NULL, promised_date DATE, shipped_date DATE, delivered_date DATE,
 delivery_days INTEGER CHECK(delivery_days>=0), is_on_time INTEGER CHECK(is_on_time IN(0,1)), rating INTEGER CHECK(rating BETWEEN 1 AND 5),
 CHECK (net_sales>=0 AND paid_amount>=0 AND discount_amount>=0),
 CHECK (gross_amount-discount_amount=net_merchandise AND gross_profit=net_sales-cost_of_goods),
 CHECK ((order_status='Delivered' AND delivered_date IS NOT NULL AND is_on_time IS NOT NULL)
        OR (order_status<>'Delivered' AND delivered_date IS NULL AND is_on_time IS NULL)),
 CHECK ((order_status='Delivered' AND net_sales=net_merchandise) OR (order_status<>'Delivered' AND net_sales=0)),
 CHECK ((order_status='Cancelled' AND paid_amount=0) OR (order_status<>'Cancelled' AND paid_amount=net_merchandise+shipping_charge)));
CREATE TABLE IF NOT EXISTS commerce.fact_line (
 order_id INTEGER NOT NULL REFERENCES commerce.fact_order(order_id),
 line_no INTEGER NOT NULL CHECK(line_no>0),
 order_date_key INTEGER NOT NULL REFERENCES commerce.dim_date(date_key),
 customer_id INTEGER NOT NULL REFERENCES commerce.dim_customer(customer_id),
 product_id INTEGER NOT NULL REFERENCES commerce.dim_product(product_id),
 seller_id INTEGER NOT NULL REFERENCES commerce.dim_seller(seller_id),
 order_status TEXT NOT NULL, channel TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>0),
 unit_price NUMERIC(14,2) NOT NULL, discount_amount NUMERIC(14,2) NOT NULL,
 shipping_charge NUMERIC(14,2) NOT NULL, net_sales NUMERIC(14,2) NOT NULL,
 cost_of_goods NUMERIC(14,2) NOT NULL, gross_profit NUMERIC(14,2) NOT NULL,
 PRIMARY KEY (order_id,line_no),
 CHECK(gross_profit=net_sales-cost_of_goods),
 CHECK((order_status='Delivered' AND net_sales=quantity*unit_price-discount_amount) OR (order_status<>'Delivered' AND net_sales=0)));
CREATE INDEX IF NOT EXISTS fact_order_date_idx ON commerce.fact_order(order_date_key);
CREATE INDEX IF NOT EXISTS fact_order_customer_idx ON commerce.fact_order(customer_id);
CREATE INDEX IF NOT EXISTS fact_line_product_idx ON commerce.fact_line(product_id);
CREATE INDEX IF NOT EXISTS fact_line_date_idx ON commerce.fact_line(order_date_key);
CREATE INDEX IF NOT EXISTS fact_line_seller_idx ON commerce.fact_line(seller_id);
