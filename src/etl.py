"""Validate raw data; build dimensions and facts; load them with PostgreSQL COPY."""
from pathlib import Path
import argparse, json, sys
import pandas as pd
import numpy as np
from generate_data import FIELDNAMES, START, END

ROOT=Path(__file__).resolve().parents[1]
TABLES=["dim_date","dim_customer","dim_product","dim_seller","fact_order","fact_line"]
class QualityError(ValueError):pass
def require(condition, reason):
    if not bool(condition):raise QualityError(reason)
def raw_read(folder):
    t={}
    for n, cols in FIELDNAMES.items():
        p=folder/(n+".csv")
        x=pd.read_csv(p)
        require(list(x.columns)==cols,f"{n}: invalid schema")
        require(len(x)>0,f"{n} empty")
        for c in cols:
            if c.endswith("_date") or c=="joined_on":x[c]=pd.to_datetime(x[c],errors="raise")
        t[n]=x
    return t
def validate(t):
    for name,key in {"customers":["customer_id"],"categories":["category_id"],"products":["product_id"],
        "sellers":["seller_id"],"orders":["order_id"],"order_items":["order_id","line_no"],
        "payments":["payment_id"],"shipments":["shipment_id"],"reviews":["review_id"]}.items():
        require(t[name][key].notna().all().all(),f"{name}: null primary key")
        require(not t[name].duplicated(key).any(),f"{name}: duplicate key")
    for child,col,parent,pcol in [
        ("orders","customer_id","customers","customer_id"),("products","category_id","categories","category_id"),
        ("order_items","order_id","orders","order_id"),("order_items","product_id","products","product_id"),
        ("order_items","seller_id","sellers","seller_id"),("payments","order_id","orders","order_id"),
        ("shipments","order_id","orders","order_id"),("reviews","order_id","orders","order_id")]:
        require(t[child][col].isin(t[parent][pcol]).all(),f"{child}: orphan {col}")
    for n,x in t.items():
        optional=["delivered_date"] if n=="shipments" else []
        require(x.drop(columns=optional).notna().all().all(),f"{n}: missing required values")
    o=t["orders"];l=t["order_items"];p=t["payments"];s=t["shipments"];r=t["reviews"]
    require(o.order_id.isin(l.order_id).all(),"Order missing line")
    require(o.order_id.isin(p.order_id).all() and not p.order_id.duplicated().any(),"Order payment grain incorrect")
    require(not s.order_id.duplicated().any() and not r.order_id.duplicated().any(),"Shipment or review grain incorrect")
    require(o.order_status.isin(["Delivered","Cancelled","Shipped","Processing"]).all(),"Invalid status")
    require((o.order_date.between(pd.Timestamp(START),pd.Timestamp(END))).all(),"Order outside observation window")
    joined=o.merge(t["customers"][["customer_id","joined_on"]],on="customer_id")
    require((joined.joined_on<=joined.order_date).all(),"Purchase before registration")
    require((l.quantity>0).all() and (l.unit_price>0).all() and (l.discount_amount>=0).all() and (l.shipping_charge>=0).all(),"Invalid item amount")
    require((l.discount_amount<=l.quantity*l.unit_price).all(),"Discount exceeds gross")
    ship=s.merge(o,on="order_id")
    required_set=set(o.loc[o.order_status.isin(["Delivered","Shipped"]),"order_id"])
    require(set(s.order_id)==required_set,"Shipment present for wrong order status")
    require(((ship.promised_date>=ship.order_date)&(ship.shipped_date>=ship.order_date)&(ship.shipped_date<=pd.Timestamp(END))).all(),"Invalid ship/promise date")
    delivered=ship[ship.order_status.eq("Delivered")]
    require((delivered.delivered_date.notna()&(delivered.delivered_date>=delivered.shipped_date)&(delivered.delivered_date<=pd.Timestamp(END))).all(),"Invalid delivered date")
    require(ship[ship.order_status.eq("Shipped")].delivered_date.isna().all(),"Open shipment contains delivered date")
    rv=r.merge(s,on="order_id",validate="one_to_one")
    require((rv.rating.between(1,5)&rv.delivered_date.notna()&(rv.review_date>=rv.delivered_date)&(rv.review_date<=pd.Timestamp(END))).all(),"Invalid review")
    l_amount=(l.quantity*l.unit_price-l.discount_amount+l.shipping_charge).round(2)
    totals=o[["order_id","order_status"]].merge(l.assign(amount=l_amount).groupby("order_id",as_index=False).amount.sum(),on="order_id").merge(p,on="order_id")
    expected=np.where(totals.order_status.eq("Cancelled"),0,totals.amount)
    require(np.allclose(totals.paid_amount,expected,rtol=0,atol=.005),"Payment fails order reconciliation")
    require((t["products"].unit_cost<=t["products"].list_price).all(),"Product cost exceeds list price")
    return {"raw_rows":{n:int(len(x)) for n,x in t.items()},"quality_status":"passed","observation_cutoff":str(END)}

