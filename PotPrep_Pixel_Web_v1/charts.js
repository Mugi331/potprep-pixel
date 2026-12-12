/** Tiny no-dependency SVG charts. All displayed numbers come from archived records. */
const NS='http://www.w3.org/2000/svg';
function svgEl(tag,attrs={}){const e=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);return e;}
export function movingMean(values,windowSize=24){let sum=0;return values.map((v,i)=>{sum+=v;if(i>=windowSize)sum-=values[i-windowSize];return sum/Math.min(i+1,windowSize);});}
function safeRange(series){let a=[];for(const s of series)for(const v of s.values)if(Number.isFinite(Number(v)))a.push(Number(v));const lo=Math.min(...a,0),hi=Math.max(...a,1);return[lo,hi];}
export function lineChart(el,series,{height=210,maxPoints=230,yLabel='',min=null,max=null}={}){
 if(!el)return;el.innerHTML='';
 if(!series.length || !series.some(x=>x.values.length)){el.innerHTML='<p class="empty-state">No logged data for this view.</p>';return;}
 const W=640,H=height,p={l:50,r:16,t:14,b:30};const svg=svgEl('svg',{viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':`${series.map(s=>s.label).join(' and ')} timeline`});
 let [lo,hi]=safeRange(series);if(min!==null)lo=min;if(max!==null)hi=max;if(hi===lo)hi=lo+1;const range=hi-lo;
 for(let k=0;k<=4;k++){
  const value=lo+range*(4-k)/4,y=p.t+(H-p.t-p.b)*k/4;
  svg.append(svgEl('line',{x1:p.l,y1:y,x2:W-p.r,y2:y,stroke:'#F1E8DC','stroke-width':1}));
  const text=svgEl('text',{x:p.l-7,y:y+3,'text-anchor':'end',fill:'#A78B7B','font-size':10});text.textContent=yLabel==='%'?`${Math.round(value)}%`:Math.round(value*10)/10;svg.append(text);
 }
 for(const s of series){
  const v=s.values,step=Math.max(1,Math.ceil(v.length/maxPoints)),pts=[];
  for(let i=0;i<v.length;i+=step){const x=p.l+(W-p.l-p.r)*i/Math.max(1,v.length-1);const y=p.t+(H-p.t-p.b)*(hi-Number(v[i]))/range;pts.push(`${x.toFixed(2)},${y.toFixed(2)}`);}
  if(pts.length)svg.append(svgEl('polyline',{points:pts.join(' '),fill:'none',stroke:s.color||'#E68A58','stroke-width':2.6,'stroke-linejoin':'round','stroke-linecap':'round'}));
 }
 const axis=svgEl('text',{x:W-p.r,y:H-7,'text-anchor':'end',fill:'#A78B7B','font-size':10});axis.textContent=`${Math.max(...series.map(s=>s.values.length))} observations`;svg.append(axis);
 const legend=svgEl('g',{});let x=55;for(const s of series){legend.append(svgEl('rect',{x,y:H-20,width:8,height:8,rx:2,fill:s.color||'#E68A58'}));const t=svgEl('text',{x:x+12,y:H-13,fill:'#997C69','font-size':10});t.textContent=s.label;legend.append(t);x+=Math.min(180,45+s.label.length*6.6);}svg.append(legend);el.append(svg);
}
export function activityChart(el,timeline,minute){
 const list=timeline.filter(r=>r.minute>=minute-150&&r.minute<=minute);
 lineChart(el,[
  {label:'Ready',color:'#91AE71',values:list.map(x=>x.ready_sets)},
  {label:'Assembling',color:'#E68A58',values:list.map(x=>x.wip_sets)},
  {label:'Waiting',color:'#CE8584',values:list.map(x=>x.waiting_customers)},
 ],{height:180,maxPoints:150,min:0});
}
