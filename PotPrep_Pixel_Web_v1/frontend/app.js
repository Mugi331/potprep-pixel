import {RestaurantScene} from './scene.js';
import {lineChart,activityChart,movingMean} from './charts.js';
const $=id=>document.getElementById(id);
const SCENARIOS={weekday:'Weekday',weekend:'Weekend',holiday:'Holiday',surge:'Surprise Rush',drop:'Surprise Slowdown'};
const CONTROLLER_LABEL={
  'DQN_pure':'DQN · Pure RL','DQN_late_stop':'DQN + late-stop rule','DQN_late_stop_surge':'DQN + late-stop + surge support',
  'PPO_pure':'PPO · Pure RL','PPO_late_stop':'PPO + late-stop rule','PPO_late_stop_surge':'PPO + late-stop + surge support',
  'A2C_pure':'A2C · Pure RL','A2C_late_stop':'A2C + late-stop rule','A2C_late_stop_surge':'A2C + late-stop + surge support',
  'Cutoff_20_15':'8:15 PM cutoff · Rule-only baseline'
};
const COLORS={'DQN':'#E68A58','PPO':'#91AE71','A2C':'#C9889B','Cutoff':'#8D7057'};
const DETAIL={
 DQN:{icon:'🧩',title:'DQN · Deep Q-Network',text:'Learns predicted long-term values for each available preparation quantity (0–8), then selects the action with the highest predicted Q-value. During training it explores with an epsilon-greedy strategy.',bullets:['Value-based method: estimates Q(s, a) using a neural network.','Experience replay and a separate target network help train action values.','The original network consistently over-requested late sets in the diagnostic.','The deployed model is frozen; a late-stop rule is an external business constraint, not learned RL.']},
 PPO:{icon:'🌿',title:'PPO · Proximal Policy Optimization',text:'A policy-gradient actor learns probabilities for preparation actions. PPO limits how abruptly the policy changes during training, using a clipped objective and a value estimate.',bullets:['Policy-based method: learns action probabilities, not a Q-table.','Collects rollout experience, then updates the policy with clipped objectives.','Our selected model serves customers reliably but creates excess food waste in pure RL.','No PPO KL-divergence or policy-loss curves are displayed unless those values were actually logged.']},
 A2C:{icon:'⚖️',title:'A2C · Advantage Actor-Critic',text:'Combines an actor choosing preparation actions with a critic estimating how valuable the restaurant state is. The advantage signal helps the actor learn whether a decision did better than expected.',bullets:['Actor represents the policy; critic estimates V(s).','Learns from shorter on-policy rollouts, using advantage estimates.','Our selected model prepares fewer sets but under-serves demand surges.','The training chart shows actual episode metrics, not fabricated per-update gradient traces.']},
};
const state={config:null,day:null,performance:null,algorithm:'PPO',scenario:'weekday',mode:'late_stop',source:'archive',seed:3000,
  minute:-30,speed:10,playing:false,lastAnimationTime:0,selectedId:null,filter:'core',comparisonScenario:'all',currentTab:'dashboard',
  requestToken:0,lastUiMinute:null,lastActivityBucket:null};
