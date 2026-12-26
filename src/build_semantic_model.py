"""Generate native Power BI TMSL semantic model and readable DAX measure catalogue."""
import argparse,json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"powerbi/CommerceIQ.SemanticModel"
FOLDER=r"C:\CommerceIQ\data\bi"
# Tabular types: int64, decimal (fixed currency), dateTime, string.
S={
"dim_date":{"date_key":"int64","date":"dateTime","year":"int64","month_num":"int64","month":"string","quarter":"string"},
"dim_customer":{"customer_id":"int64","joined_on":"dateTime","state":"string","city":"string","segment":"string"},
"dim_product":{"product_id":"int64","category_id":"int64","category_name":"string","product_name":"string","unit_cost":"decimal","list_price":"decimal"},
"dim_seller":{"seller_id":"int64","seller_name":"string","seller_state":"string"},
"fact_order":{"order_id":"int64","order_date_key":"int64","customer_id":"int64","order_status":"string","channel":"string","payment_method":"string","installments":"int64","gross_amount":"decimal","discount_amount":"decimal","shipping_charge":"decimal","net_merchandise":"decimal","paid_amount":"decimal","net_sales":"decimal","cost_of_goods":"decimal","gross_profit":"decimal","carrier":"string","promised_date":"dateTime","shipped_date":"dateTime","delivered_date":"dateTime","delivery_days":"int64","is_on_time":"int64","rating":"int64"},
"fact_line":{"order_id":"int64","line_no":"int64","order_date_key":"int64","customer_id":"int64","product_id":"int64","seller_id":"int64","order_status":"string","channel":"string","quantity":"int64","unit_price":"decimal","discount_amount":"decimal","shipping_charge":"decimal","net_sales":"decimal","cost_of_goods":"decimal","gross_profit":"decimal"},
}
D={
"fact_order":{
"Total Orders":("COUNTROWS('fact_order')","0"),
"Delivered Orders":("CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[order_status] = \"Delivered\"))","0"),
"Cancelled Orders":("CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[order_status] = \"Cancelled\"))","0"),
"Cancellation Rate":("DIVIDE([Cancelled Orders], [Total Orders])","0.00%"),
"Net Sales":("SUM('fact_order'[net_sales])","₹#,0.00"),
"Gross Profit":("SUM('fact_order'[gross_profit])","₹#,0.00"),
"Gross Margin":("DIVIDE([Gross Profit], [Net Sales])","0.00%"),
"Average Order Value":("DIVIDE([Net Sales], [Delivered Orders])","₹#,0.00"),
"Purchasing Customers":("CALCULATE(DISTINCTCOUNT('fact_order'[customer_id]), KEEPFILTERS('fact_order'[order_status] = \"Delivered\"))","0"),
"Repeat Buyers":("COUNTROWS(FILTER(VALUES('fact_order'[customer_id]), CALCULATE([Delivered Orders]) >= 2))","0"),
"Repeat Customer Rate":("DIVIDE([Repeat Buyers], [Purchasing Customers])","0.00%"),
"On Time Delivered":("CALCULATE(COUNTROWS('fact_order'), KEEPFILTERS('fact_order'[is_on_time] = 1))","0"),
"On Time Rate":("DIVIDE([On Time Delivered], [Delivered Orders])","0.00%"),
"Average Delivery Days":("CALCULATE(AVERAGE('fact_order'[delivery_days]), KEEPFILTERS('fact_order'[order_status] = \"Delivered\"))","0.00"),
"Average Review Rating":("AVERAGE('fact_order'[rating])","0.00"),
"Reviewed Orders":("COUNT('fact_order'[rating])","0"),
"Paid Amount":("SUM('fact_order'[paid_amount])","₹#,0.00"),
"Previous Year Sales":("CALCULATE([Net Sales], SAMEPERIODLASTYEAR('dim_date'[date]))","₹#,0.00"),
"YoY Sales Growth":("DIVIDE([Net Sales] - [Previous Year Sales], [Previous Year Sales])","0.00%"),
},
"fact_line":{
"Product Net Sales":("SUM('fact_line'[net_sales])","₹#,0.00"),
"Product Gross Profit":("SUM('fact_line'[gross_profit])","₹#,0.00"),
"Product Gross Margin":("DIVIDE([Product Gross Profit], [Product Net Sales])","0.00%"),
"Delivered Units":("CALCULATE(SUM('fact_line'[quantity]), KEEPFILTERS('fact_line'[order_status] = \"Delivered\"))","0"),
"Orders with Product":("CALCULATE(DISTINCTCOUNT('fact_line'[order_id]), KEEPFILTERS('fact_line'[order_status] = \"Delivered\"))","0"),
}}
SEGMENT_DAX="""VAR Purchases = FILTER(RELATEDTABLE('fact_order'), 'fact_order'[order_status] = "Delivered")
VAR Frequency = COUNTROWS(Purchases)
VAR Key = MAXX(Purchases, 'fact_order'[order_date_key])
VAR PurchaseDate = IF(Frequency > 0, DATE(INT(Key / 10000), MOD(INT(Key / 100), 100), MOD(Key, 100)), BLANK())
VAR Recency = IF(Frequency > 0, DATEDIFF(PurchaseDate, DATE(2025,12,31), DAY), BLANK())
RETURN SWITCH(TRUE(), Frequency = 0, "No delivered orders", Frequency >= 3 && Recency <= 90, "Loyal", Recency > 180, "Lapsed", Frequency = 1, "One-time", "Returning")"""
def uid(x):return str(uuid.uuid5(uuid.NAMESPACE_URL,"commerceiq/"+x))
def dump(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def m_str(s):return '"'+s.replace('"','""')+'"'
def build(folder, postgres=False):
    tbl=[]
    m_types={"int64":"Int64.Type","decimal":"Currency.Type","dateTime":"type date","string":"type text"}
    for name,schema in S.items():
        columns=[]
        for col,typ in schema.items():
            c={"name":col,"dataType":typ,"sourceColumn":col,"summarizeBy":"none","lineageTag":uid(name+"/"+col)}
            if typ=="dateTime":c["formatString"]="yyyy-MM-dd"
            if typ=="decimal":c["formatString"]="₹#,0.00"
            if col.endswith("_key") or col.endswith("_id") or col=="line_no" or col=="month_num": c["isHidden"]=True
            columns.append(c)
        if name=="dim_date":
            columns[0]["isKey"]=True
            # Mark actual daily date as date table's logical date column.
            columns[1]["isKey"]=True
        elif name.startswith("dim_"): columns[0]["isKey"]=True
        if name=="dim_customer":columns.append({"type":"calculated","name":"Behavior Segment","dataType":"string","expression":SEGMENT_DAX.splitlines(),"summarizeBy":"none","lineageTag":uid("customer-behavior")})
        if name=="fact_order":
            columns.append({"type":"calculated","name":"Delivery Timeliness","dataType":"string","expression":"IF(ISBLANK('fact_order'[is_on_time]), \"Not delivered\", IF('fact_order'[is_on_time] = 1, \"On time\", \"Late\"))","summarizeBy":"none","lineageTag":uid("delivery-timeliness")})
        type_pairs=", ".join("{"+m_str(c)+", "+m_types[t]+"}" for c,t in schema.items())
        # The parameter contains an absolute local folder; configure_powerbi.py updates it before open.
        m=["let",
           f'    Source = Csv.Document(File.Contents(DataFolder & "\\\\{name}.csv"), [Delimiter=",", Columns={len(schema)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
           "    Headers = Table.PromoteHeaders(Source,[PromoteAllScalars=true]),",
           "    Nulls = Table.ReplaceValue(Headers,\"\",null,Replacer.ReplaceValue,Table.ColumnNames(Headers)),",
           "    Typed = Table.TransformColumnTypes(Nulls,{"+type_pairs+"},\"en-US\")",
           "in","    Typed"]
        # Backslash has no escape meaning in M: exactly one path separator in expression.
        m[1]=m[1].replace("\\\\","\\")
        if postgres:
            m=["let","    Source = PostgreSQL.Database(DbServer, DbName),",
               f'    Table = Source{{[Schema="commerce", Item="{name}"]}}[Data],',
               "    Typed = Table.TransformColumnTypes(Table,{"+type_pairs+"},\"en-US\")",
               "in","    Typed"]
        table={"name":name,"lineageTag":uid(name),"columns":columns,
               "partitions":[{"name":name,"mode":"import","source":{"type":"m","expression":m}}]}
        if name=="dim_date": table["dataCategory"]="Time"
        if name in D:
            table["measures"]=[{"name":meas,"expression":expr,"formatString":fmt,"lineageTag":uid(name+"/"+meas)} for meas,(expr,fmt) in D[name].items()]
        tbl.append(table)
    relations=[]
    def rel(f,c,t,d):
        relations.append({"name":uid(f+"/"+c+"/"+t),"fromTable":f,"fromColumn":c,
                          "toTable":t,"toColumn":d,"fromCardinality":"many","toCardinality":"one","crossFilteringBehavior":"oneDirection","isActive":True})
    for f in ["fact_order","fact_line"]:
        rel(f,"order_date_key","dim_date","date_key")
        rel(f,"customer_id","dim_customer","customer_id")
    rel("fact_line","product_id","dim_product","product_id")
    rel("fact_line","seller_id","dim_seller","seller_id")
    # Date column rather than duplicate isKey flags; date_key remains relationship lookup field.
    for t in tbl:
        if t["name"]=="dim_date":t["columns"][0].pop("isKey",None)
    expression=m_str(folder)+' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
    bim={"name":"CommerceIQ","id":"CommerceIQ","compatibilityLevel":1550,"model":{
      "culture":"en-US","sourceQueryCulture":"en-US","defaultPowerBIDataSourceVersion":"powerBI_V3",
      "dataAccessOptions":{"legacyRedirects":True,"returnErrorValuesAsNull":False},
      "tables":tbl,"relationships":relations,
      "expressions":[{"name":"DataFolder","kind":"m","expression":expression,"lineageTag":uid("DataFolder")}],
      "annotations":[{"name":"PBI_QueryOrder","value":json.dumps(["DataFolder",*S])},{"name":"__PBI_TimeIntelligenceEnabled","value":"0"}]}}
    if postgres:
        bim["model"]["expressions"]=[{"name":"DbServer","kind":"m","expression":'"localhost:5432" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',"lineageTag":uid("DbServer")},
            {"name":"DbName","kind":"m","expression":'"commerceiq" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',"lineageTag":uid("DbName")}]
        bim["model"]["annotations"][0]["value"]=json.dumps(["DbServer","DbName",*S])
    dump(OUT/"model.bim",bim)
    dump(OUT/"definition.pbism",{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json","version":"1.0","settings":{}})
    dump(OUT/".platform",{"$schema":"https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json","metadata":{"type":"SemanticModel","displayName":"CommerceIQ"},"config":{"version":"2.0","logicalId":uid("semantic-model")}})
    cat=["# CommerceIQ DAX catalogue","","> Net sales and gross profit recognize delivered lines only. Order measures and line measures intentionally have different grains. RFM is a fixed observation-cutoff snapshot.",""]
    for t,measures in D.items():
        cat.extend([f"## {t}",""])
        for name,(expr,fmt) in measures.items():cat.extend([f"### {name}","",f"```dax\n{name} = {expr}\n```",""])
    cat.extend(["## dim_customer[Behavior Segment] (calculated column)","","```dax\nBehavior Segment =\n"+SEGMENT_DAX+"\n```",""])
    (ROOT/"docs/dax_measures.md").write_text("\n".join(cat),encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data-dir",default=FOLDER)
    p.add_argument("--postgres",action="store_true",help="Use PostgreSQL warehouse as the Power Query source instead of CSV.");a=p.parse_args();build(str(a.data_dir),a.postgres)