def model(t):
    date=pd.DataFrame({"date":pd.date_range(START,END)})
    date["date_key"]=date.date.dt.strftime("%Y%m%d").astype(int)
    date["year"]=date.date.dt.year
    date["month_num"]=date.date.dt.month
    date["month"]=date.date.dt.strftime("%Y-%m")
    date["quarter"]="Q"+date.date.dt.quarter.astype(str)
    date=date[["date_key","date","year","month_num","month","quarter"]]
    customer=t["customers"].copy();product=t["products"].merge(t["categories"],on="category_id",validate="many_to_one")
    product=product[["product_id","category_id","category_name","product_name","unit_cost","list_price"]]
    seller=t["sellers"].copy()
    o=t["orders"].copy();o["order_date_key"]=o.order_date.dt.strftime("%Y%m%d").astype(int)
    lines=t["order_items"].merge(o[["order_id","order_date_key","customer_id","order_status","channel"]],on="order_id",validate="many_to_one")
    lines=lines.merge(product[["product_id","unit_cost"]],on="product_id",validate="many_to_one")
    lines["gross_amount"]=(lines.quantity*lines.unit_price).round(2)
    lines["net_merchandise"]=(lines.gross_amount-lines.discount_amount).round(2)
    booked=lines.order_status.eq("Delivered")
    lines["net_sales"]=np.where(booked,lines.net_merchandise,0).round(2)
    lines["cost_of_goods"]=np.where(booked,lines.quantity*lines.unit_cost,0).round(2)
    lines["gross_profit"]=(lines.net_sales-lines.cost_of_goods).round(2)
    totals=lines.groupby("order_id",as_index=False)[["gross_amount","discount_amount","shipping_charge","net_merchandise","net_sales","cost_of_goods","gross_profit"]].sum().round(2)
    orders=o.merge(totals,on="order_id",validate="one_to_one").merge(t["payments"],on="order_id",validate="one_to_one")
    orders=orders.merge(t["shipments"][["order_id","promised_date","shipped_date","delivered_date","carrier"]],on="order_id",how="left",validate="one_to_one").merge(t["reviews"][["order_id","rating","review_date"]],on="order_id",how="left",validate="one_to_one")
    orders["delivery_days"]=(orders.delivered_date-orders.order_date).dt.days.astype("Int64")
    orders["is_on_time"]=pd.Series(pd.NA,index=orders.index,dtype="Int64")
    mask=orders.order_status.eq("Delivered");orders.loc[mask,"is_on_time"]=(orders.loc[mask,"delivered_date"]<=orders.loc[mask,"promised_date"]).astype(int)
    orders["rating"]=orders.rating.astype("Int64")
    orders["carrier"]=orders.carrier.fillna("Not shipped")
    orders=orders[["order_id","order_date_key","customer_id","order_status","channel","payment_method","installments",
        "gross_amount","discount_amount","shipping_charge","net_merchandise","paid_amount","net_sales","cost_of_goods","gross_profit",
        "carrier","promised_date","shipped_date","delivered_date","delivery_days","is_on_time","rating"]]
    lines=lines[["order_id","line_no","order_date_key","customer_id","product_id","seller_id","order_status","channel","quantity","unit_price","discount_amount","shipping_charge","net_sales","cost_of_goods","gross_profit"]]
    require(np.isclose(orders.net_sales.sum(),lines.net_sales.sum(),rtol=0,atol=.005),"Fact revenue mismatch")
    return dict(zip(TABLES,[date,customer,product,seller,orders,lines]))

def write(m,out):
    out.mkdir(parents=True,exist_ok=True)
    for n,x in m.items():x.to_csv(out/(n+".csv"),index=False,date_format="%Y-%m-%d",float_format="%.2f")

def load_postgres(folder,dsn):
    try:import psycopg
    except ImportError as exc:raise SystemExit("Install psycopg[binary] from requirements.txt to load PostgreSQL.") from exc
    with psycopg.connect(dsn) as connection,connection.cursor() as cursor:
        cursor.execute((ROOT/"sql/schema.sql").read_text())
        cursor.execute("TRUNCATE commerce.fact_line, commerce.fact_order, commerce.dim_product, commerce.dim_seller, commerce.dim_customer, commerce.dim_date")
        for table in TABLES:
            with cursor.copy(f"COPY commerce.{table} FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')") as cp:
                with (folder/(table+".csv")).open("rb") as f:
                    while chunk:=f.read(128*1024):cp.write(chunk)
        cursor.execute((ROOT/"sql/analytics_views.sql").read_text())
        cursor.execute("SELECT COUNT(*) FROM commerce.fact_order");print("Postgres loaded",cursor.fetchone()[0],"orders")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--raw",type=Path,default=ROOT/"data/raw")
    p.add_argument("--out",type=Path,default=ROOT/"data/bi");p.add_argument("--dsn")
    a=p.parse_args();t=raw_read(a.raw);report=validate(t);m=model(t);write(m,a.out)
    report["model_rows"]={n:len(v) for n,v in m.items()}
    (a.out/"quality_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    if a.dsn:load_postgres(a.out,a.dsn)
