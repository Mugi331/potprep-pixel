import {RestaurantScene} from './scene.js?v=153';
import {activityChart} from './charts.js?v=153';
import * as analytics from './analytics.js?v=154';
const $=id=>document.getElementById(id);
const SCENARIOS={weekday:'Weekday',weekend:'Weekend',holiday:'Holiday',surge:'Surprise Rush',drop:'Surprise Slowdown'};
const CONTROLLER_LABEL={
  'DQN_pure':'DQN · Pure RL','DQN_late_stop':'DQN + late-stop rule','DQN_late_stop_surge':'DQN + late-stop + surge support',
  'PPO_pure':'PPO · Pure RL','PPO_late_stop':'PPO + late-stop rule','PPO_late_stop_surge':'PPO + late-stop + surge support',
  'A2C_pure':'A2C · Pure RL','A2C_late_stop':'A2C + late-stop rule','A2C_late_stop_surge':'A2C + late-stop + surge support',
  'Ensemble_pure':'Ensemble · Pure RL','Ensemble_late_stop':'Ensemble + late-stop','Ensemble_late_stop_surge':'Ensemble + late-stop + surge support',
  'Cutoff_20_15':'8:15 PM cutoff · Rule-only baseline'
};
const COLORS={'DQN':'#E68A58','PPO':'#91AE71','A2C':'#C9889B','Cutoff':'#8D7057'};
const DETAIL={
 DQN:{icon:'🧩',title:'DQN · Deep Q-Network',text:'Learns predicted long-term values for each available preparation quantity (0–8), then selects the action with the highest predicted Q-value. During training it explores with an epsilon-greedy strategy.',bullets:['Value-based method: estimates Q(s, a) using a neural network.','Experience replay and a separate target network help train action values.','The original network consistently over-requested late sets in the diagnostic.','The deployed model is frozen; a late-stop rule is an external business constraint, not learned RL.']},
 PPO:{icon:'🌿',title:'PPO · Proximal Policy Optimization',text:'A policy-gradient actor learns probabilities for preparation actions. PPO limits how abruptly the policy changes during training, using a clipped objective and a value estimate.',bullets:['Policy-based method: learns action probabilities, not a Q-table.','Collects rollout experience, then updates the policy with clipped objectives.','Our selected model serves customers reliably but creates excess food waste in pure RL.','No PPO KL-divergence or policy-loss curves are displayed unless those values were actually logged.']},
 A2C:{icon:'⚖️',title:'A2C · Advantage Actor-Critic',text:'Combines an actor choosing preparation actions with a critic estimating how valuable the restaurant state is. The advantage signal helps the actor learn whether a decision did better than expected.',bullets:['Actor represents the policy; critic estimates V(s).','Learns from shorter on-policy rollouts, using advantage estimates.','Our selected model prepares fewer sets but under-serves demand surges.','The training chart shows actual episode metrics, not fabricated per-update gradient traces.']},
};
const state={config:null,day:null,performance:null,partitions:null,research:null,trialToken:0,algorithm:'Ensemble',scenario:'weekday',mode:'late_stop',source:'archive',seed:3000,demoSeeds:[],
  minute:-30,speed:10,playing:false,lastAnimationTime:0,selectedId:null,filter:'preferred',comparisonScenario:'all',currentTab:'dashboard',
  requestToken:0,lastUiMinute:null,lastActivityBucket:null};
