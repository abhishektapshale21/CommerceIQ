"""Generate four native PBIR report pages from Microsoft's scaffolded shell."""
import copy,json,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/"powerbi/CommerceIQ.Report"
PAGES=REPORT/"definition/pages"
SCHEMA="https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def ident(s):return uuid.uuid5(uuid.NAMESPACE_URL,"commerceiq/pbir/"+s).hex[:20]
def lit(v):return {"expr":{"Literal":{"Value":str(v)}}}
def txt(v):return lit("'"+v.replace("'","''")+"'")
def fill(v):return {"solid":{"color":txt(v)}}
def num(v):return lit(str(v)+"D")
def props(x):return [{"properties":x}]
def field(t,c,m=False):return {("Measure" if m else "Column"):{"Expression":{"SourceRef":{"Entity":t}},"Property":c}}
def project(t,c,m=False):return {"field":field(t,c,m),"queryRef":f"{t}.{c}","nativeQueryRef":c}
def query(**roles):return {"queryState":{key:{"projections":[project(*f) for f in values]} for key,values in roles.items()}}
def box(title=None):
    o={"background":props({"show":lit("true"),"color":fill("#FFFFFF"),"transparency":num(0)}),
       "border":props({"show":lit("true"),"color":fill("#DBE5EE"),"radius":num(9),"width":num(1)})}
    if title:o["title"]=props({"show":lit("true"),"text":txt(title),"fontColor":fill("#142C45"),"fontSize":num(14),"bold":lit("true")})
    return o
_sequence={}
def write_visual(page,key,kind,pos,body):
    (x,y,w,h)=pos
    v=ident(page+"/"+key);_sequence[page]=_sequence.get(page,0)+1;z=1000*_sequence[page]
    payload={"$schema":SCHEMA,"name":v,"position":{"x":x,"y":y,"z":z,"height":h,"width":w,"tabOrder":z},
       "visual":{"visualType":kind,**body}}
    dump(PAGES/page/"visuals"/v/"visual.json",payload)
def text(page,key,pos,value,size,color="#142C45",weight="Segoe UI Semibold"):
    write_visual(page,key,"textbox",pos,{"objects":{"general":[{"properties":{"paragraphs":[{
        "textRuns":[{"value":value,"textStyle":{"fontFamily":weight,"fontSize":f"{size}px","color":color}}],
        "horizontalTextAlignment":"left"}]}}]},
        "visualContainerObjects":{"background":props({"show":lit("false")}),"border":props({"show":lit("false")})}})
def slicer(page,key,pos,t,c):
    write_visual(page,key,"slicer",pos,{"query":query(Values=[(t,c)]),"objects":{"data":props({"mode":txt("Dropdown")})},"visualContainerObjects":box()})
def cards(page,key,pos,measures):
    write_visual(page,key,"cardVisual",pos,{"query":query(Data=measures),"objects":{
        "value":[{"properties":{"fontSize":num(22)},"selector":{"id":"default"}}],
        "label":[{"properties":{"fontSize":num(12)},"selector":{"id":"default"}}]},
        "visualContainerObjects":box()})
def chart(page,key,kind,pos,title,category,measures,color="#087F8C",sort="measure",tooltips=None):
    roles={"Category":[category],"Y":measures}
    if tooltips:roles["Tooltips"]=tooltips
    q=query(**roles)
    if sort:
        f=category if sort=="category" else measures[0]
        q["sortDefinition"]={"sort":[{"field":field(*f),"direction":"Ascending" if sort=="category" else "Descending"}],"isDefaultSort":False}
    write_visual(page,key,kind,pos,{"query":q,
      "objects":{"dataPoint":props({"defaultColor":fill(color)})},
      "visualContainerObjects":box(title)})
def table(page,key,pos,title,values):
    write_visual(page,key,"tableEx",pos,{"query":query(Values=values),
        "objects":{"columnHeaders":props({"columnAdjustment":txt("growToFit"),"autoSizeColumnWidth":lit("true")})},
        "visualContainerObjects":box(title)})
def M(name,table="fact_order"):return (table,name,True)
def overview_header(page,title,subtitle,secondary):
    text(page,"title",(24,8,850,60),"CommerceIQ  /  "+title,27)
    text(page,"subtitle",(24,65,830,42),subtitle,13,"#53687D","Segoe UI")
    slicer(page,"year",(866,14,165,82),"dim_date","year")
    slicer(page,"second",(1043,14,213,82),*secondary)
