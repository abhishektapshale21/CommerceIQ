import sys
from pathlib import Path
import pandas as pd
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from generate_data import run
from etl import raw_read,validate,model,QualityError

@pytest.fixture(scope="module")
def source(tmp_path_factory):
    path=tmp_path_factory.mktemp("raw");run(path,2500)
    return path

def test_key_integrity(source):
    t=raw_read(source);report=validate(t)
    assert len(report["raw_rows"])==9
    assert report["raw_rows"]["orders"]==2500
    assert report["quality_status"]=="passed"

def test_revenue_grains(source):
    t=raw_read(source);validate(t);m=model(t)
    o,l=m["fact_order"],m["fact_line"]
    assert len(o)==2500 and not l.duplicated(["order_id","line_no"]).any()
    assert abs(o.net_sales.sum()-l.net_sales.sum())<.01
    assert (o.loc[o.order_status!="Delivered","net_sales"]==0).all()
    assert o.loc[o.order_status!="Delivered","is_on_time"].isna().all()
    assert (o.loc[o.order_status=="Cancelled","paid_amount"]==0).all()
    assert (o.gross_profit.round(2)==(o.net_sales-o.cost_of_goods).round(2)).all()

def test_reject_duplicate(source):
    t=raw_read(source);t["orders"]=pd.concat([t["orders"],t["orders"].iloc[:1]],ignore_index=True)
    with pytest.raises(QualityError,match="duplicate key"):validate(t)

def test_reject_orphan(source):
    t=raw_read(source);t["order_items"].loc[0,"product_id"]=-99
    with pytest.raises(QualityError,match="orphan"):validate(t)

def test_reject_bad_payment(source):
    t=raw_read(source);t["payments"].loc[0,"paid_amount"]+=1
    with pytest.raises(QualityError,match="reconciliation"):validate(t)

def test_late_delivery_logic(source):
    t=raw_read(source);validate(t);o=model(t)["fact_order"]
    d=o[o.order_status=="Delivered"]
    assert d.delivery_days.notna().all()
    assert (d.is_on_time.astype(int)==(d.delivered_date<=d.promised_date).astype(int)).all()
