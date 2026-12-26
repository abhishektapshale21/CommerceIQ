"""Produce exactly nine linked, original synthetic source CSVs. No external dataset."""
import argparse, csv, random
from pathlib import Path
from datetime import date, timedelta
from collections import defaultdict
import math

ROOT = Path(__file__).resolve().parents[1]
SEED = 260126
N_ORDERS = 112_000
START = date(2024, 1, 1)
END = date(2025, 12, 31)
STATES = {"KA":["Bengaluru","Mysuru"], "MH":["Mumbai","Pune"], "DL":["New Delhi"],
          "TN":["Chennai","Coimbatore"], "TG":["Hyderabad"], "GJ":["Ahmedabad","Surat"],
          "WB":["Kolkata"], "RJ":["Jaipur","Jodhpur"], "UP":["Lucknow","Noida"], "KL":["Kochi"]}
CATS = [
    ("Electronics", 4500, 64000), ("Fashion", 350, 4500), ("Home & Living", 650, 15000),
    ("Beauty", 250, 2200), ("Sports & Outdoors", 550, 10000),
    ("Books & Stationery", 150, 1800), ("Grocery & Essentials", 120, 1400),
    ("Toys & Games", 400, 6000),
]
FIELDNAMES = {
    "customers":["customer_id","joined_on","state","city","segment"],
    "categories":["category_id","category_name"],
    "products":["product_id","category_id","product_name","unit_cost","list_price"],
    "sellers":["seller_id","seller_name","seller_state"],
    "orders":["order_id","customer_id","order_date","order_status","channel"],
    "order_items":["order_id","line_no","product_id","seller_id","quantity","unit_price","discount_amount","shipping_charge"],
    "payments":["payment_id","order_id","payment_method","installments","paid_amount"],
    "shipments":["shipment_id","order_id","promised_date","shipped_date","delivered_date","carrier"],
    "reviews":["review_id","order_id","rating","review_date"]
}
def money(cents): return f"{cents/100:.2f}"
def run(out: Path, n=N_ORDERS, seed=SEED):
    out.mkdir(parents=True, exist_ok=True)
    rng=random.Random(seed)
    files = {k: (out/(k+".csv")).open("w", newline="", encoding="utf-8") for k in FIELDNAMES}
    writers={k:csv.writer(f) for k,f in files.items()}
    for table,fields in FIELDNAMES.items(): writers[table].writerow(fields)
    statekeys=list(STATES)
    state_weights=[17,17,10,11,9,7,6,7,10,6]
    customer_state={}
    customer_n=max(1200,int(n*.35))
    for i in range(1,customer_n+1):
        s=rng.choices(statekeys,state_weights)[0]
        customer_state[i]=s
        joined=START-timedelta(days=rng.randint(1,900))
        writers["customers"].writerow([i,joined,s,rng.choice(STATES[s]),rng.choices(["Standard","Premium","Business"],[75,20,5])[0]])
    prices={}; product_pool=defaultdict(list)
    for j,(cat,lo,hi) in enumerate(CATS,1):
        writers["categories"].writerow([j,cat])
        for i in range(1,81):
            pid=(j-1)*80+i
            price=rng.randrange(lo*100,hi*100+1,100)
            cost=round(price*rng.uniform(.53,.83))
            prices[pid]=price
            product_pool[j].append(pid)
            writers["products"].writerow([pid,j,f"{cat} SKU {i:03d}",money(cost),money(price)])
    sellers={}
    for i in range(1,101):
        s=rng.choice(statekeys)
        sellers[i]=s; writers["sellers"].writerow([i,f"Seller {i:03d}",s])
    # Deliberately create heterogeneous logistics performance across regions and carriers.
    carriers=["SwiftShip","ParcelRoute","RoadExpress"]
    methods=["UPI","Card","Wallet","Cash on delivery"]
    for order_id in range(1,n+1):
        # Slightly more orders in 2025 and Q4. Deterministic but nonuniform date distribution.
        while True:
            d=START+timedelta(days=rng.randint(0,(END-START).days))
            w=(.72 if d.year==2024 else .94)*(1.0 if d.month in [10,11,12] else .82)
            if rng.random()<=w: break
        cid=min(customer_n, 1+int((rng.random()**1.5)*customer_n))
        region=customer_state[cid]
        is_cancelled=rng.random() < (.065 if region in ["RJ","UP"] else .045)
        promise=d+timedelta(days=rng.randint(4,8))
        carrier=rng.choices(carriers,[49,34,17])[0]
        ship=d+timedelta(days=rng.randint(1,3))
        delay_prob=.33 if carrier=="RoadExpress" else .12 if carrier=="SwiftShip" else .19
        if region in ["RJ","UP"]: delay_prob+=.14
        delivered=promise+timedelta(days=rng.randint(1,8) if rng.random()<delay_prob else -rng.randint(0,3))
        delivered=max(delivered,ship)
        status="Cancelled" if is_cancelled else "Delivered" if delivered<=END else "Shipped" if ship<=END else "Processing"
        chan=rng.choices(["Mobile App","Web","Marketplace"],[57,33,10])[0]
        writers["orders"].writerow([order_id,cid,d,status,chan])
        order_value=0
        for line in range(1,rng.choices([1,2,3,4],[65,25,8,2])[0]+1):
            cat=rng.choices(range(1,9),[18,25,13,13,8,8,10,5])[0]
            pid=rng.choice(product_pool[cat]); sid=rng.randint(1,100)
            qty=rng.choices([1,2,3],[86,12,2])[0]
            price=prices[pid]
            discount=round(price*qty*rng.choice([0,0,0,.05,.10,.15,.20]))
            shipping=rng.randint(0,120)*100 if price<250000 else 0
            order_value+=price*qty-discount+shipping
            writers["order_items"].writerow([order_id,line,pid,sid,qty,money(price),money(discount),money(shipping)])
        method=rng.choices(methods,[46,32,8,14])[0]
        instal=rng.choice([1,1,1,3,6]) if method=="Card" and order_value>=500000 else 1
        paid=0 if status=="Cancelled" else order_value
        writers["payments"].writerow([order_id,order_id,method,instal,money(paid)])
        if status in ["Shipped","Delivered"]:
            writers["shipments"].writerow([order_id,order_id,promise,ship,delivered if status=="Delivered" else "",carrier])
        if status=="Delivered" and rng.random()<.71:
            late=delivered>promise
            rating=rng.choices([1,2,3,4,5],([14,20,35,22,9] if late else [2,4,10,31,53]))[0]
            review_date=delivered+timedelta(days=rng.randint(0,6))
            if review_date<=END: writers["reviews"].writerow([order_id,order_id,rating,review_date])
    for f in files.values():f.close()
    print(f"Generated {n:,} orders and {len(files)} original synthetic datasets at {out}. Seed {seed}. Observation cutoff: {END}.")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=ROOT/"data/raw")
    p.add_argument("--orders",type=int,default=N_ORDERS);p.add_argument("--seed",type=int,default=SEED)
    a=p.parse_args();run(a.out,a.orders,a.seed)
