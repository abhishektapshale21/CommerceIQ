"""Create an original SQL-derived static snapshot (not a Power BI screenshot)."""
from pathlib import Path
import json,html
root=Path(__file__).resolve().parents[1]
d=json.loads((root/"docs/verified_results.json").read_text());k=d["kpis"]
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="850" viewBox="0 0 1400 850">','<rect width="1400" height="850" fill="#F0F5F9"/>']
def rect(x,y,w,h,c,r=12):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
def text(x,y,t,sz=20,color="#17364F",weight=400):s.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{sz}" font-weight="{weight}" fill="{color}">{html.escape(str(t))}</text>')
rect(0,0,1400,104,"#142E47",0)
text(35,44,"CommerceIQ  |  E-Commerce Analytics",30,"#FFFFFF",700)
text(35,78,"Original synthetic data  •  PostgreSQL-verified snapshot  •  Jan 2024–Dec 2025  •  INR",17,"#BCD7E4")
cards=[("NET MERCHANDISE SALES","₹145.19 Cr"),("ORDERS",f'{int(k["orders"]):,}'),("GROSS MARGIN",f'{k["gross_margin_pct"]}%'),("ON-TIME RATE",f'{k["on_time_pct"]}%')]
for i,(title,value) in enumerate(cards):
 x=35+i*335;rect(x,125,315,112,"#FFFFFF")
 text(x+18,157,title,14,"#5D7487",700);text(x+18,205,value,30,"#087F8C",700)
rect(35,257,820,360,"#FFFFFF");text(55,292,"Monthly delivered net sales (₹ Cr)",20,weight=700)
vals=[float(a["net_sales_inr"])/10_000_000 for a in d["monthly"]];left,top,w,h=77,323,752,228
vmax=max(vals)*1.12
points=[(left+i*w/(len(vals)-1),top+h-v/vmax*h) for i,v in enumerate(vals)]
for j in range(5):
 yy=top+h-j*h/4;s.append(f'<line x1="{left}" y1="{yy}" x2="{left+w}" y2="{yy}" stroke="#DFE8EF"/>')
 text(44,yy+5,f'{vmax*j/4:.0f}',13,"#5D7487")
s.append('<polyline fill="none" stroke="#087F8C" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in points)+'"/>')
for i in [0,5,11,17,23]:text(points[i][0]-10,580,d["monthly"][i]["month"],13,"#5D7487")
rect(875,257,490,360,"#FFFFFF");text(895,292,"Categories  |  net sales (₹ Cr)",20,weight=700)
rows=d["categories"][:5];maxrev=float(rows[0]["net_sales_inr"])
for i,a in enumerate(rows):
 yy=330+i*54;val=float(a["net_sales_inr"]);text(895,yy,a["category_name"],15,weight=600)
 rect(895,yy+9,max(2,380*val/maxrev),13,"#4065AD",4);text(1280,yy+20,f'{val/1e7:.2f}',14,"#5D7487")
rect(35,637,1330,180,"#FFFFFF");text(55,675,"Operations  |  on-time delivery by carrier",20,weight=700)
for i,row in enumerate(d["carriers"]):
 x=55+i*440;v=float(row["on_time_pct"]);text(x,711,row["carrier"],16,weight=600)
 rect(x,727,330,18,"#E4EEF5",6);rect(x,727,330*v/100,18,"#D9794A" if v<70 else "#087F8C",6)
 text(x+340,742,f"{v:.2f}%",16,weight=700)
text(55,784,"Late review rating 2.92 / 5  •  On-time rating 4.29 / 5  •  Association only, not causation.",16,"#5D7487")
s.append("</svg>")
(root/"docs/analytics_preview.svg").write_text("\n".join(s),encoding="utf-8")
