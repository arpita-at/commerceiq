/* CommerceIQ console. Reads one pre-computed JSON bundle, renders eight views. */
const C = { ink:'#0A0E13', sur:'#111820', sur2:'#17202B', line:'#222D3A',
            tx:'#E9EEF4', tx2:'#9BA9B9', tx3:'#6B7A8B',
            acc:'#4C8DFF', good:'#2FB37A', warn:'#E0A32E', bad:'#E0564F',
            vio:'#9B7BF0', cy:'#2BB8CF' };
const SERIES = [C.acc, C.good, C.warn, C.vio, C.cy, C.bad, '#94A3B8'];
let D = null, charts = [];

/* ---------- formatting: Indian crore / lakh, which is how the audience reads ---------- */
const inr = v => {
  if (v == null || isNaN(v)) return '–';
  const s = v < 0 ? '-' : '', a = Math.abs(v);
  if (a >= 1e7) return `${s}₹${(a/1e7).toFixed(2)} Cr`;
  if (a >= 1e5) return `${s}₹${(a/1e5).toFixed(2)} L`;
  if (a >= 1e3) return `${s}₹${(a/1e3).toFixed(1)} K`;
  return `${s}₹${a.toFixed(0)}`;
};
const num = (v,d=0) => v==null||isNaN(v) ? '–' : Number(v).toLocaleString('en-IN',{minimumFractionDigits:d,maximumFractionDigits:d});
const pct = (v,d=1) => v==null||isNaN(v) ? '–' : `${Number(v).toFixed(d)}%`;
const mlabel = m => { const s=String(m); return `${['','Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+s.slice(4)]} ${s.slice(2,4)}`; };

/* ---------- chart base ---------- */
function baseOpt(extra){
  return Object.assign({
    color: SERIES, animationDuration: 420,
    grid:{left:52,right:18,top:26,bottom:46,containLabel:true},
    textStyle:{fontFamily:'Inter,sans-serif',color:C.tx2,fontSize:11},
    tooltip:{trigger:'axis', backgroundColor:C.sur2, borderColor:C.line,
             textStyle:{color:C.tx,fontSize:12}, axisPointer:{type:'shadow',
             shadowStyle:{color:'rgba(76,141,255,.07)'}}},
    legend:{bottom:0,textStyle:{color:C.tx3,fontSize:11},itemWidth:11,itemHeight:7,icon:'roundRect'}
  }, extra||{});
}
const axisX = (data,rotate) => ({type:'category', data, axisLine:{lineStyle:{color:C.line}},
  axisTick:{show:false}, axisLabel:{color:C.tx3,fontSize:10.5,rotate:rotate||0}});
const axisY = (name,fmt) => ({type:'value', name:name||'', nameTextStyle:{color:C.tx3,fontSize:10},
  splitLine:{lineStyle:{color:C.line}}, axisLine:{show:false}, axisTick:{show:false},
  axisLabel:{color:C.tx3,fontSize:10.5, formatter: fmt||null}});

/* radial gauge: actual against the annual operating plan */
function gauge(el, label, value, target, fmt, lowerIsBetter){
  const pct = Math.max(0, Math.min(150, 100*value/target));
  // For a cost measure, coming in under plan is the good outcome, so the
  // direction of "good" flips.
  const col = lowerIsBetter
    ? (pct <= 100 ? C.good : pct <= 110 ? C.warn : C.bad)
    : (pct >= 100 ? C.good : pct >= 85  ? C.warn : C.bad);
  const c = echarts.init(el, null, {renderer:'canvas'});
  c.setOption({
    series:[{
      type:'gauge', startAngle:206, endAngle:-26, min:0, max:Math.max(target*1.25, value*1.1),
      radius:'96%', center:['50%','64%'], splitNumber:4,
      progress:{show:true, width:13, roundCap:true, itemStyle:{color:col}},
      axisLine:{lineStyle:{width:13, color:[[1, C.line]]}},
      pointer:{show:false}, axisTick:{show:false}, splitLine:{show:false},
      axisLabel:{show:false},
      anchor:{show:false},
      title:{show:true, offsetCenter:[0,'34%'], color:C.tx3, fontSize:10.5,
             fontWeight:600, fontFamily:'Inter'},
      detail:{valueAnimation:true, offsetCenter:[0,'-4%'], color:C.tx,
              fontSize:19, fontWeight:620, fontFamily:'Inter',
              formatter:()=>fmt(value)},
      data:[{value:value, name:label}],
      markPoint:{}
    },{
      type:'gauge', startAngle:206, endAngle:-26, min:0,
      max:Math.max(target*1.25, value*1.1), radius:'96%', center:['50%','64%'],
      progress:{show:false}, axisLine:{show:false}, splitLine:{show:false},
      axisTick:{show:false}, axisLabel:{show:false}, pointer:{show:false},
      detail:{show:false},
      data:[{value:target}],
      markLine:{}
    }]
  });
  charts.push(c);
  return {pct, col};
}

function mk(el, opt){
  const c = echarts.init(el, null, {renderer:'canvas'});
  c.setOption(opt); charts.push(c); return c;
}
window.addEventListener('resize', () => charts.forEach(c => c.resize()));

/* ---------- small html helpers ---------- */
const kpi = (lab,val,dl,cls) =>
  `<div class="kpi"><div class="lab">${lab}</div><div class="val">${val}</div>
   <div class="dl ${cls||''}">${dl||'&nbsp;'}</div></div>`;
const card = (title,sub,inner,cls) =>
  `<div class="card"><h3>${title}</h3>${sub?`<div class="ch">${sub}</div>`:''}
   <div class="${cls||'chart'}"></div>${inner||''}</div>`;
const insight = (head,html) => `<div class="insight"><span class="hd">${head}</span>${html}</div>`;
const NOTICE = `<div class="notice">Synthetic data generated for this project. Independent
  portfolio work, not affiliated with or endorsed by any company, and built on no company's data.</div>`;

function bar(v, max, col){
  const w = Math.max(1, Math.min(100, 100*v/max));
  return `<span style="display:inline-flex;align-items:center;gap:7px;width:100%">
    <span style="flex:none;min-width:62px;text-align:right;font-variant-numeric:tabular-nums">${inr(v)}</span>
    <span style="flex:1;height:7px;background:var(--line);border-radius:4px;overflow:hidden;min-width:44px">
      <span style="display:block;height:100%;width:${w}%;background:${col};border-radius:4px"></span>
    </span></span>`;
}

