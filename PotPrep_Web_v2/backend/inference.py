"""Optional original-model fresh rollout. No model is imported at app startup.
The RL checkpoints are *frozen*; no model retraining or reward modifications.
Do not enable this on a small Render Free instance unless you have tested RAM.
"""
from functools import lru_cache
import os, math, hashlib
from pathlib import Path
from .lite_policy import NETWORKS, model_index
from .potprep_sim.env import HotpotConfig,HotpotEnv

CFG=HotpotConfig()

def clock_label(minute):
    t=600+int(minute)
    return f'{t//60:02d}:{t%60:02d}'

class EventRecordingEnv(HotpotEnv):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.timeline=[]
    def _minute_tick(self,minute):
        super()._minute_tick(minute)
        self.timeline.append({
            'minute':int(minute),'clock':clock_label(minute),
            'ready_sets':int(self.ready),'wip_sets':int(len(self.wip)),
            'waiting_customers':int(len(self.waiting)),
            'dining_customers':int(len(self.dining)),
            'total_arrivals':int(self.total_arrivals),'waiting_customer_minutes':int(self.waiting_customer_minutes),'ready_shortage_total':int(self.ready_shortage_arrivals),'admitted_total':int(self.admitted),'served_total':int(self.served),
            'abandoned_total':int(self.ingredient_abandoned),
            'capacity_rejected_total':int(self.capacity_rejected),
            'started_sets_total':int(self.started_sets),
            'arrivals_last15':int(sum(minute-15<m<=minute for m in self.recent_arrivals)),
            'wip_due_next15':int(sum(end<=minute+15 for end in self.wip)),
        })

@lru_cache(maxsize=5)
def sb3_model_for(name):
    from stable_baselines3 import DQN,PPO,A2C
    name=NETWORKS.get(name,name)
    classes={'DQN':DQN,'PPO':PPO,'A2C':A2C}
    path=Path(__file__).resolve().parent/'models'/f'{name}.zip'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=model_index()[name]['checkpoint_sha256']:
        raise RuntimeError(f'Checkpoint hash mismatch: {name}')
    return classes[name.split('_')[0]].load(str(path),device='cpu')

def model_for(name):
    if os.getenv('INFERENCE_BACKEND','lite').strip().lower()=='sb3':return sb3_model_for(name)
    from .lite_policy import load_lite_model
    return load_lite_model(name)

def raw_decision(algorithm,env,obs):
    if algorithm=='Cutoff':return (8 if env.minute<615 else 0),{}
    if algorithm=='Ensemble':
        actions={n:int(model_for(n).predict(obs,deterministic=True)[0]) for n in ('PPO_clip','A2C_lower')}
        return math.floor(sum(actions.values())/2+0.5),actions
    return int(model_for(algorithm).predict(obs,deterministic=True)[0]),{}

def supervise(algorithm,mode,env,raw):
    if algorithm=='Cutoff' or mode=='pure':return raw,'none'
    if env.minute>=env.cfg.final_admission_minute and not env.waiting:
        return 0,'late_stop' if raw!=0 else 'none'
    if mode=='late_stop_surge' and 0<=env.minute<615:
        arrivals15=sum(env.minute-15<m<env.minute for m in env.recent_arrivals)
        urgency=len(env.waiting)>=3 or (arrivals15>=5 and env.ready+len(env.wip)<8)
        if urgency and raw<env.cfg.max_action_sets:return env.cfg.max_action_sets,'surge_support'
    return raw,'none'

def simulate_day(algorithm,scenario,seed,mode):
    if algorithm=='Cutoff':mode='pure'
    env=EventRecordingEnv(CFG,scenario=scenario)
    obs,_=env.reset(seed=int(seed))
    decisions=[]
    for step in range(CFG.decision_steps):
        minute=int(env.minute)
        raw,components=raw_decision(algorithm,env,obs)
        approved,reason=supervise(algorithm,mode,env,raw)
        before={'ready_before':int(env.ready),'wip_before':len(env.wip),'waiting_before':len(env.waiting)}
        obs,reward,done,truncated,info=env.step(approved)
        decisions.append({
            'decision_minute':minute,'decision_clock':clock_label(minute),
            'raw_policy_action':raw,'constituent_actions':components,'requested_action':approved,'executed_action':int(info['executed_action']),
            'legal_action_max':int(info['legal_action_max']),
            'override_reason':reason,'was_overridden':int(raw!=approved),
            'interval_reward':float(reward),'cumulative_reward':float(info['cumulative_reward']),
            'reward_preparation':float(info['reward_preparation']),
            'reward_served':float(info['reward_served']),
            'reward_wait':float(info['reward_wait']),
            'reward_abandon':float(info['reward_abandon']),
            **before,
        })
        if done or truncated:break
    summary=dict(info['episode_summary'])
    summary['daily_waste_rate']=summary['waste_rate']
    controller='Cutoff_20_15' if algorithm=='Cutoff' else f'{algorithm}_{mode}'
    summary.update({'controller':controller, 'algorithm':algorithm, 'mode':mode, 'seed':int(seed)})
    summary['overrides']=sum(d['was_overridden'] for d in decisions)
    summary['surge_support_interventions']=sum(d['override_reason']=='surge_support' for d in decisions)
    summary['late_stop_interventions']=sum(d['override_reason']=='late_stop' for d in decisions)
    return {
        'controller':controller,'scenario':scenario,'seed':int(seed),
        'source':'fresh v1.5 Python simulator rollout using frozen checkpoint',
        'freeze_id':'PotPrep_v1_5_04G','timeline':env.timeline,'events':env.customer_events,'decisions':decisions,'summary':summary,
    }


def action_insight(algorithm,scenario,seed,step,mode):
    env=HotpotEnv(CFG,scenario=scenario)
    obs,_=env.reset(seed=seed)
    for _ in range(min(step,48)):
        raw,_=raw_decision(algorithm,env,obs)
        action,_=supervise(algorithm,mode,env,raw)
        obs,_,done,_,_=env.step(action)
        if done: break
    if algorithm=='Ensemble':
        raw,parts=raw_decision(algorithm,env,obs)
        return {'algorithm':algorithm,'minute':env.minute,'clock':clock_label(env.minute),'constituent_actions':parts,'raw_policy_action':raw,'label':'Equal-weight mean, half-up rounding','note':'No additional learned network or joint action-probability distribution.'}
    model=model_for(algorithm)
    if hasattr(model,'decision_scores'):
        label, values = model.decision_scores(obs)
    else:
        import torch
        with torch.no_grad():
            t=torch.as_tensor(obs.reshape(1,-1),dtype=torch.float32,device=model.device)
            if algorithm=='DQN':
                values=model.policy.q_net(t).cpu().numpy().ravel().tolist()
                label='Predicted action Q-values'
            else:
                values=model.policy.get_distribution(t).distribution.probs.cpu().numpy().ravel().tolist()
                label='Policy action probabilities'
    return {'algorithm':algorithm,'minute':env.minute,'clock':clock_label(env.minute),
            'values':[float(x) for x in values], 'label':label,
            'note':'Frozen checkpoint inference at this state, not a training gradient update.'}
