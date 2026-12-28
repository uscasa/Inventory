# Builds the public FBA inventory health page from fba_rows.json (output of build_rows.py).
# Usage: python3 build_page.py fba_rows.json <out.html>
import sys, json, html, datetime
rows_path, out = sys.argv[1], sys.argv[2]
doc = json.load(open(rows_path))
rows = doc['rows']
snap = next((m['value'].split('snapshot ')[-1] for m in doc.get('meta', []) if m.get('label') == 'Input'), '')
built = datetime.datetime.now(datetime.timezone.utc).strftime('%b %d, %Y')
data = json.dumps(rows, separators=(',', ':')).replace('</', '<\\/')
page = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow, noarchive">
<title>US Casa FBA Inventory Health</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;background:#f5f7fb;color:#1b2333;line-height:1.45}
header{background:#111d42;color:#fff;padding:22px 20px}
header .in,main{max-width:1200px;margin:0 auto}
header small{color:#8b9abf;letter-spacing:.08em;text-transform:uppercase;font-size:12px}
h1{font-size:26px;font-weight:600;margin:4px 0 8px}
.lede{color:#d6def5;max-width:75ch}
.lede b{color:#fff}
main{padding:20px;display:grid;gap:18px}
.card{background:#fff;border:1px solid #e1e6f0;border-radius:10px;padding:18px;min-width:0}
h2{font-size:17px;font-weight:600;margin-bottom:10px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.tile .l{font-size:12px;color:#667085}
.tile .v{font-size:30px;font-weight:600;font-variant-numeric:tabular-nums;margin-top:4px}
.tile .n{font-size:12px;color:#667085;margin-top:4px}
.bad{color:#c0362c}.warn{color:#b26b00}.ok{color:#1a7f4b}.mut{color:#667085}
ol{padding-left:1.2em;display:grid;gap:6px}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:18px}
.bars .r{display:grid;grid-template-columns:70px 1fr 64px;align-items:center;gap:8px;font-size:13px;margin:5px 0}
.bars .t{height:16px;background:#eef1f7;border-radius:3px;display:flex;overflow:hidden}
.bars .b1{background:#2d4fbd}.bars .b2{background:#d64242}
.legend{font-size:12px;color:#667085;display:flex;gap:14px;margin-bottom:8px}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.tw{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:7px 8px;border-bottom:1px solid #edf0f5;white-space:nowrap}
th{color:#667085;font-weight:600;background:#fafbfd;position:sticky;top:0;cursor:pointer}
th.l,td.l{text-align:left}td.act{white-space:normal;min-width:220px;text-align:left}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;border:1px solid currentColor;font-size:12px}
.filters{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px;font-size:13px}
select,input{font:inherit;padding:6px 8px;border:1px solid #cfd6e4;border-radius:6px;background:#fff}
button.btn{font:inherit;font-size:13px;padding:6px 12px;border:1px solid #2d4fbd;background:#2d4fbd;color:#fff;border-radius:6px;cursor:pointer}button.btn:hover{background:#3a63e8}
details summary{cursor:pointer;color:#667085;font-size:13px}
details p{font-size:13px;color:#667085;margin-top:8px}
footer{color:#8b93a7;font-size:12px;text-align:center;padding:10px 20px 30px}
</style></head><body>
<header><div class="in">
<small>US Casa · Amazon FBA</small>
<h1>FBA Inventory Health</h1>
<p class="lede" id="lede"></p>
<p class="lede" style="font-size:13px;margin-top:6px;color:#8b9abf">Amazon FBA Inventory report, snapshot __SNAP__. Updated every Monday. Sales speed blends the last 30 and 90 days.</p>
</div></header>
<main>
<section class="tiles" id="tiles"></section>
<section class="card"><h2>Restock rules</h2><ol>
<li><b>Never below 28 days of cover.</b> Below 28 days Amazon adds the low-inventory-level fee to every unit sold.</li>
<li><b>Reorder at 40 days.</b> A shipment from JAK takes about 2 to 3 weeks to be received and sellable.</li>
<li><b>Send up to 60 days, never above 90.</b> Oct to Dec storage costs $2.40 per cu ft instead of $0.78, so send up to 45 days then. Smaller shipments about every 2 weeks.</li>
<li><b>Nothing should reach 181 days.</b> From Feb 1, 2027 storage jumps to $2.78 per cu ft at 181 days and $6.68 at 271 days. Push those units with a deal, price cut or ads.</li>
<li><b>Don't send a SKU that is overstocked or aging,</b> even if another color is short.</li>
<li><b>Discontinued, never restock:</b> Dune Red and GreenMark (pending decision).</li>
<li><b>Check FBA capacity before every plan.</b> If over the limit, send the SKUs closest to running out first.</li>
</ol></section>
<section class="two">
<div class="card"><h2>Monthly storage by parent (2027 rates)</h2>
<div class="legend"><span><span class="sw" style="background:#2d4fbd"></span>Normal rate</span><span><span class="sw" style="background:#d64242"></span>Extra for units past 180 days</span></div>
<div class="bars" id="bars"></div></div>
<div class="card"><h2>By parent</h2><div class="tw"><table id="ptab"><thead><tr>
<th class="l">Parent</th><th>Units</th><th>Sold/day</th><th>Days</th><th>To send</th><th>181+ days</th><th>Storage/mo</th></tr></thead><tbody></tbody></table></div></div>
</section>
<section class="card"><h2>Every SKU, what to do</h2>
<div class="filters">
<select id="fb"><option value="">All brands</option><option value="Luxe">HomeBurg Luxe</option><option value="Core">HomeBurg Core</option><option value="NM">NatureMark</option><option value="GM">GreenMark</option></select>
<select id="fs"><option value="">Needs action</option><option value="all">All statuses</option></select>
<input id="fq" placeholder="Search SKU" size="16">
<span style="flex:1"></span>
<button id="dl1" class="btn">Download this view (CSV)</button>
<button id="dl2" class="btn">Download all SKUs (CSV)</button>
</div>
<div class="tw"><table id="stab"><thead><tr>
<th class="l" data-k="sku">SKU</th><th class="l" data-k="status">Status</th><th class="l">What to do</th>
<th data-k="days_cover">Days cover</th><th data-k="per_day">Sold/day</th><th data-k="available">Available</th><th data-k="inbound">Inbound</th>
<th data-k="send_units">To send</th><th data-k="age_181_plus">181+ days</th><th data-k="will_age_90d">Aging in 90d</th><th data-k="storage_month_2027">Storage/mo</th>
</tr></thead><tbody></tbody></table></div>
</section>
<details class="card"><summary>How the numbers are worked out</summary>
<p>Sold/day is half the last-30-day rate plus half the last-90-day rate. Days cover is (available + inbound + in transfer + FC processing) divided by sold/day. To send is what brings a SKU to 60 days (45 for shipments arriving Oct to Dec). Aging in 90 days assumes the oldest units sell first. Storage uses Amazon's 2027 standard-size rates for Jan to Sep: $0.78 per cu ft up to 180 days, $2.78 for 181 to 270, $6.68 for 271 to 365, $7.68 after. Carton rounding is not applied.</p></details>
</main>
<footer>US Casa LLC · internal inventory view · page built __BUILT__</footer>
<script>
const D=__DATA__;
const f=n=>n==null?'—':Math.round(n).toLocaleString('en-US');
const ORDER=['Send now','Send soon','Aged 181+','Aging soon','Overstock','No sales','Sell through','Healthy','Inactive'];
const CLS={'Send now':'bad','Send soon':'warn','Aged 181+':'bad','Aging soon':'warn','Overstock':'warn','No sales':'bad','Healthy':'ok'};
const ACT=new Set(['Send now','Send soon','Aged 181+','Aging soon','Overstock','No sales']);
const sum=(a,k)=>a.reduce((s,r)=>s+(+r[k]||0),0);
const now=D.filter(r=>r.status==='Send now'),soon=D.filter(r=>r.status==='Send soon');
const K={sendSkus:now.length+soon.length,units:sum(D,'send_units'),aged:sum(D,'age_181_plus'),will:sum(D,'will_age_90d'),stor:sum(D,'storage_month_2027'),extra:sum(D,'aged_extra_month')};
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const lede=document.getElementById('lede');
[['b',f(K.sendSkus)],[null,' SKUs need stock now or soon ('],[null,f(K.units)],[null,' units to reach 60 days). '],['b',f(K.aged)],[null,' units are already past 180 days, and from Feb 1, 2027 they add about $'],['b',f(K.extra)],[null,' a month in storage.']].forEach(([t,x])=>lede.append(t?el(t,null,x):document.createTextNode(x)));
const tiles=[['Send now (under 28 days)',f(now.length),'bad','SKUs, low-inventory fee risk'],['Send soon (28 to 40 days)',f(soon.length),'warn','SKUs, plan in next shipment'],['Units to send',f(K.units),'','to bring those SKUs to 60 days'],['Units past 180 days',f(K.aged),'bad',f(K.will)+' more will cross 180 days within 90 days'],['Storage per month from Feb 1','$'+f(K.stor),'','$'+f(K.extra)+' of it is the aged-stock premium']];
const T=document.getElementById('tiles');
tiles.forEach(([l,v,c,n])=>{const d=el('div','card tile');d.append(el('div','l',l),el('div','v '+c,v),el('div','n',n));T.append(d)});
const P={};D.forEach(r=>{const p=P[r.parent]||(P[r.parent]={parent:r.parent,units:0,pd:0,send:0,aged:0,stor:0,extra:0});p.units+=r.cover_units;p.pd+=r.per_day;p.send+=r.send_units;p.aged+=r.age_181_plus;p.stor+=r.storage_month_2027;p.extra+=r.aged_extra_month});
const PL=Object.values(P).sort((a,b)=>b.stor-a.stor),mx=Math.max(...PL.map(p=>p.stor),1);
const B=document.getElementById('bars');
PL.forEach(p=>{const r=el('div','r');const t=el('div','t');const b1=el('div','b1');b1.style.width=((p.stor-p.extra)/mx*100)+'%';const b2=el('div','b2');b2.style.width=(p.extra/mx*100)+'%';t.append(b1,b2);t.title=p.parent+': $'+f(p.stor)+'/mo, $'+f(p.extra)+' from aged units';r.append(el('div',null,p.parent),t,el('div',null,'$'+f(p.stor)));B.append(r)});
const PT=document.querySelector('#ptab tbody');
PL.forEach(p=>{const tr=el('tr');const d=p.pd>0?p.units/p.pd:null;[[p.parent,'l'],[f(p.units)],[(Math.round(p.pd*10)/10).toString()],[f(d),d!=null&&d<40?'bad':(d>90?'warn':'')],[f(p.send)],[f(p.aged),p.aged>0?'bad':''],['$'+f(p.stor)]].forEach(([v,c])=>tr.append(el('td',c||'',v)));PT.append(tr)});
const fs=document.getElementById('fs');ORDER.slice(0,8).forEach(s=>fs.append(new Option(s,s)));
let sortK=null,sortD=1,VIEW=[];
function draw(){const b=document.getElementById('fb').value,s=fs.value,q=document.getElementById('fq').value.trim().toUpperCase();
let R=VIEW=D.filter(r=>(!b||r.brand===b)&&(s==='all'||(s?r.status===s:ACT.has(r.status)))&&(!q||r.sku.toUpperCase().includes(q)));
R=VIEW=R.sort(sortK?(a,c)=>{const x=a[sortK],y=c[sortK];return (x==null)-(y==null)||(x>y?1:x<y?-1:0)*sortD}:(a,c)=>ORDER.indexOf(a.status)-ORDER.indexOf(c.status)||(a.days_cover??1e9)-(c.days_cover??1e9));
const tb=document.querySelector('#stab tbody');tb.replaceChildren();
if(!R.length){const tr=el('tr');const td=el('td','l','No SKUs match these filters.');td.colSpan=11;tr.append(td);tb.append(tr);return}
R.forEach(r=>{const tr=el('tr');tr.append(el('td','l',r.sku));const st=el('td','l');st.append(el('span','badge '+(CLS[r.status]||'mut'),r.status));tr.append(st,el('td','act',r.action));
[[f(r.days_cover)],[String(r.per_day)],[f(r.available)],[f(r.inbound)],[f(r.send_units),r.send_units?'bad':''],[f(r.age_181_plus),r.age_181_plus>0?'bad':''],[f(r.will_age_90d),r.will_age_90d>0?'warn':''],['$'+f(r.storage_month_2027)]].forEach(([v,c])=>tr.append(el('td',c||'',v)));tb.append(tr)})}
['fb','fs'].forEach(i=>document.getElementById(i).addEventListener('change',draw));document.getElementById('fq').addEventListener('input',draw);
document.querySelectorAll('#stab th[data-k]').forEach(th=>th.addEventListener('click',()=>{const k=th.dataset.k;if(sortK===k)sortD=-sortD;else{sortK=k;sortD=1}draw()}));
draw();
const COLS=[['sku','SKU'],['parent','Parent'],['status','Status'],['action','What to do'],['days_cover','Days cover'],['per_day','Sold per day'],['sold_30d','Sold last 30 days'],['sold_90d','Sold last 90 days'],['available','Available'],['inbound','Inbound'],['send_units','To send (units)'],['age_0_90','Age 0-90 days'],['age_91_180','Age 91-180 days'],['age_181_plus','Age 181+ days'],['will_age_90d','Aging in 90 days'],['amazon_min','Amazon min level'],['amazon_status','Amazon status'],['storage_month_2027','Storage per month 2027 $'],['aged_extra_month','Aged premium per month $']];
function csv(rows,name){const NL=String.fromCharCode(13,10);const q=v=>{v=v==null?'':String(v);return (v.includes('"')||v.includes(',')||v.includes(String.fromCharCode(10)))?'"'+v.split('"').join('""')+'"':v};
const t=[COLS.map(c=>c[1]).join(',')].concat(rows.map(r=>COLS.map(c=>q(r[c[0]])).join(','))).join(NL);
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([String.fromCharCode(65279)+t],{type:'text/csv'}));a.download=name;document.body.append(a);a.click();a.remove()}
const SN='__SNAP__';
document.getElementById('dl1').addEventListener('click',()=>csv(VIEW,'FBA_Inventory_Health_'+SN+'_view.csv'));
document.getElementById('dl2').addEventListener('click',()=>csv(D,'FBA_Inventory_Health_'+SN+'_all.csv'));
</script></body></html>"""
page = page.replace('__SNAP__', html.escape(snap)).replace('__BUILT__', built).replace('__DATA__', data)
open(out, 'w').write(page)
print('wrote', out, len(rows), 'rows, snapshot', snap)
