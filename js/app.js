/* WealthLens shared helpers */
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const fmtPct=(v,d=1)=>v==null?'—':(v*100).toFixed(d)+'%';
const fmtPctS=(v,d=1)=>v==null?'—':(v>=0?'+':'')+(v*100).toFixed(d)+'%';
const fmtNum=(v,d=2)=>v==null?'—':Number(v).toLocaleString('en-IN',{maximumFractionDigits:d});
const fmtCr=v=>v==null?'—':v>=1e12?('₹'+(v/1e12).toFixed(1)+' lakh Cr'):v>=1e7?('₹'+(v/1e7).toFixed(0)+' Cr'):fmtNum(v,0);
const cls=v=>v==null?'flat':v>0?'up':v<0?'dn':'flat';
const scoreCls=v=>v>=65?'':v>=45?'mid':'low';
function spark(data,{w=120,h=44,color}={}){
  if(!data||data.length<2)return '';
  const mn=Math.min(...data),mx=Math.max(...data),rg=mx-mn||1;
  const pts=data.map((v,i)=>[i/(data.length-1)*w,h-3-(v-mn)/rg*(h-6)]);
  const d=pts.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+','+p[1].toFixed(1)).join(' ');
  const c=color||(data[data.length-1]>=data[0]?'#34d399':'#f43f5e');
  const gid='g'+Math.random().toString(36).slice(2,7);
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
    <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="${c}" stop-opacity=".35"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></linearGradient></defs>
    <path d="${d} L${w},${h} L0,${h} Z" fill="url(#${gid})"/><path d="${d}" fill="none" stroke="${c}" stroke-width="1.8"/></svg>`;
}
async function loadJSON(p){const r=await fetch(p+'?v='+BUILD);return r.json();}
const BUILD='2';
function nav(page){
  const items=[['index.html','⌂','Home'],['stocks.html','▲','Stocks'],['funds.html','◆','Funds'],['sectors.html','▦','Sectors'],['goals.html','◎','Goals'],['news.html','≡','News']];
  document.write(`<nav class="tabs">${items.map(([h,i,t])=>`<a href="${h}" class="${location.pathname.endsWith(h)||(page===h)?'on':''}"><span>${i}</span>${t}</a>`).join('')}</nav>`);
}
function header(title,asof){
  document.write(`<header class="top"><div class="wrap"><div class="logo">Wealth<b>Lens</b></div>
  <div class="tag">${title}${asof?'<br>Data: '+asof:''}</div></div></header>`);
}
function ago(ts){
  try{const d=new Date(ts),h=(Date.now()-d)/36e5;
  if(h<1)return Math.max(1,Math.round(h*60))+'m ago'; if(h<24)return Math.round(h)+'h ago';
  return Math.round(h/24)+'d ago';}catch(e){return ts;}
}
/* math (unit-tested in node against Python reference) */
function cagr(end,start,days){return Math.pow(end/start,365.25/days)-1;}
function xirr(flows){ // [{d:Date,a:amount}] invests negative, redeem positive
  const t0=flows[0].d/86400000;
  const f=r=>flows.reduce((s,x)=>s+x.a/Math.pow(1+r,(x.d/86400000-t0)/365.25),0);
  let lo=-0.9999,hi=10,flo=f(lo),fhi=f(hi);
  if(flo*fhi>0)return null;
  for(let i=0;i<200;i++){const mid=(lo+hi)/2,fm=f(mid);if(Math.abs(fm)<1e-7)return mid;
    if(flo*fm<0){hi=mid;fhi=fm}else{lo=mid;flo=fm}}
  return (lo+hi)/2;
}
function sipFv(pmt,yrs,ret,step=0){
  let fv=0,mr=Math.pow(1+ret,1/12)-1;
  for(let m=1;m<=yrs*12;m++){const p=pmt*Math.pow(1+step,Math.floor((m-1)/12));fv=(fv+p)*(1+mr);}
  return fv;
}
function sipNeeded(goal,yrs,ret,step=0){
  let lo=0,hi=goal/ (yrs*12) *3 + 1000;
  for(let i=0;i<80;i++){const mid=(lo+hi)/2; if(sipFv(mid,yrs,ret,step)>goal)hi=mid;else lo=mid;}
  return Math.ceil((lo+hi)/2);
}
