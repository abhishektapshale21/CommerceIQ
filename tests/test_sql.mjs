// Test real PostgreSQL SQL semantics via PostgreSQL compiled to WASM (PGlite).
// A production PostgreSQL server is separately provided by compose.yaml.
import {PGlite} from '@electric-sql/pglite';
import {readFile,writeFile} from 'node:fs/promises';
import {deepStrictEqual, strictEqual} from 'node:assert';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const db=new PGlite();
const sql=async n=>readFile(path.join(root,'sql',n),'utf8');
const q=async x=>(await db.query(x)).rows;
try {
  await db.exec(await sql('schema.sql'));
  for(const table of ['dim_date','dim_customer','dim_product','dim_seller','fact_order','fact_line']){
    const bytes=await readFile(path.join(root,'data/bi',table+'.csv'));
    await db.query("COPY commerce."+table+" FROM '/dev/blob' WITH (FORMAT CSV, HEADER TRUE, NULL '')",[],{blob:new Blob([bytes],{type:'text/csv'})});
    console.log('COPY',table,(await q('SELECT COUNT(*) AS rows FROM commerce.'+table))[0].rows);
  }
  await db.exec(await sql('analytics_views.sql'));
  const checks=await q(await sql('quality_checks.sql'));
  for (const item of checks) strictEqual(Number(item.violations),0,item.check_name);
  const kpi=(await q('SELECT * FROM commerce.v_kpis'))[0];
  const sums=(await q('SELECT (SELECT SUM(net_sales) FROM commerce.fact_order) AS order_grain_sales, (SELECT SUM(net_sales) FROM commerce.fact_line) AS line_grain_sales'))[0];
  strictEqual(sums.order_grain_sales,sums.line_grain_sales);
  strictEqual(Number(kpi.orders),112000);
  const result={
    engine:(await q('SELECT version()'))[0].version,
    kpis:kpi,quality_checks:checks,
    monthly:await q('SELECT * FROM commerce.v_monthly_growth ORDER BY month'),
    categories:await q('SELECT * FROM commerce.v_category_performance ORDER BY net_sales_inr DESC'),
    products:await q('SELECT * FROM commerce.v_product_performance ORDER BY net_sales_inr DESC LIMIT 10'),
    customer_segments:await q('SELECT * FROM commerce.v_customer_segments ORDER BY net_sales_inr DESC'),
    channels:await q('SELECT * FROM commerce.v_channel_performance ORDER BY net_sales_inr DESC'),
    carriers:await q("SELECT carrier, COUNT(*) delivered_orders, ROUND(AVG(is_on_time)*100,2) on_time_pct, ROUND(AVG(delivery_days),2) avg_delivery_days FROM commerce.fact_order WHERE order_status='Delivered' GROUP BY carrier ORDER BY on_time_pct"),
    delivery:await q('SELECT * FROM commerce.v_delivery_service WHERE delivered_orders>=100 ORDER BY on_time_pct ASC LIMIT 12'),
    review:await q('SELECT * FROM commerce.v_review_by_delivery ORDER BY delivery_group'),
    fact_reconciliation:sums
  };
  await writeFile(path.join(root,'docs','verified_results.json'), JSON.stringify(result,null,2)+'\n');
  console.log('PASS: PostgreSQL schema constraints; all six full-sized tables copied; quality checks all zero; views and fact reconciliation passed.');
  console.log(JSON.stringify(kpi,null,2));
} finally {await db.close()}