const scene=new RestaurantScene($('restaurantCanvas'),person=>selectPerson(person));
let toastTimer;
function toast(message){const el=$('toast');el.textContent=message;el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),4000);}
function fmtTime(minute){const n=600+Math.floor(Math.max(-30,minute));return `${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`;}
function pct(v,d=1){return `${(Number(v||0)*100).toFixed(d)}%`;}
function num(v,d=1){return Number(v||0).toFixed(d);}
async function getJSON(url,opts={}){
 const r=await fetch(url,opts);
 let body;try{body=await r.json();}catch{body={detail:`HTTP ${r.status}`};}
 if(!r.ok)throw Error(typeof body.detail==='string'?body.detail:`HTTP ${r.status}`);
 return body;
}
function archiveController(){return state.algorithm==='Cutoff'?'Cutoff_20_15':`${state.algorithm}_${state.mode}`;}
function applyAdvancedFields(){
 const baseline=state.algorithm==='Cutoff';$('operationSelect').disabled=baseline;$('rawActionLabel').textContent=baseline?'Rule requested':'AI requested';
 const fresh=$('sourceSelect');fresh.querySelector('option[value="fresh"]').disabled=!state.config?.fresh_inference_enabled;
 if(!state.config?.fresh_inference_enabled && state.source==='fresh'){state.source='archive';fresh.value='archive';}
 $('seedSelect').disabled=state.source==='archive';
 $('demoAvailability').textContent=baseline?'Fixed cutoff is a conventional baseline, not a neural-network policy.':state.config?.fresh_inference_enabled?'Fresh inference is active. Choose 🎲 New random day for a different arrival schedule; checkpoints stay frozen.':'Recorded playback is enabled. Fresh inference requires the NumPy/Gymnasium runtime and REPLAY_ONLY=0.';
}
async function loadDay(){
 const token=++state.requestToken;state.playing=false;updatePlayButton();
 $('playBtn').disabled=true;$('playBtn').textContent='⏳ Loading';
 scene.setDay(null);closeProfile();
 try{
   const value=state.source==='archive'?await getJSON(`/api/replay?controller=${encodeURIComponent(archiveController())}&scenario=${encodeURIComponent(state.scenario)}`):await getJSON('/api/simulate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({algorithm:state.algorithm,scenario:state.scenario,seed:state.seed,mode:state.mode})});
   if(token!==state.requestToken)return;
   state.day=value;state.minute=-30;state.lastUiMinute=null;state.lastActivityBucket=null;
   scene.setDay(value);updateScene();
   $('sceneDayTag').textContent=`${SCENARIOS[state.scenario]} · ${state.source==='archive'?'Recorded':'Freshly generated'}`;
   $('playBtn').disabled=false;updatePlayButton();
 }catch(e){if(token!==state.requestToken)return;state.day=null;$('playBtn').disabled=true;$('playBtn').textContent='Unavailable';toast('Unable to load simulation: '+e.message);}
}
function updatePlayButton(){$('playBtn').textContent=state.playing?'❚❚ Pause':'▶ Play day';$('playBtn').disabled=!state.day;}
function play(){if(!state.day)return;if(state.minute>=719.99)state.minute=-30;state.playing=true;state.lastAnimationTime=performance.now();updatePlayButton();requestAnimationFrame(frame);}
function pause(){state.playing=false;updatePlayButton();}
function frame(now){if(!state.playing||!state.day)return;
 const delta=Math.max(0,Math.min(.08,(now-state.lastAnimationTime)/1000));state.lastAnimationTime=now;
 state.minute=Math.min(720,state.minute+delta*state.speed);
 updateScene();if(state.minute>=720){pause();toast('Closing time! End-of-day waste and fulfilment are now available.');return;}
 requestAnimationFrame(frame);
}
function timelineAt(t){const xs=state.day?.timeline||[];if(!xs.length)return null;return xs[Math.max(0,Math.min(xs.length-1,Math.floor(t)+30))];}
function decisionAt(t){const xs=state.day?.decisions||[];let target=null;for(const d of xs){if(Number(d.decision_minute)<=t)target=d;else break;}return target;}
function updateScene(){
 if(!state.day)return;
 const t=state.minute;scene.setMinute(t);
 $('timeSeek').value=Math.floor(t);$('clockText').textContent=fmtTime(t);$('sceneLiveText').textContent=`${state.playing?'PLAYING':'PAUSED'} · ${fmtTime(t)}`;
 $('admissionStatus').textContent=t<0?'Pre-opening preparation':t<660?'Accepting guests':'Admissions closed';
 if(state.lastUiMinute===Math.floor(t)){updateProfile();return;}state.lastUiMinute=Math.floor(t);
 const row=timelineAt(t);
 if(row){
  for(const[id,key]of [['mReady','ready_sets'],['mWip','wip_sets'],['mWaiting','waiting_customers'],['mDining','dining_customers'],['mServed','served_total'],['mStarted','started_sets_total'],['mAbandoned','abandoned_total'],['mRejected','capacity_rejected_total']])$(id).textContent=row[key]??0;
 }
 $('mWaste').textContent=t>=720?state.day.summary.wasted_sets:'—';
 const d=decisionAt(t);
 if(d){$('lastDecisionTime').textContent=d.decision_clock||fmtTime(d.decision_minute);$('dRaw').textContent=`+${d.raw_policy_action??0}`;$('dApproved').textContent=`+${d.requested_action??0}`;$('dExecuted').textContent=`+${d.executed_action??0}`;
  const over=Number(d.was_overridden)===1||d.override_reason==='late_stop';
  const capped=Number(d.executed_action)<Number(d.requested_action);
  const note=over?'Late-stop safeguard: admissions closed and no customers waiting.':capped?'Kitchen capacity cap limited the request.':'Agent request applied; no supervisor override.';
  $('decisionNote').textContent=note;$('decisionNote').classList.toggle('warn',over);
  $('decisionReward').textContent=`Interval reward: ${num(d.interval_reward,2)} · Cumulative: ${num(d.cumulative_reward,1)}`;
 }
 const evs=(state.day.events||[]).filter(e=>Number(e.minute)<=t&&Number(e.minute)>t-9).slice(-4).reverse();
 const titles={admitted:'A guest arrived',waiting_for_ingredients:'Waiting for ingredients',served:'Hotpot set served 🍲',ingredient_abandoned:'A guest left impatiently',finished_dining:'Guest finished dining',capacity_rejected:'Seats were full',unfulfilled_at_close:'Order unfulfilled at closing'};
 $('sceneEvents').replaceChildren(...evs.map(e=>{
  const x=document.createElement('div');x.className='scene-event-line';
  const tm=document.createElement('span');tm.className='time';tm.textContent=fmtTime(e.minute);
  x.append(tm,document.createTextNode(`${titles[e.event]||e.event} · cust${e.customer_id}`));return x;
 }));
 const bucket=Math.floor(t/5);
 if(state.lastActivityBucket!==bucket){state.lastActivityBucket=bucket;activityChart($('activityChart'),state.day.timeline||[],t);}
 updateProfile();
}
function selectPerson(p){state.selectedId=p.id;scene.select(p.id);$('customerProfile').classList.remove('hidden');updateProfile();}
function closeProfile(){state.selectedId=null;scene.select(null);$('customerProfile').classList.add('hidden');}
function updateProfile(){
 if(state.selectedId===null)return;
 const p=scene.getPerson(state.selectedId);if(!p){closeProfile();return;}
 const status=scene.status(p,state.minute);
 $('profileImage').src=`/static/assets/characters/${p.skin}_profile.png`;
 $('profileName').textContent=`cust${p.id}`;
 $('profileStatus').textContent=status;
 $('profileStatus').style.background=status.startsWith('Dining')?'#EAF2DB':status.startsWith('Waiting')?'#FFF0DA':'#F5E3DA';
 $('profileSeat').textContent=`Table ${String(p.seat+1).padStart(2,'0')}`;
 $('profileArrival').textContent=fmtTime(p.arrival);
 $('profileLimit').textContent=`${p.patience} min`;
 const wait=p.served!==null&&state.minute>=p.served?p.waitAtService:Math.max(0,Math.min(state.minute,p.exit??state.minute)-p.arrival);
 $('profileWait').textContent=`${Math.floor(wait)} min`;
 const frac=scene.patienceFraction(p,state.minute);$('profileHpPct').textContent=`${Math.round(frac*100)}%`;
 const fill=$('profileHpFill');fill.style.width=`${Math.round(frac*100)}%`;fill.style.background=frac>.5?'#91AE71':frac>.25?'#E5B35C':'#D9817A';
 $('profileNote').textContent=status.startsWith('Dining')?'Their assembled ingredient set has been served. Enjoy your hotpot!':status.startsWith('Waiting')?'Waiting for their assigned ingredient set. After their personal patience limit, they leave.':status==='Abandoned'?'Patience exhausted: the customer left without being served.':'This customer has already left the restaurant.';
}
function switchTab(name){
 state.currentTab=name;
 document.querySelectorAll('.nav-button').forEach(b=>b.classList.toggle('is-active',b.dataset.tab===name));
 document.querySelectorAll('.tab-page').forEach(el=>el.classList.toggle('active',el.id===`${name}-tab`));
 if(name==='performance')renderPerformance();if(name==='training')renderTraining();
}
function filteredRows(){
 const all=state.performance?.controllers||[];
 const filter=state.filter;
 let rows=all.filter(r=>filter==='all'||(filter==='core'&&(!r.controller.includes('_surge')))||(filter==='pure'&&r.controller.endsWith('_pure'))||(filter==='assist'&&r.policy_type==='rule_assisted_RL'));
 const order=['DQN_pure','DQN_late_stop','PPO_pure','PPO_late_stop','A2C_pure','A2C_late_stop','Cutoff_20_15'];
 return rows.sort((a,b)=>{
  const x=order.indexOf(a.controller),y=order.indexOf(b.controller);
  return (x===-1?100:x)-(y===-1?100:y)||a.controller.localeCompare(b.controller);
 });
}
function rowInScenario(row){
 if(state.comparisonScenario==='all')return row;
 return state.performance?.scenarios.find(r=>r.controller===row.controller&&r.scenario===state.comparisonScenario)||row;
}
function tag(pass){return `<span class="${pass?'tiny-pass':'tiny-fail'}">${pass?'✓ Met':'○ Below'}</span>`;}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[ch]));}
function renderPerformance(){
 if(!state.performance)return;
 const rows=filteredRows(), scenario=state.comparisonScenario;
 const qualifying=(state.performance.controllers||[])
   .filter(r=>Number(r.mean_daily_waste_rate)<=0.10 && Number(r.worst_scenario_fulfilment)>=0.90)
   .sort((a,b)=>Number(a.mean_daily_waste_rate)-Number(b.mean_daily_waste_rate));
 if(qualifying.length){
   const best=qualifying[0];
   $('performanceTakeaway').textContent=`Across all five development scenarios, the lowest-waste controller meeting both targets was ${CONTROLLER_LABEL[best.controller]||best.controller} (${pct(best.mean_daily_waste_rate,2)} mean daily waste; ${pct(best.worst_scenario_fulfilment,2)} lowest-scenario fulfilment). This compares the entire controller, including any external rules.`;
 }else{
   $('performanceTakeaway').textContent='No controller met both targets across all five development scenarios; inspect the trade-off below.';
 }
 $('comparisonChart').innerHTML=rows.map(r=>{const x=rowInScenario(r),w=Number(x.mean_daily_waste_rate),f=Number(x.fulfilment_mean),label=escapeHtml(CONTROLLER_LABEL[r.controller]||r.controller);
  const color=r.controller.startsWith('DQN')?'#E68A58':r.controller.startsWith('PPO')?'#91AE71':r.controller.startsWith('A2C')?'#C9889B':'#987A61';
  return `<div class="comparison-item"><div class="comparison-head"><b>${label}</b><span>${pct(w)} waste</span></div><div class="compare-track"><div class="compare-fill" style="background:${color};width:${Math.min(100,w/.25*100)}%"></div></div><div class="comparison-foot"><span>${num(x.waste_sets_per_day,1)} discarded sets/day</span><span>${pct(f)} fulfilled</span></div></div>`;
 }).join('');
 $('benchmarkBoard').innerHTML=rows.map(r=>{
  const x=rowInScenario(r),w=Number(x.mean_daily_waste_rate), f=Number(scenario==='all'?r.worst_scenario_fulfilment:x.fulfilment_mean);
  return `<div class="benchmark-line"><b>${escapeHtml(CONTROLLER_LABEL[r.controller]||r.controller)}</b>${tag(w<=.10)}${tag(f>=.90)}</div>`;
 }).join('')+`<p class="footnote" style="margin-top:12px">Left: waste ≤10%. Right: ${scenario==='all'?'lowest of five scenario mean fulfilment rates':'selected-scenario mean fulfilment'} ≥90%. Scenario filtering is exploratory; only "All scenarios" checks the complete project criterion.</p>`;
 $('resultsTable').querySelector('thead th:nth-child(4)').textContent=scenario==='all'?'Overall mean fulfilment':'Scenario mean fulfilment';
 $('resultsTable').querySelector('thead th:nth-child(5)').textContent=scenario==='all'?'Lowest scenario fulfilment':'Selected scenario (same rate)';
 $('resultsTable').querySelector('tbody').innerHTML=rows.map(r=>{
  const x=rowInScenario(r),w=Number(x.mean_daily_waste_rate),f=Number(x.fulfilment_mean),worst=Number(scenario==='all'?r.worst_scenario_fulfilment:f);
  const allPass= w<=.10&&worst>=.90;
  return `<tr><td>${escapeHtml(CONTROLLER_LABEL[r.controller]||r.controller)}</td><td>${pct(w,2)}</td><td>${num(x.waste_sets_per_day,2)}</td><td>${pct(f,2)}</td><td>${pct(worst,2)}</td><td>${num(x.abandoned_per_day,2)}</td><td>${allPass?'<span class="tiny-pass">'+(scenario==='all'?'Both met':'Scenario met')+'</span>':`<span class="tiny-fail">${w>.10&&worst<.90?'Both below':w>.10?'Waste above target':'Service below target'}</span>`}</td></tr>`;
 }).join('');
}
async function renderTraining(){
 const algorithm=$('trainingModel').value,info=DETAIL[algorithm];
 $('trainingMechanismIcon').textContent=info.icon;$('trainingMechanismTitle').textContent=info.title;$('trainingMechanismText').textContent=info.text;
 $('mechanismBullets').innerHTML='<ul>'+info.bullets.map(x=>`<li>${escapeHtml(x)}</li>`).join('')+'</ul>';
 try{
  const data=await getJSON(`/api/training?algorithm=${algorithm}`);
  if($('trainingModel').value!==algorithm)return;
  const episodes=data.episodes||[],reward=episodes.map(e=>Number(e.cumulative_reward)||0),waste=episodes.map(e=>Number(e.waste_rate||0)*100),service=episodes.map(e=>Number(e.service_rate||0)*100);
  lineChart($('rewardChart'),[{label:'30-episode moving mean',color:'#E68A58',values:movingMean(reward,30)}],{height:230});
  lineChart($('trainingTradeoffChart'),[{label:'Waste %',color:'#E68A58',values:movingMean(waste,30)},{label:'Service %',color:'#91AE71',values:movingMean(service,30)}],{height:230,min:0,max:100,yLabel:'%'});
  if(algorithm==='DQN'){
   $('extraChartTitle').textContent='🎲 Epsilon · exploration';$('extraChartCaption').textContent='Recorded epsilon values, not simulated';
   lineChart($('trainingExtraChart'),[{label:'Epsilon',color:'#C5889A',values:episodes.map(e=>Number(e.dqn_epsilon)||0)}],{height:230,min:0,max:1});
  }else{
   $('extraChartTitle').textContent='⏳ Abandoned customers per episode';$('extraChartCaption').textContent='Actual training-episode abandonment, 30-episode mean';
   lineChart($('trainingExtraChart'),[{label:'Abandoned/day',color:'#C5889A',values:movingMean(episodes.map(e=>Number(e.ingredient_abandoned)||0),30)}],{height:230,min:0});
  }
 }catch(e){toast(`Unable to load training insights: ${e.message}`);}
}
async function initialise(){
 try{state.config=await getJSON('/api/config');state.performance=await getJSON('/api/performance');}catch(e){toast('Backend not available: '+e.message);return;}
 for(const b of document.querySelectorAll('.nav-button'))b.addEventListener('click',()=>switchTab(b.dataset.tab));
 $('modelSelect').addEventListener('change',e=>{state.algorithm=e.target.value;applyAdvancedFields();loadDay();});
 $('scenarioSelect').addEventListener('change',e=>{state.scenario=e.target.value;loadDay();});
 $('speedSelect').addEventListener('change',e=>{state.speed=Number(e.target.value);});
 $('operationSelect').addEventListener('change',e=>{state.mode=e.target.value;loadDay();});
 $('sourceSelect').addEventListener('change',e=>{state.source=e.target.value;applyAdvancedFields();loadDay();});
 $('seedSelect').addEventListener('change',e=>{
  if (e.target.value === 'random') {
    const generated = 20000 + Math.floor(Math.random() * 900000000);
    const option = new Option(`New simulated day · ${generated}`, String(generated), true, true);
    e.target.insertBefore(option, e.target.firstChild);
    state.seed = generated;
  } else {
    state.seed = Number(e.target.value);
  }
  if (state.source === 'fresh') loadDay();
 });
 $('playBtn').addEventListener('click',()=>state.playing?pause():play());
 $('resetBtn').addEventListener('click',()=>{pause();state.minute=-30;state.lastUiMinute=null;updateScene();});
 $('profileClose').addEventListener('click',closeProfile);
 $('timeSeek').addEventListener('input',e=>{pause();state.minute=Number(e.target.value);state.lastUiMinute=null;updateScene();});
 $('comparisonScenario').addEventListener('change',e=>{state.comparisonScenario=e.target.value;renderPerformance();});
 for(const b of document.querySelectorAll('.filter-pill'))b.addEventListener('click',()=>{state.filter=b.dataset.filter;document.querySelectorAll('.filter-pill').forEach(x=>x.classList.toggle('active',x===b));renderPerformance();});
 $('trainingModel').addEventListener('change',renderTraining);
 for(let s=3000;s<=3019;s++){const opt=document.createElement('option');opt.value=s;opt.textContent=`Day seed ${s}`;if(s===3000){$('seedSelect').innerHTML='';} $('seedSelect').append(opt);}
 $('seedSelect').add(new Option('🎲 New random simulated day', 'random'));
 $('seedSelect').value='3000';applyAdvancedFields();await loadDay();renderPerformance();await renderTraining();
 toast('Welcome to PotPrep! 🍲 Select a customer in the restaurant to meet them.');
}
initialise();