const scene=new RestaurantScene($('restaurantCanvas'),person=>selectPerson(person));
let toastTimer,frameId=null;
function toast(message){const el=$('toast');el.textContent=message;el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),4000);}
function fmtTime(minute){const n=600+Math.floor(Math.max(-30,minute));return `${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`;}
function pct(v,d=1){return `${(Number(v||0)*100).toFixed(d)}%`;}
function num(v,d=1){return Number(v||0).toFixed(d);}
async function getJSON(url,opts={}){
 const r=await fetch(url,{...opts,cache:'no-store'});
 let body;try{body=await r.json();}catch{throw Error(`Invalid JSON response from ${url} (HTTP ${r.status})`);}
 if(!r.ok)throw Error(typeof body.detail==='string'?body.detail:`HTTP ${r.status}`);
 return body;
}
function archiveController(){return state.algorithm==='Cutoff'?'Cutoff_20_15':`${state.algorithm}_${state.mode}`;}
function renderSeedOptions(){
 const select=$('seedSelect'),cfg=state.config;
 const recorded=cfg.recorded_seed,archive=state.source==='archive';
 select.disabled=archive;
 if(archive){
  select.replaceChildren(new Option(`Recorded day · seed ${recorded}`,String(recorded),true,true));
  $('seedDescription').textContent=`Only seed ${recorded} was saved as a recorded replay for each controller and scenario.`;
  return;
 }
 const development=Array.from({length:20},(_,i)=>3000+i);
 select.replaceChildren(...development.map(seed=>new Option(`Development day · seed ${seed}`,String(seed))),
  ...state.demoSeeds.map(seed=>new Option(`Fresh demo day · seed ${seed}`,String(seed))),
  new Option('🎲 New random simulated day','random'));
 select.value=String(state.seed);
 $('seedDescription').textContent='Development seeds reproduce known demand schedules. Random seeds generate new demo schedules outside the research partitions.';
}
function generateDemoSeed(){
 const {fresh_seed_min:min,fresh_seed_max:max}=state.config;
 let seed;
 do{seed=min+Math.floor(Math.random()*(max-min+1));}while(state.demoSeeds.includes(seed));
 state.demoSeeds.push(seed);return seed;
}
function applyAdvancedFields(){
 const baseline=state.algorithm==='Cutoff';$('operationSelect').disabled=baseline;$('rawActionLabel').textContent=baseline?'Rule requested':'AI requested';
 const fresh=$('sourceSelect');fresh.querySelector('option[value="fresh"]').disabled=!state.config?.fresh_inference_enabled;
 if(!state.config?.fresh_inference_enabled && state.source==='fresh'){state.source='archive';fresh.value='archive';}
 $('operationDescription').textContent=baseline?'Requests 8 sets before 8:15 PM, then stops.':state.mode==='pure'?'AI chooses preparation quantities without supervisory rules. Kitchen limits still apply.':state.mode==='late_stop'?'Stops new preparation after 9:00 PM when no guests are waiting.':'Includes Late-stop; from 10 AM to 8:15 PM (exclusive), requests up to 8 sets when 3 guests are waiting, or at least 5 arrived in the preceding 15 minutes and ready + assembling sets are below 8. Kitchen limits still apply.';
 renderSeedOptions();
 $('demoAvailability').textContent=baseline?'Fixed cutoff is a conventional baseline, not a neural-network policy.':state.config?.fresh_inference_enabled?(state.source==='fresh'?'Run the selected controller on a reproducible development schedule or generate a random demo schedule. Changing the controller keeps the same seed for a fair comparison.':'Replay a saved development day (seed 3000). No new simulation or learning is performed.'):'Recorded playback is enabled. Fresh inference requires the NumPy/Gymnasium runtime and REPLAY_ONLY=0.';
}
async function loadDay(){
 const token=++state.requestToken;pause();
 $('playBtn').disabled=true;$('playBtn').textContent='⏳ Loading';
 state.day=null;state.minute=-30;scene.setDay(null);closeProfile();syncDay();
 try{
   const value=state.source==='archive'?await getJSON(`/api/replay?controller=${encodeURIComponent(archiveController())}&scenario=${encodeURIComponent(state.scenario)}`):await getJSON('/api/simulate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({algorithm:state.algorithm,scenario:state.scenario,seed:state.seed,mode:state.mode})});
   if(token!==state.requestToken)return;
   state.day=value;state.minute=-30;state.lastUiMinute=null;state.lastActivityBucket=null;
   scene.setDay(value);updateScene();
   $('sceneDayTag').textContent=`${SCENARIOS[state.scenario]} · ${state.source==='archive'?'Recorded':'Freshly generated'}`;
   $('playBtn').disabled=false;updatePlayButton();syncDay();
 }catch(e){if(token!==state.requestToken)return;state.day=null;$('playBtn').disabled=true;$('playBtn').textContent='Unavailable';syncDay();toast('Unable to load simulation: '+e.message);}
}
function updatePlayButton(){$('playBtn').textContent=state.playing?'❚❚ Pause':'▶ Play day';$('playBtn').disabled=!state.day;$('dayPlay').textContent=$('playBtn').textContent;$('dayPlay').disabled=!state.day;}
function play(){if(!state.day||state.playing)return;if(state.minute>=719.99){state.minute=-30;state.lastUiMinute=null;}state.playing=true;state.lastAnimationTime=performance.now();updatePlayButton();updateScene();syncDay();frameId=requestAnimationFrame(frame);}
function pause(){state.playing=false;if(frameId!==null){cancelAnimationFrame(frameId);frameId=null;}updatePlayButton();$('sceneLiveText').textContent=`PAUSED · ${fmtTime(state.minute)}`;syncDay();}
function frame(now){frameId=null;if(!state.playing||!state.day)return;
 const delta=Math.max(0,Math.min(.08,(now-state.lastAnimationTime)/1000));state.lastAnimationTime=now;
 state.minute=Math.min(720,state.minute+delta*state.speed);
 updateScene();if(state.minute>=720){pause();window.dispatchEvent(new Event('potprep:closing'));toast('Closing time! End-of-day waste and fulfilment are now available.');return;}
 frameId=requestAnimationFrame(frame);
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
  const over=Number(d.was_overridden)===1||d.override_reason==='late_stop'||d.override_reason==='surge_support';
  const capped=Number(d.executed_action)<Number(d.requested_action);
  const note=over?(d.override_reason==='surge_support'?'Surge support: increased request to respond to demand.':'Late-stop: admissions closed and no customers waiting.'):capped?'Kitchen capacity cap limited the request.':'Agent request applied; no supervisor override.';
  $('decisionNote').textContent=(d.constituent_actions?.PPO_clip!==undefined?`PPO: ${d.constituent_actions.PPO_clip} · A2C: ${d.constituent_actions.A2C_lower} · Mean rounded: ${d.raw_policy_action}. `:'')+note;$('decisionNote').classList.toggle('warn',over);
  $('decisionReward').textContent=`Accrued reward: ${num(analytics.currentReward(row,t>=720?state.day.summary.unfulfilled_at_close:0),2)} · Interval result available when complete`;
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
 syncDay();updateProfile();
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
 $('profileNote').textContent=status.startsWith('Dining')?'Their assembled ingredient set has been served. Enjoy your hotpot!':status.startsWith('Waiting')?'Waiting for their assigned ingredient set. May leave once their patience is exhausted and they reach the front of the queue.':status==='Abandoned'?'Patience exhausted: the customer left without being served.':'This customer has already left the restaurant.';
}
function syncDay(){if(state.currentTab==='day')analytics.renderDay(state.day,state.minute,state.playing,state.partitions);}
function switchTab(name){
 state.currentTab=name;
 document.querySelectorAll('.nav-button').forEach(b=>b.classList.toggle('is-active',b.dataset.tab===name));
 document.querySelectorAll('.tab-page').forEach(el=>el.classList.toggle('active',el.id===`${name}-tab`));
 if(name==='day')syncDay();if(name==='performance')renderPerformance();if(name==='training')renderTraining(false);
}
function renderPerformance(){try{analytics.renderPerformance(state.partitions,state.research);}catch(e){console.error('Performance rendering failed',e);$('performanceTakeaway').textContent='Unable to render performance: '+e.message;toast('Performance rendering failed: '+e.message);}}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[ch]));}
async function renderTraining(reset=false){
 if(!state.research)return;
 const a=$('trainingModel').value,ensemble=a==='Ensemble',token=++state.trialToken;
 $('individualLab').hidden=ensemble;$('ensembleLab').hidden=!ensemble;
 const info=ensemble?{icon:'🔗',title:'PPO + A2C · Equal-weight ensemble',text:'Combines deterministic recommendations from two dedicated frozen networks using an equal-weight mean and half-up rounding.',bullets:['PPO Clip and A2C Lower Learning Rate are separate from the standalone frozen models.','No new joint neural network was trained; aggregation combines learned decisions.','The late-stop and surge-support rules are external supervision, not learned behaviour.']}:DETAIL[a];
 $('trainingMechanismIcon').textContent=info.icon;$('trainingMechanismTitle').textContent=info.title;$('trainingMechanismText').textContent=info.text;$('mechanismBullets').innerHTML='<ul>'+info.bullets.map(x=>`<li>${escapeHtml(x)}</li>`).join('')+'</ul>';
 analytics.renderGeneral(state.partitions,state.config);
 if(ensemble){analytics.renderEnsemble(state.research);return;}
 const lab=state.research.lab[a],select=$('trialSelect');
 if(reset||select.dataset.algorithm!==a){
  const trialIds=lab.comparison.filter(r=>r.split==='development'&&Object.hasOwn(lab.trials,r.trial)).map(r=>r.trial);
  select.replaceChildren(...trialIds.map(t=>new Option(analytics.trialLabel(t,lab.selected),t)));
  select.value=lab.selected;select.dataset.algorithm=a;
 }
 const t=select.value;analytics.renderTuning(state.research);
 $('checkpointNote').textContent='Loading recorded training run…';
 for(const id of ['rewardChart','trainingWasteChart','trainingServiceChart','abandonmentChart','trainingRejectionChart','trainingExtraChart','validationChart','trialConfig'])$(id).textContent='Loading…';
 try{const episodes=await getJSON(`/api/trial-history?algorithm=${encodeURIComponent(a)}&trial=${encodeURIComponent(t)}`);if(token!==state.trialToken)return;analytics.renderTrial(state.research,episodes);}
 catch(e){if(token!==state.trialToken)return;console.error('Model Lab rendering failed',e);$('checkpointNote').textContent='Training records unavailable: '+e.message;toast('Model Lab: '+e.message);}
}
async function initialise(){
 try{state.config=await getJSON('/api/config');[state.partitions,state.research]=await Promise.all([getJSON('/api/partitions'),getJSON('/api/research')]);}catch(e){toast('Backend not available: '+e.message);return;}
 state.algorithm=state.config.default_algorithm;state.mode=state.config.default_mode;$('modelSelect').value=state.algorithm;$('operationSelect').value=state.mode;
 for(const b of document.querySelectorAll('.nav-button'))b.addEventListener('click',()=>switchTab(b.dataset.tab));
 $('modelSelect').addEventListener('change',e=>{state.algorithm=e.target.value;state.mode=state.config.preferred_modes[state.algorithm];$('operationSelect').value=state.mode;applyAdvancedFields();loadDay();});
 $('scenarioSelect').addEventListener('change',e=>{state.scenario=e.target.value;loadDay();});
 $('speedSelect').addEventListener('change',e=>{state.speed=Number(e.target.value);});
 $('operationSelect').addEventListener('change',e=>{state.mode=e.target.value;applyAdvancedFields();loadDay();});
 $('sourceSelect').addEventListener('change',e=>{state.source=e.target.value;applyAdvancedFields();loadDay();});
 $('seedSelect').addEventListener('change',e=>{
  if(state.source!=='fresh')return;
  state.seed=e.target.value==='random'?generateDemoSeed():Number(e.target.value);
  renderSeedOptions();loadDay();
 });
 $('playBtn').addEventListener('click',()=>state.playing?pause():play());
 $('resetBtn').addEventListener('click',()=>{pause();state.minute=-30;state.lastUiMinute=null;updateScene();});
 $('profileClose').addEventListener('click',closeProfile);
 $('timeSeek').addEventListener('input',e=>{const minute=Number(e.target.value);pause();state.minute=minute;state.lastUiMinute=null;updateScene();});
 for(const id of ['partitionSelect','comparisonScenario','controllerFilter','scoreView','scenarioMetric'])$(id).addEventListener('change',renderPerformance);
 for(const id of ['stressModel','stressScenario','stressMetric'])$(id).addEventListener('change',()=>analytics.renderStress(state.research));
 $('trainingModel').addEventListener('change',()=>renderTraining(true));$('trialSelect').addEventListener('change',()=>renderTraining(false));
 $('tuningSplit').addEventListener('change',()=>analytics.renderTuning(state.research));$('ensembleMode').addEventListener('change',()=>analytics.renderEnsemble(state.research));$('generalMode').addEventListener('change',()=>analytics.renderGeneral(state.partitions,state.config));
 $('dayPlay').addEventListener('click',()=>state.playing?pause():play());$('dayReset').addEventListener('click',()=>{pause();state.minute=-30;state.lastUiMinute=null;updateScene();});$('daySeek').addEventListener('input',e=>{const minute=Number(e.target.value);pause();state.minute=minute;state.lastUiMinute=null;updateScene();});
 state.seed=state.config.default_seed;applyAdvancedFields();await loadDay();
 toast('Welcome to PotPrep! 🍲 Select a customer in the restaurant to meet them.');
}
initialise();