def build():
    index=read(PAGES/"pages.json")
    first=index["pageOrder"][0]
    template=read(PAGES/first/"page.json")
    page_specs=[
        (first,"Sales Overview"),(ident("products"),"Product Performance"),
        (ident("customers"),"Customer Segmentation"),(ident("delivery"),"Delivery Analytics")]
    for p,n in page_specs:
        page=copy.deepcopy(template);page.update({"name":p,"displayName":n})
        dump(PAGES/p/"page.json",page)
    index["pageOrder"]=[i[0] for i in page_specs];index["activePageName"]=first;dump(PAGES/"pages.json",index)
    # Four pages, each with a consistent header, slicers, KPI strip, and clear charts.
    p=first
    overview_header(p,"Sales Overview","Original synthetic data  •  INR  •  2024–2025  •  Net merchandise sales recognized on delivery",("dim_customer","state"))
    cards(p,"sales-kpis",(24,110,1232,114),[M("Net Sales"),M("Total Orders"),M("Average Order Value"),M("Gross Margin"),M("Cancellation Rate")])
    chart(p,"monthly-trend","lineChart",(24,242,756,454),"Monthly delivered net sales",("dim_date","month"),[M("Net Sales")],"#087F8C","category",[M("Gross Profit"),M("Delivered Orders")])
    chart(p,"channel","clusteredBarChart",(796,242,460,454),"Net sales by acquisition channel",("fact_order","channel"),[M("Net Sales")],"#4065AD",tooltips=[M("Total Orders"),M("Cancellation Rate")])
    p=page_specs[1][0]
    overview_header(p,"Product Performance","Line-grain delivered revenue and product contribution. One order can include multiple categories.",("dim_product","category_name"))
    cards(p,"prod-kpis",(24,110,1232,114),[M("Product Net Sales","fact_line"),M("Product Gross Profit","fact_line"),M("Product Gross Margin","fact_line"),M("Delivered Units","fact_line")])
    chart(p,"category","clusteredBarChart",(24,242,630,454),"Delivered sales by product category",("dim_product","category_name"),[M("Product Net Sales","fact_line")],"#087F8C",tooltips=[M("Delivered Units","fact_line"),M("Product Gross Profit","fact_line")])
    table(p,"product-table",(670,242,586,454),"Product detail, scroll for full catalogue",[("dim_product","product_name"),M("Product Net Sales","fact_line"),M("Delivered Units","fact_line"),M("Product Gross Margin","fact_line")])
    p=page_specs[2][0]
    overview_header(p,"Customer Segmentation","Repeat customer rate responds to filters; behavior segment remains a 31 Dec 2025 snapshot.",("dim_customer","state"))
    cards(p,"cust-kpis",(24,110,1232,114),[M("Purchasing Customers"),M("Repeat Buyers"),M("Repeat Customer Rate"),M("Average Order Value")])
    chart(p,"segment","clusteredBarChart",(24,242,616,454),"Purchasing customers by RFM-style behavior",("dim_customer","Behavior Segment"),[M("Purchasing Customers")],"#087F8C",tooltips=[M("Net Sales")])
    chart(p,"states","clusteredBarChart",(656,242,600,454),"Delivered sales by customer state",("dim_customer","state"),[M("Net Sales")],"#4065AD",tooltips=[M("Purchasing Customers"),M("Repeat Customer Rate")])
    p=page_specs[3][0]
    overview_header(p,"Delivery Analytics","Delivered-order SLA performance and review outcomes. Missing reviews are excluded from rating average.",("fact_order","carrier"))
    cards(p,"delivery-kpis",(24,110,1232,114),[M("On Time Rate"),M("Average Delivery Days"),M("Average Review Rating"),M("Delivered Orders")])
    chart(p,"carrier","clusteredColumnChart",(24,242,608,235),"On-time delivery rate by carrier",("fact_order","carrier"),[M("On Time Rate")],"#087F8C",tooltips=[M("Delivered Orders"),M("Average Delivery Days")])
    chart(p,"review","clusteredColumnChart",(24,493,608,203),"Review rating by delivery timeliness",("fact_order","Delivery Timeliness"),[M("Average Review Rating")],"#4065AD",tooltips=[M("Reviewed Orders")])
    table(p,"delivery-table",(648,242,608,454),"State and carrier service performance",[("dim_customer","state"),("fact_order","carrier"),M("Delivered Orders"),M("On Time Rate"),M("Average Delivery Days"),M("Average Review Rating")])
    print("Native report:",len(page_specs),"pages;",len(list(PAGES.glob("*/visuals/*/visual.json"))),"visuals")
if __name__=="__main__":build()
