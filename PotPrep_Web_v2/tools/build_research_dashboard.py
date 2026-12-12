from pathlib import Path
import csv,json,math
p=Path(__file__).resolve().parents[1]/'backend/data/research'
def read(f):
 def val(v):
  if v in ('True','False'):return v=='True'
  try:
   n=float(v);return n if math.isfinite(n) else None
  except (TypeError,ValueError):return v or None
 return [{k:val(v) for k,v in r.items() if k!='model_path'} for r in csv.DictReader((p/f).open())]
def js(f):return json.loads((p/f).read_text())
selected={'DQN':'control','PPO':'higher_entropy','A2C':'control'}
lab={}
for a,sel in selected.items():
 root=p/f'tuning_{a}'; trials={}
 for d in sorted(root.iterdir()):
  if not d.is_dir():continue
  cfg=js(d.relative_to(p)/'run_config.json');ck=js(d.relative_to(p)/'selected_checkpoint.json'); episodes=read(d.relative_to(p)/'training_episodes.csv');
  keys=['training_timesteps','training_episode','cumulative_reward','waste_rate','service_rate','ingredient_abandoned','capacity_rejected','dqn_epsilon']
  trials[d.name]={'config':cfg['hyperparameters'],'rationale':cfg.get('rationale',{}).get(d.name,'Matched control configuration.'),'checkpoint':ck['step'],'validation':sorted(read(d.relative_to(p)/'validation_checkpoint_summary.csv'),key=lambda r:r['step']),'episodes':[{k:r[k] for k in keys if k in r} for r in episodes]}
 lab[a]={'selected':sel,'trials':trials,'comparison':read(f'tuning_{a}/trial_comparison.csv')}
# keep small overview separate from trial histories, so browser does not fetch 12 runs on startup
for a,x in lab.items():
 for t,r in x['trials'].items():
  eps=r.pop('episodes');(p/f'lab_{a}_{t}.json').write_text(json.dumps(eps,separators=(',',':'),allow_nan=False))
(p/'dashboard.json').write_text(json.dumps({'stress':read('04I_stress/controller_scorecard.csv'),'stress_scenarios':read('04I_stress/scenario_scorecard.csv'),'stress_ci':read('04I_stress/paired_capacity_differences.csv'),'heldout_ci':read('04H_heldout/paired_bootstrap_differences.csv'),'ensemble':read('04F_ensemble/controller_scorecard.csv'),'lab':lab},separators=(',',':'),allow_nan=False))
print('built',len(lab),sum(len(x['trials']) for x in lab.values()))