function table(rows, cols){
  if(!rows||!rows.length) return '<div class="ch">No rows.</div>';
  const head = cols.map(c=>`<th>${c.t}</th>`).join('');
  const body = rows.map(r=>'<tr>'+cols.map(c=>{
    const raw = r[c.k];
    let v = c.f ? c.f(raw,r) : (raw==null?'–':raw);
    let cl = c.n ? 'num' : '';
    if (c.sign && typeof raw === 'number') cl += raw>=0?' pos':' neg';
    return `<td class="${cl}">${v}</td>`;
  }).join('')+'</tr>').join('');
  return `<div class="tw"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

/* ================================================================== VIEWS */
const V = {};

V.exec = () => {
  const h = D.headline, m = D.monthly, dec = D.decomposition;
  const last = m[m.length-1], prev = m[m.length-2];
  const mom = prev ? 100*(last.net_revenue-prev.net_revenue)/prev.net_revenue : null;
  const P = D.plan;
  const body = `
   ${NOTICE}
   <div class="card" style="margin-bottom:12px">
     <h3>Performance against the annual operating plan</h3>
     <div class="ch">Plan set before the year started; see docs for the assumption</div>
     <div class="gauges">
       <div class="gw"><div class="gc"></div><div class="gt" id="gt0"></div></div>
       <div class="gw"><div class="gc"></div><div class="gt" id="gt1"></div></div>
       <div class="gw"><div class="gc"></div><div class="gt" id="gt2"></div></div>
       <div class="gw"><div class="gc"></div><div class="gt" id="gt3"></div></div>
       <div class="gw"><div class="gc"></div><div class="gt" id="gt4"></div></div>
     </div>
   </div>
   <div class="kpis">
     ${kpi('Net revenue', inr(h.net_revenue), mom!=null?`${mom>=0?'▲':'▼'} ${Math.abs(mom).toFixed(1)}% MoM`:'', mom>=0?'up':'down')}
     ${kpi('Gross profit', inr(h.gross_profit))}
     ${kpi('Gross margin', pct(h.gross_margin_pct))}
     ${kpi('Orders', num(h.orders))}
     ${kpi('Active customers', num(h.active_customers))}
     ${kpi('Avg order value', inr(h.avg_order_value))}
     ${kpi('Session conversion', pct(h.conversion_pct,2))}
     ${kpi('Contribution after spend', inr(h.contribution_margin))}
   </div>
   <div class="grid g32">
     ${card('Revenue and orders by month','Bars are net revenue, line is order count')}
     ${card('Revenue by category','Completed orders only')}
   </div>
   <div class="grid g2">
     ${card('Growth decomposition','Volume effect against AOV effect; the two sum to the revenue delta')}
     ${card('Regional performance','Net revenue by region')}
   </div>
   ${insight('What the numbers say', buildExecInsight())}
   <div class="card" style="margin-top:12px"><h3>Monthly detail</h3>
     <div class="ch">Every ratio is weighted, never an average of percentages</div>
     ${table(m,[
       {t:'Month',k:'month_key',f:mlabel},{t:'Sessions',k:'sessions',n:1,f:v=>num(v)},
       {t:'Orders',k:'orders',n:1,f:v=>num(v)},{t:'Customers',k:'active_customers',n:1,f:v=>num(v)},
       {t:'Net revenue',k:'net_revenue',n:1,f:inr},{t:'Gross profit',k:'gross_profit',n:1,f:inr},
       {t:'Margin',k:'gross_margin_pct',n:1,f:v=>pct(v)},{t:'AOV',k:'avg_order_value',n:1,f:inr},
       {t:'Conv',k:'session_conversion_pct',n:1,f:v=>pct(v,2)},
       {t:'Discount',k:'discount_rate_pct',n:1,f:v=>pct(v)},
       {t:'Rev MoM',k:'revenue_mom_pct',n:1,sign:1,f:v=>v==null?'–':pct(v)}])}
   </div>`;
  render(body);
  const gc = document.querySelectorAll('.gc');
  const gspec = [
    ['Net revenue', h.net_revenue, P.net_revenue_inr, inr],
    ['Orders', h.orders, P.orders, v=>num(v)],
    ['Active customers', h.active_customers, P.active_customers, v=>num(v)],
    ['Marketing spend', h.marketing_spend, P.marketing_spend_inr, inr],
    ['Conversion', h.conversion_pct, P.session_conversion_pct, v=>pct(v,2)],
  ];
  gspec.forEach((g,i)=>{
    const lower = g[0]==='Marketing spend';   // under plan is good for spend
    const r = gauge(gc[i], g[0], g[1], g[2], g[3], lower);
    const ok = lower ? r.pct<=100 : r.pct>=100;
    document.getElementById('gt'+i).innerHTML =
      `<span class="gp" style="color:${ok?C.good:r.pct>=85?C.warn:C.bad}">${r.pct.toFixed(0)}% of plan</span>
       <span class="gl">plan ${g[3](g[2])}</span>`;
  });
  const ch = document.querySelectorAll('.chart');
  mk(ch[0], baseOpt({
    grid:{left:60,right:56,top:26,bottom:46},
    xAxis: axisX(m.map(r=>mlabel(r.month_key))),
    yAxis: [axisY('', v=>'₹'+(v/1e7).toFixed(0)+'Cr'),
            Object.assign(axisY(''), {splitLine:{show:false}, position:'right'})],
    legend:{bottom:0,textStyle:{color:C.tx3,fontSize:11},data:['Net revenue','Orders']},
    series:[
      {name:'Net revenue',type:'bar',data:m.map(r=>r.net_revenue),itemStyle:{color:C.acc,borderRadius:[3,3,0,0]},barMaxWidth:30},
      {name:'Orders',type:'line',yAxisIndex:1,data:m.map(r=>r.orders),smooth:true,
       lineStyle:{color:C.warn,width:2},itemStyle:{color:C.warn},symbolSize:5}]}));
  const cat = [...D.category].sort((a,b)=>a.net_revenue-b.net_revenue);
  mk(ch[1], baseOpt({ grid:{left:120,right:28,top:18,bottom:28},
    xAxis: axisY('', v=>(v/1e7).toFixed(0)+'Cr'), yAxis: axisX(cat.map(r=>r.category)),
    tooltip:{trigger:'item',backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
             formatter:p=>`${p.name}<br><b>${inr(p.value)}</b>`},
    legend:{show:false},
    series:[{type:'bar',data:cat.map(r=>r.net_revenue),itemStyle:{color:C.acc,borderRadius:[0,3,3,0]},barMaxWidth:17}]}));
  mk(ch[2], baseOpt({
    xAxis: axisX(dec.map(r=>mlabel(r.month_key))),
    yAxis: axisY('', v=>(v/1e7).toFixed(0)+'Cr'),
    legend:{bottom:0,textStyle:{color:C.tx3,fontSize:11},data:['Volume effect','AOV effect']},
    series:[
      {name:'Volume effect',type:'bar',stack:'x',data:dec.map(r=>r.volume_effect),itemStyle:{color:C.acc}},
      {name:'AOV effect',type:'bar',stack:'x',data:dec.map(r=>r.aov_effect),itemStyle:{color:C.warn}}]}));
  mk(ch[3], baseOpt({ legend:{show:false},
    xAxis: axisX(D.regions.map(r=>r.region)), yAxis: axisY('', v=>(v/1e7).toFixed(0)+'Cr'),
    series:[{type:'bar',data:D.regions.map(r=>r.net_revenue),
             itemStyle:{color:C.good,borderRadius:[3,3,0,0]},barMaxWidth:52}]}));
};

function buildExecInsight(){
  const d = D.decomposition, cat = D.category;
  const vol = d.filter(r=>r.primary_driver==='volume-led').length;
  const aov = d.length - vol;
  const dilut = cat.filter(c=>c.share_gap_pts < -3);
  const top = [...cat].sort((a,b)=>b.net_revenue-a.net_revenue)[0];
  const best = [...cat].sort((a,b)=>b.margin_pct-a.margin_pct)[0];
  let s = `Across ${d.length} month-on-month movements, <b>${aov}</b> were AOV-led and
    <b>${vol}</b> volume-led, so basket value moves this business more than traffic does.
    <b>${top.category}</b> is the largest category at ${pct(top.revenue_share_pct)} of revenue.`;
  if (dilut.length) s += ` <b>${dilut.map(c=>c.category).join(', ')}</b> ${dilut.length>1?'take':'takes'}
    a larger share of revenue than of profit (${dilut.map(c=>c.share_gap_pts.toFixed(1)+' pts').join(', ')}),
    which is a pricing and discount question rather than a demand one.`;
  s += ` The highest margin category is <b>${best.category}</b> at ${pct(best.margin_pct)}.`;
  return s;
}

V.campaign = () => {
  const r = D.campaign_roi, low = D.campaign_lowconv.filter(x=>x.flag!=='ok'),
        cac = D.cac, ch4 = D.channel;
  const spend = r.reduce((a,b)=>a+(+b.spend||0),0);
  const rev   = r.reduce((a,b)=>a+(+b.attributed_revenue||0),0);
  const prof  = r.reduce((a,b)=>a+(+b.attributed_gross_profit||0),0);
  const imp   = r.reduce((a,b)=>a+(+b.impressions||0),0);
  const clk   = r.reduce((a,b)=>a+(+b.clicks||0),0);
  const lowSpend = low.reduce((a,b)=>a+(+b.spend||0),0);
  const cacFirst = cac[0].cac, cacLast = cac[cac.length-1].cac;
  const body = `
   ${NOTICE}
   <div class="kpis">
     ${kpi('Marketing spend', inr(spend))}
     ${kpi('Attributed revenue', inr(rev))}
     ${kpi('Blended ROAS', (rev/spend).toFixed(2)+'x')}
     ${kpi('Profit after spend', inr(prof-spend), '', prof-spend>=0?'up':'down')}
     ${kpi('Impressions', num(imp))}
     ${kpi('Blended CTR', pct(100*clk/imp,2))}
     ${kpi('Campaigns', num(r.length))}
     ${kpi('CAC change', pct(100*(cacLast-cacFirst)/cacFirst), '', cacLast>cacFirst?'down':'up')}
   </div>
   <div class="grid g32">
     ${card('Spend against attributed revenue','Bubble size is orders; the dotted line is 1.0x break-even','','chart lg')}
     ${card('Revenue per session by channel','Weighted, not an average of rates','','chart lg')}
   </div>
   ${insight('Budget reallocation', `<b>${low.length} of ${r.length} campaigns</b> convert traffic at under
      0.6x their fair share, consuming <b>${inr(lowSpend)}</b>, which is
      <b>${pct(100*lowSpend/spend)}</b> of total spend. Moving that budget to campaigns at or above the
      blended ROAS of <b>${(rev/spend).toFixed(1)}x</b> would be worth roughly
      <b>${inr(lowSpend*(rev/spend))}</b> of revenue, under the assumption that the receiving campaigns
      hold their current efficiency at higher spend. That assumption is the weak point and should be
      tested with a staged budget shift rather than a single move.`)}
   <div class="grid g2">
     ${card('Customer acquisition cost','Paid spend over first orders attributed to a paid campaign')}
     ${card('Campaign conversion against spend','Each point is one campaign')}
   </div>
   <div class="card" style="margin-top:12px"><h3>Reallocation shortlist</h3>
     <div class="ch">Campaigns with traffic efficiency below 0.6</div>
     ${table(low.slice(0,25),[
       {t:'Campaign',k:'campaign_name'},{t:'Channel',k:'channel'},
       {t:'Sessions',k:'sessions',n:1,f:v=>num(v)},{t:'Orders',k:'conversions',n:1,f:v=>num(v)},
       {t:'Conv',k:'conv_rate_pct',n:1,f:v=>pct(v,2)},
       {t:'Efficiency',k:'traffic_efficiency',n:1,f:v=>Number(v).toFixed(2)},
       {t:'Spend',k:'spend',n:1,f:inr},{t:'Spend / order',k:'spend_per_conversion',n:1,f:inr}])}
   </div>
   <div class="card" style="margin-top:12px"><h3>Campaign ranking</h3>
     <div class="ch">Top 25 by ROAS</div>
     ${table(r.slice(0,25),[
       {t:'Campaign',k:'campaign_name'},{t:'Objective',k:'objective'},
       {t:'Spend',k:'spend',f:v=>bar(v, Math.max(...r.slice(0,25).map(x=>+x.spend)), C.acc)},
       {t:'Attributed revenue',k:'attributed_revenue',
        f:v=>bar(v, Math.max(...r.slice(0,25).map(x=>+x.attributed_revenue)), C.good)},
       {t:'ROAS',k:'roas',n:1,f:v=>v==null?'–':Number(v).toFixed(2)+'x'},
       {t:'CPA',k:'cost_per_acquisition',n:1,f:inr},
       {t:'Profit after spend',k:'contribution_after_spend',n:1,sign:1,f:inr}])}
   </div>`;
  render(body);
  const ch = document.querySelectorAll('.chart');
  const mx = Math.max(...r.map(x=>+x.spend||0));
  mk(ch[0], baseOpt({ legend:{show:false}, grid:{left:62,right:22,top:20,bottom:44},
    xAxis: Object.assign(axisY('spend', v=>(v/1e5).toFixed(0)+'L'),{type:'value'}),
    yAxis: axisY('attributed revenue', v=>(v/1e7).toFixed(0)+'Cr'),
    tooltip:{backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>p.data[3]?`<b>${p.data[3]}</b><br>spend ${inr(p.data[0])}<br>revenue ${inr(p.data[1])}<br>ROAS ${(p.data[1]/p.data[0]).toFixed(2)}x`:''},
    series:[
      {type:'scatter', symbolSize:d=>Math.max(6,Math.min(30,Math.sqrt(d[2])*2.6)),
       data:r.map(x=>[+x.spend,+x.attributed_revenue,+x.orders||1,x.campaign_name]),
       itemStyle:{color:p=>{const ro=p.data[1]/p.data[0];return ro<1?C.bad:ro<8?C.warn:C.good;},opacity:.82}},
      {type:'line',data:[[0,0],[mx,mx]],symbol:'none',lineStyle:{color:C.tx3,type:'dotted',width:1},silent:true}]}));
  const cs = [...ch4].sort((a,b)=>a.revenue_per_session-b.revenue_per_session);
  mk(ch[1], baseOpt({ legend:{show:false}, grid:{left:140,right:26,top:18,bottom:28},
    xAxis: axisY('', v=>'₹'+num(v)), yAxis: axisX(cs.map(x=>x.channel_name)),
    tooltip:{trigger:'item',backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`${p.name}<br><b>₹${num(p.value)}</b> per session`},
    series:[{type:'bar',data:cs.map(x=>+x.revenue_per_session),
      itemStyle:{color:C.cy,borderRadius:[0,3,3,0]},barMaxWidth:17}]}));
  mk(ch[2], baseOpt({ legend:{bottom:0,textStyle:{color:C.tx3},data:['CAC','3-month rolling']},
    xAxis: axisX(cac.map(x=>mlabel(x.month_key))), yAxis: axisY('', v=>'₹'+num(v)),
    series:[
      {name:'CAC',type:'line',data:cac.map(x=>+x.cac),smooth:true,
       lineStyle:{color:C.bad,width:2},itemStyle:{color:C.bad},
       areaStyle:{color:'rgba(224,86,79,.10)'}},
      {name:'3-month rolling',type:'line',data:cac.map(x=>+x.cac_3m_rolling),smooth:true,
       lineStyle:{color:C.tx3,width:1.5,type:'dashed'},symbol:'none'}]}));
  mk(ch[3], baseOpt({ legend:{show:false}, grid:{left:58,right:22,top:20,bottom:44},
    xAxis: Object.assign(axisY('spend', v=>(v/1e5).toFixed(0)+'L'),{type:'value'}),
    yAxis: axisY('conversion %'),
    tooltip:{backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`<b>${p.data[2]}</b><br>spend ${inr(p.data[0])}<br>conv ${pct(p.data[1],2)}`},
    series:[{type:'scatter',symbolSize:9,
      data:r.map(x=>[+x.spend,+x.campaign_conv_pct||0,x.campaign_name]),
      itemStyle:{color:p=>p.data[1]<1?C.bad:C.acc,opacity:.75}}]}));
};

V.funnel = () => {
  const f = D.funnel, dev = D.funnel_device, nr = D.new_returning, mix = D.traffic_mix;
  const worst = [...dev].sort((a,b)=>a.checkout_completion_pct-b.checkout_completion_pct)[0];
  const best  = [...dev].sort((a,b)=>b.checkout_completion_pct-a.checkout_completion_pct)[0];
  const body = `
   ${NOTICE}
   <div class="kpis">
     ${f.map(s=>kpi(s.stage, num(s.sessions_at_stage),
        s.step_no===1?'100%':`${pct(s.step_conversion_pct)} of previous`)).join('')}
     ${kpi('Session conversion', pct(f[4].cumulative_pct,2))}
   </div>
   <div class="grid g23">
     ${card('Funnel','Each stage is conditional on the one before it','','chart lg')}
     ${card('Funnel by device','Percentage of the previous step','','chart lg')}
   </div>
   ${insight('Bottleneck', `Every device reaches checkout at a near identical rate
     (${dev.map(d=>`${d.device_type} ${pct(d.checkout_pct)}`).join(', ')}), and then
     <b>${worst.device_type}</b> completes at <b>${pct(worst.checkout_completion_pct)}</b>
     against <b>${best.device_type}</b> at <b>${pct(best.checkout_completion_pct)}</b>.
     The gap of <b>${(best.checkout_completion_pct-worst.checkout_completion_pct).toFixed(1)} points</b>
     appears only at the final step, which points at the checkout experience rather than at traffic
     quality or product interest. <b>${num(worst.abandoned_checkouts)}</b>
     ${worst.device_type.toLowerCase()} checkouts were abandoned in the period.`)}
   <div class="grid g2">
     ${card('Conversion: new against returning','Monthly session conversion')}
     ${card('Traffic mix by month','Share of sessions by channel')}
   </div>
   <div class="card" style="margin-top:12px"><h3>Device detail</h3>${table(dev,[
      {t:'Device',k:'device_type'},{t:'Sessions',k:'sessions',n:1,f:v=>num(v)},
      {t:'Product view',k:'product_view_pct',n:1,f:v=>pct(v)},
      {t:'Add to cart',k:'cart_pct',n:1,f:v=>pct(v)},
      {t:'Checkout',k:'checkout_pct',n:1,f:v=>pct(v)},
      {t:'Completion',k:'checkout_completion_pct',n:1,f:v=>pct(v)},
      {t:'Session conv',k:'session_conv_pct',n:1,f:v=>pct(v,2)},
      {t:'Abandoned',k:'abandoned_checkouts',n:1,f:v=>num(v)}])}</div>`;
  render(body);
  const ch = document.querySelectorAll('.chart');
  mk(ch[0], baseOpt({ legend:{show:false}, grid:{left:10,right:10,top:14,bottom:14},
    tooltip:{trigger:'item',backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`${p.name}<br><b>${num(p.value)}</b>`},
    series:[{type:'funnel',left:'6%',right:'6%',top:10,bottom:10,minSize:'26%',
      gap:3, label:{color:C.tx,fontSize:11,formatter:p=>`${p.name}  ${num(p.value)}`},
      itemStyle:{borderColor:C.sur,borderWidth:2},
      data:f.map((s,i)=>({name:s.stage,value:s.sessions_at_stage,
        itemStyle:{color:SERIES[i]}}))}]}));
  const steps=[['product_view_pct','Product view'],['cart_pct','Add to cart'],
               ['checkout_pct','Checkout'],['checkout_completion_pct','Completion']];
  mk(ch[1], baseOpt({ xAxis: axisX(dev.map(d=>d.device_type)), yAxis: axisY('% of prior step'),
    legend:{bottom:0,textStyle:{color:C.tx3},data:steps.map(s=>s[1])},
    series: steps.map((s,i)=>({name:s[1],type:'bar',data:dev.map(d=>+d[s[0]]),
      itemStyle:{color:SERIES[i],borderRadius:[3,3,0,0]},barMaxWidth:26}))}));
  const months=[...new Set(nr.map(r=>r.month_key))];
  mk(ch[2], baseOpt({ xAxis: axisX(months.map(mlabel)), yAxis: axisY('conversion %'),
    legend:{bottom:0,textStyle:{color:C.tx3},data:['New','Returning']},
    series:['New','Returning'].map((t,i)=>({name:t,type:'line',smooth:true,
      data:months.map(m=>{const r=nr.find(x=>x.month_key===m&&x.visitor_type===t);return r?+r.conv_pct:null;}),
      lineStyle:{width:2,color:SERIES[i]},itemStyle:{color:SERIES[i]},symbolSize:5}))}));
  const chans=[...new Set(mix.map(r=>r.channel_name))];
  const mm=[...new Set(mix.map(r=>r.month_key))];
  mk(ch[3], baseOpt({ xAxis: axisX(mm.map(mlabel)), yAxis: axisY('share %'),
    legend:{bottom:0,textStyle:{color:C.tx3,fontSize:10},itemWidth:9},
    series: chans.map((cn,i)=>({name:cn,type:'line',stack:'t',areaStyle:{opacity:.72},
      lineStyle:{width:0},symbol:'none',itemStyle:{color:SERIES[i%SERIES.length]},
      data:mm.map(m=>{const r=mix.find(x=>x.month_key===m&&x.channel_name===cn);return r?+r.share_of_month_pct:0;})}))}));
};

V.customer = () => {
  const seg=D.segment, rep=D.repeat, co=D.cohort, rfm=D.rfm;
  const buyers=seg.reduce((a,b)=>a+(+b.buyers),0), reg=seg.reduce((a,b)=>a+(+b.registered),0);
  const revtot=seg.reduce((a,b)=>a+(+b.net_revenue),0);
  const atRisk=rfm.find(r=>r.rfm_segment==='At risk high value');
  const body=`
   ${NOTICE}
   <div class="kpis">
     ${kpi('Buying customers', num(buyers))}
     ${kpi('Registered accounts', num(reg))}
     ${kpi('Activation rate', pct(100*buyers/reg))}
     ${kpi('Revenue per customer', inr(revtot/buyers))}
     ${kpi('Avg 90-day repeat', pct(rep.reduce((a,b)=>a+(+b.repeat_90d_pct),0)/rep.length))}
     ${kpi('Orders per buyer', (seg.reduce((a,b)=>a+(+b.orders),0)/buyers).toFixed(2))}
   </div>
   <div class="grid g2">
     ${card('Segment value','Bubble size is buying customers','','chart lg')}
     ${card('Cohort retention','Share of each cohort still ordering, by months since first order','','chart lg')}
   </div>
   ${atRisk?insight('Retention priority', `<b>${num(atRisk.customers)} customers</b> score low on recency
      but high on monetary value, carrying <b>${inr(atRisk.revenue)}</b> of historic revenue between them,
      at an average of <b>${num(atRisk.avg_recency_days)} days</b> since their last order. They are the
      highest value group not currently buying, and the natural first target for a win-back programme.`):''}
   <div class="grid g2">
     ${card('RFM segments by revenue','Recency, frequency and monetary quintiles')}
     ${card('90-day repeat rate by cohort','Share buying again within 90 days of their first order')}
   </div>
   <div class="card" style="margin-top:12px"><h3>Segment detail</h3>${table(seg,[
     {t:'Segment',k:'segment'},{t:'Registered',k:'registered',n:1,f:v=>num(v)},
     {t:'Buyers',k:'buyers',n:1,f:v=>num(v)},{t:'Activation',k:'activation_pct',n:1,f:v=>pct(v)},
     {t:'Orders / buyer',k:'orders_per_buyer',n:1,f:v=>Number(v).toFixed(2)},
     {t:'AOV',k:'avg_order_value',n:1,f:inr},{t:'Net revenue',k:'net_revenue',n:1,f:inr},
     {t:'Revenue / customer',k:'revenue_per_customer',n:1,f:inr},
     {t:'Margin',k:'margin_pct',n:1,f:v=>pct(v)}])}</div>`;
  render(body);
  const ch=document.querySelectorAll('.chart');
  mk(ch[0], baseOpt({ legend:{show:false}, grid:{left:70,right:26,top:20,bottom:44},
    xAxis: Object.assign(axisY('avg order value', v=>(v/1e5).toFixed(1)+'L'),{type:'value'}),
    yAxis: axisY('revenue per customer', v=>(v/1e5).toFixed(0)+'L'),
    tooltip:{backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`<b>${p.data[3]}</b><br>AOV ${inr(p.data[0])}<br>rev/customer ${inr(p.data[1])}<br>${num(p.data[2])} buyers`},
    series:[{type:'scatter',symbolSize:d=>Math.max(10,Math.min(44,Math.sqrt(d[2])*0.75)),
      data:seg.map(s=>[+s.avg_order_value,+s.revenue_per_customer,+s.buyers,s.segment]),
      label:{show:true,position:'top',color:C.tx2,fontSize:10,formatter:p=>p.data[3]},
      itemStyle:{color:p=>SERIES[p.dataIndex%SERIES.length],opacity:.8}}]}));
  const cohorts=[...new Set(co.map(r=>r.cohort_month))].sort();
  const maxms=Math.max(...co.map(r=>+r.months_since));
  const cells=[]; co.forEach(r=>cells.push([+r.months_since,cohorts.indexOf(r.cohort_month),+r.retention_pct]));
  mk(ch[1], baseOpt({ legend:{show:false}, grid:{left:66,right:26,top:16,bottom:52},
    tooltip:{backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`cohort ${mlabel(cohorts[p.data[1]])}<br>+${p.data[0]} months<br><b>${pct(p.data[2])}</b>`},
    xAxis:Object.assign(axisX([...Array(maxms+1).keys()].map(String)),{name:'months since first order',
      nameLocation:'middle',nameGap:26,nameTextStyle:{color:C.tx3,fontSize:10}}),
    yAxis:axisX(cohorts.map(mlabel)),
    visualMap:{min:0,max:100,calculable:false,show:false,
      inRange:{color:['#132033','#1C3C63','#2B63A8','#4C8DFF']}},
    series:[{type:'heatmap',data:cells,itemStyle:{borderColor:C.sur,borderWidth:1.5}}]}));
  mk(ch[2], baseOpt({ legend:{show:false}, grid:{left:140,right:26,top:16,bottom:28},
    xAxis: axisY('', v=>(v/1e7).toFixed(0)+'Cr'),
    yAxis: axisX([...rfm].sort((a,b)=>a.revenue-b.revenue).map(r=>r.rfm_segment)),
    tooltip:{trigger:'item',backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`${p.name}<br><b>${inr(p.value)}</b>`},
    series:[{type:'bar',data:[...rfm].sort((a,b)=>a.revenue-b.revenue).map(r=>+r.revenue),
      itemStyle:{color:C.vio,borderRadius:[0,3,3,0]},barMaxWidth:17}]}));
  mk(ch[3], baseOpt({ legend:{show:false},
    xAxis: axisX(rep.map(r=>mlabel(r.cohort_month))), yAxis: axisY('repeat %'),
    series:[{type:'bar',data:rep.map(r=>+r.repeat_90d_pct),
      itemStyle:{color:C.good,borderRadius:[3,3,0,0]},barMaxWidth:28}]}));
};

V.product = () => {
  const cat=D.category, bulk=D.bulk, top=D.top_products;
  const rev=cat.reduce((a,b)=>a+(+b.net_revenue),0), gp=cat.reduce((a,b)=>a+(+b.gross_profit),0);
  const dilut=cat.filter(c=>c.share_gap_pts<-3);
  const b=bulk.find(x=>x.order_type==='Bulk'), s=bulk.find(x=>x.order_type==='Standard');
  const body=`
   ${NOTICE}
   <div class="kpis">
     ${kpi('Categories', num(cat.length))}
     ${kpi('Net revenue', inr(rev))}
     ${kpi('Gross profit', inr(gp))}
     ${kpi('Blended margin', pct(100*gp/rev))}
     ${kpi('Units sold', num(cat.reduce((a,b)=>a+(+b.units),0)))}
     ${b&&s?kpi('Bulk AOV multiple', (b.aov/s.aov).toFixed(2)+'x'):''}
   </div>
   <div class="grid g2">
     ${card('Revenue share against profit share','Where the two diverge, margin is being diluted')}
     ${card('Bulk against standard orders','Average order value by order type')}
   </div>
   ${insight('Commercial read', `${dilut.length?`<b>${dilut.map(c=>c.category).join(' and ')}</b>
      ${dilut.length>1?'take':'takes'} a larger share of revenue than of profit
      (${dilut.map(c=>c.share_gap_pts.toFixed(1)+' pts').join(', ')}).`:'No category diverges by more than 3 points between revenue and profit share.'}
      ${b&&s?`Bulk orders average <b>${inr(b.aov)}</b> against <b>${inr(s.aov)}</b> for standard,
      a <b>${(b.aov/s.aov).toFixed(1)}x</b> multiple, at a margin of ${pct(b.margin_pct)} against
      ${pct(s.margin_pct)}. Bulk buys volume at a lower rate, so growth in bulk share lifts revenue
      and dilutes blended margin at the same time.`:''}`)}
   <div class="card" style="margin-top:12px"><h3>Category detail</h3>${table(cat,[
     {t:'Category',k:'category'},{t:'Orders',k:'orders',n:1,f:v=>num(v)},
     {t:'Units',k:'units',n:1,f:v=>num(v)},{t:'Net revenue',k:'net_revenue',n:1,f:inr},
     {t:'Gross profit',k:'gross_profit',n:1,f:inr},{t:'Margin',k:'margin_pct',n:1,f:v=>pct(v)},
     {t:'Revenue share',k:'revenue_share_pct',n:1,f:v=>pct(v)},
     {t:'Profit share',k:'profit_share_pct',n:1,f:v=>pct(v)},
     {t:'Gap',k:'share_gap_pts',n:1,sign:1,f:v=>Number(v).toFixed(1)+' pts'}])}</div>
   <div class="card" style="margin-top:12px"><h3>Top products by gross profit</h3>${table(top,[
     {t:'Product',k:'product_name'},{t:'Category',k:'category'},
     {t:'Units',k:'units',n:1,f:v=>num(v)},{t:'Revenue',k:'revenue',n:1,f:inr},
     {t:'Gross profit',k:'gross_profit',n:1,f:inr}])}</div>`;
  render(body);
  const ch=document.querySelectorAll('.chart');
  mk(ch[0], baseOpt({ xAxis: axisX(cat.map(c=>c.category),22), yAxis: axisY('share %'),
    legend:{bottom:0,textStyle:{color:C.tx3},data:['Revenue share','Profit share']},
    series:[
      {name:'Revenue share',type:'bar',data:cat.map(c=>+c.revenue_share_pct),
       itemStyle:{color:C.acc,borderRadius:[3,3,0,0]},barMaxWidth:20},
      {name:'Profit share',type:'bar',data:cat.map(c=>+c.profit_share_pct),
       itemStyle:{color:C.good,borderRadius:[3,3,0,0]},barMaxWidth:20}]}));
  mk(ch[1], baseOpt({ legend:{show:false}, xAxis: axisX(bulk.map(x=>x.order_type)),
    yAxis: axisY('', v=>(v/1e5).toFixed(1)+'L'),
    tooltip:{trigger:'item',backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx},
      formatter:p=>`${p.name}<br>AOV <b>${inr(p.value)}</b>`},
    series:[{type:'bar',data:bulk.map(x=>+x.aov),barMaxWidth:76,
      itemStyle:{color:p=>p.dataIndex===0?C.warn:C.acc,borderRadius:[3,3,0,0]},
      label:{show:true,position:'top',color:C.tx2,fontSize:11,formatter:p=>inr(p.value)}}]}));
};

V.ops = () => {
  const dp=D.delivery, link=D.delivery_link, ret=D.returns;
  const tot=dp.reduce((a,b)=>a+(+b.deliveries),0), ot=dp.reduce((a,b)=>a+(+b.on_time),0);
  const late=link.find(l=>l.delivery_outcome==='Late'), ontime=link.find(l=>l.delivery_outcome==='On time');
  const regions=[...new Set(dp.map(r=>r.region))], months=[...new Set(dp.map(r=>r.month_key))].sort();
  const body=`
   ${NOTICE}
   <div class="kpis">
     ${kpi('Deliveries', num(tot))}
     ${kpi('On-time rate', pct(100*ot/tot))}
     ${kpi('Avg CSAT', (link.reduce((a,b)=>a+b.avg_csat*b.feedback_count,0)/link.reduce((a,b)=>a+b.feedback_count,0)).toFixed(2))}
     ${kpi('Units returned', num(ret.reduce((a,b)=>a+(+b.units_returned),0)))}
     ${kpi('Refunds', inr(ret.reduce((a,b)=>a+(+b.refunds),0)))}
   </div>
   <div class="card"><h3>On-time delivery by region</h3>
     <div class="ch">Dotted line is the 85% service level</div><div class="chart lg"></div></div>
   ${late&&ontime?insight('Delivery, satisfaction and repeat buying',
     `Late deliveries score <b>${late.avg_csat}</b> CSAT against <b>${ontime.avg_csat}</b> for on-time,
      and raise support tickets at <b>${pct(late.support_ticket_pct)}</b> against
      <b>${pct(ontime.support_ticket_pct)}</b>. The 90-day repeat rate differs by far less:
      <b>${pct(late.repeat_90d_pct)}</b> against <b>${pct(ontime.repeat_90d_pct)}</b>, a gap of only
      <b>${(ontime.repeat_90d_pct-late.repeat_90d_pct).toFixed(1)} points</b>.
      <br><br><b>This is observational, not causal.</b> Late deliveries are not randomly assigned;
      they concentrate in specific regions and months that differ in other ways. The honest reading is
      that late delivery has a large, immediate effect on how customers feel and a much smaller
      measurable effect on whether they buy again. Size the revenue exposed
      (<b>${inr(late.revenue)}</b> sits on late deliveries) before funding a logistics programme, and
      confirm with a controlled test.`):''}
   <div class="grid g2">
     ${card('Return rate by category','Refund value as a share of category revenue')}
     ${card('Return-adjusted margin','Gross margin after refunds')}
   </div>
   <div class="card" style="margin-top:12px"><h3>Returns detail</h3>${table(ret,[
     {t:'Category',k:'category'},{t:'Units',k:'units',n:1,f:v=>num(v)},
     {t:'Net revenue',k:'net_revenue',n:1,f:inr},
     {t:'Units returned',k:'units_returned',n:1,f:v=>num(v)},
     {t:'Refunds',k:'refunds',n:1,f:inr},
     {t:'Unit return rate',k:'unit_return_rate_pct',n:1,f:v=>pct(v)},
     {t:'Value return rate',k:'value_return_rate_pct',n:1,f:v=>pct(v)},
     {t:'Return-adj margin',k:'return_adjusted_margin_pct',n:1,f:v=>pct(v)}])}</div>`;
  render(body);
  const ch=document.querySelectorAll('.chart');
  mk(ch[0], baseOpt({ xAxis: axisX(months.map(mlabel)), yAxis: axisY('on-time %'),
    legend:{bottom:0,textStyle:{color:C.tx3},data:regions},
    series: regions.map((rg,i)=>({name:rg,type:'line',smooth:true,
      lineStyle:{width:2,color:SERIES[i]},itemStyle:{color:SERIES[i]},symbolSize:4,
      data:months.map(m=>{const r=dp.find(x=>x.month_key===m&&x.region===rg);return r?+r.on_time_pct:null;}),
      markLine:i===0?{silent:true,symbol:'none',lineStyle:{color:C.warn,type:'dotted'},
        label:{color:C.tx3,fontSize:10,formatter:'85% SLA'},data:[{yAxis:85}]}:undefined}))}));
  const rs=[...ret].sort((a,b)=>a.value_return_rate_pct-b.value_return_rate_pct);
  mk(ch[1], baseOpt({ legend:{show:false}, grid:{left:140,right:26,top:16,bottom:28},
    xAxis: axisY('', v=>v+'%'), yAxis: axisX(rs.map(r=>r.category)),
    tooltip:{trigger:'item',backgroundColor:C.sur2,borderColor:C.line,textStyle:{color:C.tx}},
    series:[{type:'bar',data:rs.map(r=>+r.value_return_rate_pct),
      itemStyle:{color:C.bad,borderRadius:[0,3,3,0]},barMaxWidth:17}]}));
  mk(ch[2], baseOpt({ legend:{show:false}, grid:{left:140,right:26,top:16,bottom:28},
    xAxis: axisY('', v=>v+'%'),
    yAxis: axisX([...ret].sort((a,b)=>a.return_adjusted_margin_pct-b.return_adjusted_margin_pct).map(r=>r.category)),
    series:[{type:'bar',
      data:[...ret].sort((a,b)=>a.return_adjusted_margin_pct-b.return_adjusted_margin_pct).map(r=>+r.return_adjusted_margin_pct),
      itemStyle:{color:C.good,borderRadius:[0,3,3,0]},barMaxWidth:17}]}));
};

V.init = () => {
  const rows = D.initiatives.map(r=>{
    const att = 100*r.actual_value/r.target_value;
    return Object.assign({}, r, {att, variance: att-100,
      util: 100*r.budget_spent/r.budget_allocated,
      status: att>=95?'Green':att>=80?'Amber':'Red'});
  });
  const cnt = s=>rows.filter(r=>r.status===s).length;
  const body=`
   ${NOTICE}
   <div class="kpis">
     ${kpi('Initiatives', num(rows.length))}
     ${kpi('On track', num(cnt('Green')))}
     ${kpi('At risk', num(cnt('Amber')))}
     ${kpi('Off track', num(cnt('Red')))}
     ${kpi('Budget allocated', inr(rows.reduce((a,b)=>a+(+b.budget_allocated),0)))}
     ${kpi('Budget spent', inr(rows.reduce((a,b)=>a+(+b.budget_spent),0)))}
   </div>
   <div class="notice" style="border-left-color:var(--acc)">RAG rule: Green at or above 95% of
     target, Amber 80 to 95%, Red below 80%. Applied to cumulative attainment against cumulative target.</div>
   ${rows.map(r=>`
     <div class="init">
       <div class="hd">
         <span class="pill ${r.status==='Red'?'p-red':r.status==='Amber'?'p-amb':'p-grn'}">${r.status}</span>
         <span class="ttl">${r.initiative_id} · ${r.initiative_name}</span>
       </div>
       <div class="meta">${r.business_objective} · owner ${r.owner_role} ·
         ${String(r.start_date).slice(0,10)} to ${String(r.end_date).slice(0,10)} ·
         KPI <code>${r.target_kpi_name}</code></div>
       <div class="bar"><i style="width:${Math.min(100,r.att).toFixed(1)}%;
         background:${r.status==='Red'?C.bad:r.status==='Amber'?C.warn:C.good}"></i></div>
       <div class="stats">
         <span>Attainment <b>${pct(r.att)}</b></span>
         <span>Variance <b>${r.variance>=0?'+':''}${r.variance.toFixed(1)} pts</b></span>
         <span>Budget used <b>${pct(r.util)}</b> of ${inr(r.budget_allocated)}</span>
         <span>Milestones <b>${r.milestones_done}/${r.months_tracked}</b></span>
       </div>
       <div class="act">Next action: ${r.status==='Red'?'Escalate to owner, re-plan or stop':
         r.status==='Amber'?'Weekly review until back on plan':'Continue, no intervention'}</div>
     </div>`).join('')}`;
  render(body);
};

V.dq = () => {
  const dq=D.dq, pipe=D.pipeline, rc=D.rowcounts;
  const passed=dq.filter(t=>t.passed).length;
  const body=`
   ${NOTICE}
   <div class="kpis">
     ${kpi('Tests passed', `${passed}/${dq.length}`, passed===dq.length?'all green':'investigate',
            passed===dq.length?'up':'down')}
     ${kpi('Rows in warehouse', num(rc.reduce((a,b)=>a+(+b.n),0)))}
     ${kpi('Pipeline steps logged', num(pipe.length))}
     ${kpi('Rejected rows', num(pipe.reduce((a,b)=>a+(+b.rejected_records||0),0)))}
     ${kpi('Last refresh', String(D.generated_at).replace('T',' ').slice(0,16))}
   </div>
   <div class="grid g32">
     <div class="card"><h3>Data quality tests</h3>
       <div class="ch">Each row is one assertion run against the warehouse</div>
       ${table(dq,[{t:'Test',k:'test_name'},{t:'Category',k:'category'},
         {t:'Observed',k:'observed',n:1},{t:'Threshold',k:'threshold',n:1},
         {t:'Result',k:'passed',f:v=>v?'<span class="pill p-grn">PASS</span>':'<span class="pill p-red">FAIL</span>'}])}
     </div>
     <div class="card"><h3>Row counts</h3><div class="ch">Loaded into the mart schema</div>
       ${table(rc,[{t:'Table',k:'t'},{t:'Rows',k:'n',n:1,f:v=>num(v)}])}</div>
   </div>
   <div class="card" style="margin-top:12px"><h3>Pipeline execution history</h3>
     <div class="ch">Written by the loader to ops.pipeline_audit on every run</div>
     ${table(pipe,[{t:'Step',k:'pipeline_step'},
       {t:'Started',k:'started_at',f:v=>String(v).replace('T',' ').slice(0,19)},
       {t:'Duration (s)',k:'duration_seconds',n:1,f:v=>Number(v).toFixed(2)},
       {t:'Source',k:'source_records',n:1,f:v=>num(v)},
       {t:'Loaded',k:'loaded_records',n:1,f:v=>num(v)},
       {t:'Rejected',k:'rejected_records',n:1,f:v=>num(v)},
       {t:'Status',k:'status',f:v=>v==='success'?'<span class="pill p-grn">success</span>':`<span class="pill p-red">${v}</span>`}])}
   </div>`;
  render(body);
};


V.agent = () => {
  const F = D.agent;
  const n = s => F.filter(f=>f.severity===s).length;
  const SEV = {high:['p-red','High'], medium:['p-amb','Medium'], info:['p-blu','Context'],
               clear:['p-grn','Clear'], error:['p-red','Rule error']};
  const body = `
   ${NOTICE}
   <div class="agent-hero">
     <div class="ah-l">
       <div class="ah-t">Analyst agent</div>
       <div class="ah-s">${F.length} deterministic rules ran against the warehouse.
         Each finding carries the numbers it rests on, the rule that fired and the query behind it.</div>
       <div class="ah-contract">
         <span>Rules decide, no model judges</span>
         <span>No finding without evidence</span>
         <span>Nothing acts by itself</span>
         <span>Confidence is stated</span>
       </div>
     </div>
     <div class="ah-r">
       <div class="ah-n"><b style="color:var(--bad)">${n('high')}</b><span>high</span></div>
       <div class="ah-n"><b style="color:var(--warn)">${n('medium')}</b><span>medium</span></div>
       <div class="ah-n"><b style="color:var(--acc)">${n('info')}</b><span>context</span></div>
       <div class="ah-n"><b style="color:var(--good)">${n('clear')}</b><span>clear</span></div>
     </div>
   </div>
   ${F.map(f=>{
     const sv = SEV[f.severity]||['p-amb',f.severity];
     const clear = f.severity==='clear';
     return `<div class="finding ${f.severity}">
       <div class="f-hd">
         <span class="pill ${sv[0]}">${sv[1]}</span>
         <span class="f-id">${f.id}</span>
         <span class="f-ti">${f.title}</span>
         <span class="spacer"></span>
         <span class="f-cat">${f.category}</span>
       </div>
       <div class="f-head">${f.headline}</div>
       ${clear?'':`
       ${f.evidence.length?`<div class="f-sec"><span class="f-lab">Evidence</span>
         <ul>${f.evidence.map(e=>`<li>${e}</li>`).join('')}</ul></div>`:''}
       <div class="f-grid">
         <div><span class="f-lab">Rule that fired</span><code>${f.rule}</code></div>
         <div><span class="f-lab">Confidence</span><span>${f.confidence}</span></div>
         <div><span class="f-lab">Source</span><code>${f.source}</code></div>
       </div>
       ${f.impact?`<div class="f-sec"><span class="f-lab">Impact if acted on</span><div>${f.impact}</div></div>`:''}
       <div class="f-act"><span class="f-lab">Recommended action</span><div>${f.action}</div>
         <div class="f-ap">Proposed only. A human approves before anything changes.</div></div>`}
     </div>`;
   }).join('')}`;
  render(body);
};

/* ---------- shell ---------- */
const TITLES = {
  exec:['Executive overview','Business performance and the drivers behind the movement'],
  campaign:['Campaign performance','Spend efficiency, acquisition cost and where budget should move'],
  funnel:['Traffic and conversion funnel','Where sessions come from and where buyers drop out'],
  customer:['Customer intelligence','Who buys, who returns and who is worth retaining'],
  product:['Product and commercial performance','What sells, what earns, and what discounting costs'],
  ops:['Customer experience and operations','Delivery reliability, returns and what they are associated with'],
  init:['Business initiative tracker','Target against actual, budget utilisation and what needs intervention'],
  dq:['Data quality and pipeline monitoring','Whether the numbers on the other seven views can be trusted'],
  agent:['Analyst agent','Deterministic rules that read the warehouse and propose action'],
};
const FOOT = `<div class="ftr">
  CommerceIQ · independent analytics portfolio project · PostgreSQL star schema,
  19 documented SQL analyses, idempotent Python ETL, ECharts console.<br>
  All data is synthetic and generated from a seeded simulator. No company data is used and no
  affiliation is implied. <a href="https://github.com/arpita-at/commerceiq">Source and documentation</a>.
</div>`;

function render(html){
  charts.forEach(c=>c.dispose()); charts=[];
  document.getElementById('body').innerHTML = html + FOOT;
}

function go(v){
  document.querySelectorAll('#nav button').forEach(b=>b.classList.toggle('on', b.dataset.v===v));
  document.getElementById('ttl').textContent = TITLES[v][0];
  document.getElementById('sub').textContent = TITLES[v][1];
  V[v]();
  window.scrollTo({top:0});
  history.replaceState(null,'','#'+v);
}

fetch('data/commerceiq.json').then(r=>r.json()).then(d=>{
  D = d;
  document.getElementById('gen').textContent = String(d.generated_at).replace('T',' ').slice(0,16);
  document.getElementById('rowtot').textContent = num(d.rowcounts.reduce((a,b)=>a+(+b.n),0));
  const p = d.dq.filter(t=>t.passed).length;
  document.getElementById('dqchip').textContent = `${p}/${d.dq.length} pass`;
  document.querySelectorAll('#nav button').forEach(b=>b.onclick=()=>go(b.dataset.v));
  const pick = () => {
    const v = (location.hash || '#exec').slice(1);
    return v in V ? v : 'exec';
  };
  go(pick());
  // a deep link shared with a colleague must work on back, forward and paste,
  // not only on a cold load
  window.addEventListener('hashchange', () => go(pick()));
}).catch(e=>{
  document.getElementById('body').innerHTML =
    `<div class="notice">Could not load data/commerceiq.json: ${e}. Run
     <code>python src/reporting/export_json.py</code> first, then serve this folder over HTTP.</div>`;
});
