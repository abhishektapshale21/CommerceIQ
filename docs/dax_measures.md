# CommerceIQ DAX catalogue

> Net sales and gross profit recognize delivered lines only. Order measures and line measures intentionally have different grains. RFM is a fixed observation-cutoff snapshot.

## fact_order

### Total Orders

```dax
Total Orders = COUNTROWS('fact_order')
```

### Delivered Orders

```dax
Delivered Orders = CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[order_status] = "Delivered"))
```

### Cancelled Orders

```dax
Cancelled Orders = CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[order_status] = "Cancelled"))
```

### Cancellation Rate

```dax
Cancellation Rate = DIVIDE([Cancelled Orders], [Total Orders])
```

### Net Sales

```dax
Net Sales = SUM('fact_order'[net_sales])
```

### Gross Profit

```dax
Gross Profit = SUM('fact_order'[gross_profit])
```

### Gross Margin

```dax
Gross Margin = DIVIDE([Gross Profit], [Net Sales])
```

### Average Order Value

```dax
Average Order Value = DIVIDE([Net Sales], [Delivered Orders])
```

### Purchasing Customers

```dax
Purchasing Customers = CALCULATE(DISTINCTCOUNT('fact_order'[customer_id]), KEEPFILTERS('fact_order'[order_status] = "Delivered"))
```

### Repeat Buyers

```dax
Repeat Buyers = COUNTROWS(FILTER(VALUES('fact_order'[customer_id]), CALCULATE([Delivered Orders]) >= 2))
```

### Repeat Customer Rate

```dax
Repeat Customer Rate = DIVIDE([Repeat Buyers], [Purchasing Customers])
```

### On Time Delivered

```dax
On Time Delivered = CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[is_on_time] = 1))
```

### On Time Rate

```dax
On Time Rate = DIVIDE([On Time Delivered], [Delivered Orders])
```

### Average Delivery Days

```dax
Average Delivery Days = CALCULATE(AVERAGE('fact_order'[delivery_days]), KEEPFILTERS('fact_order'[order_status] = "Delivered"))
```

### Average Review Rating

```dax
Average Review Rating = AVERAGE('fact_order'[rating])
```

### Reviewed Orders

```dax
Reviewed Orders = COUNT('fact_order'[rating])
```

### Paid Amount

```dax
Paid Amount = SUM('fact_order'[paid_amount])
```

### Previous Year Sales

```dax
Previous Year Sales = CALCULATE([Net Sales], SAMEPERIODLASTYEAR('dim_date'[date]))
```

### YoY Sales Growth

```dax
YoY Sales Growth = DIVIDE([Net Sales] - [Previous Year Sales], [Previous Year Sales])
```

## fact_line

### Product Net Sales

```dax
Product Net Sales = SUM('fact_line'[net_sales])
```

### Product Gross Profit

```dax
Product Gross Profit = SUM('fact_line'[gross_profit])
```

### Product Gross Margin

```dax
Product Gross Margin = DIVIDE([Product Gross Profit], [Product Net Sales])
```

### Delivered Units

```dax
Delivered Units = CALCULATE(SUM('fact_line'[quantity]), KEEPFILTERS('fact_line'[order_status] = "Delivered"))
```

### Orders with Product

```dax
Orders with Product = CALCULATE(DISTINCTCOUNT('fact_line'[order_id]), KEEPFILTERS('fact_line'[order_status] = "Delivered"))
```

## dim_customer[Behavior Segment] (calculated column)

```dax
Behavior Segment =
VAR Purchases = FILTER(RELATEDTABLE('fact_order'), 'fact_order'[order_status] = "Delivered")
VAR Frequency = COUNTROWS(Purchases)
VAR Key = MAXX(Purchases, 'fact_order'[order_date_key])
VAR PurchaseDate = IF(Frequency > 0, DATE(INT(Key / 10000), MOD(INT(Key / 100), 100), MOD(Key, 100)), BLANK())
VAR Recency = IF(Frequency > 0, DATEDIFF(PurchaseDate, DATE(2025,12,31), DAY), BLANK())
RETURN SWITCH(TRUE(), Frequency = 0, "No delivered orders", Frequency >= 3 && Recency <= 90, "Loyal", Recency > 180, "Lapsed", Frequency = 1, "One-time", "Returning")
```
