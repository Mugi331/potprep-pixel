"""Rebuild read-only JSON web assets from the original verified experiment ZIP.
Standard-library only. Run from repository root with: python tools/build_archives.py
No evaluation metrics are estimated or fabricated here.
"""
import csv, io, json, math, zipfile
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'backend/data/audit_bundle.zip'
OUT=ROOT/'backend/data'
REPLAY=OUT/'replays';REPLAY.mkdir(parents=True, exist_ok=True)


def convert(v):
    if v is None or v == '': return None
    v=v.strip()
    if v.lower() in ('true','false'):return v.lower()=='true'
    try:
        n=float(v)
        if not math.isfinite(n):return None
        if n.is_integer() and v.lower() not in ('nan','inf'):return int(n)
        return n
    except ValueError:
        return v


def rows(archive, name):
    data=archive.read(name).decode('utf-8-sig')
    return [{k:convert(v) for k,v in row.items()} for row in csv.DictReader(io.StringIO(data))]


def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf8')

with zipfile.ZipFile(AUDIT) as z:
    score=rows(z,'controller_scorecard.csv')
    scenario_score=rows(z,'scenario_scorecard.csv')
    episodes=rows(z,'episode_results.csv')
    dump(OUT/'performance.json',{'controllers':score,'scenarios':scenario_score,'source':'PotPrep v1.5 operational audit, 100 development days per controller (seeds 3000–3019)'})
    day_summary={(x['controller'],x['scenario']):x for x in episodes if x['seed']==3000}
    grouped=defaultdict(lambda:{'timeline':[],'events':[],'decisions':[]})
    for path,field in [('minute_playback.csv','timeline'),('customer_events_playback.csv','events'),('decision_ledger.csv','decisions')]:
        for r in rows(z,path):
            if r.get('seed')!=3000:continue
            key=(r['controller'],r['scenario'])
            if field=='timeline':
                keep=['minute','clock','ready_sets','wip_sets','waiting_customers','dining_customers','admitted_total','served_total','abandoned_total','capacity_rejected_total','started_sets_total','arrivals_last15','wip_due_next15']
            elif field=='events':
                keep=['minute','customer_id','event','patience','wait_minutes','satisfaction']
            else:
                keep=['decision_minute','decision_clock','raw_policy_action','requested_action','executed_action','legal_action_max','override_reason','was_overridden','interval_reward','cumulative_reward','waiting_before','ready_before','wip_before','interval_served','interval_abandoned','reward_preparation','reward_served','reward_wait','reward_abandon','reward_close']
            grouped[key][field].append({k:r.get(k) for k in keep})
    for (controller,scenario),value in grouped.items():
        value['timeline'].sort(key=lambda x:x['minute'])
        value['events'].sort(key=lambda x:x['minute']) # stable ordering at identical minutes
        value['decisions'].sort(key=lambda x:x['decision_minute'])
        value.update({'controller':controller,'scenario':scenario,'seed':3000,'source':'recorded v1.5 simulator day, not physical sensors','summary':day_summary[(controller,scenario)]})
        dump(REPLAY/(controller+'__'+scenario+'.json'),value)
        assert len(value['timeline'])==750, (controller,scenario,len(value['timeline']))
        assert len(value['decisions'])==49, (controller,scenario,len(value['decisions']))

# Training logs from previous real runs, not artificially smoothed training curves.
def file_rows(path):
    return [{k:convert(v) for k,v in row.items()} for row in csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig')))]
tr=file_rows(OUT/'training_episodes.csv')
qa=file_rows(OUT/'dqn_late_q_audit.csv')
for algorithm in ('DQN','PPO','A2C'):
    dump(OUT/f'training_{algorithm.lower()}.json',{'algorithm':algorithm,'episodes':[r for r in tr if r['algorithm']==algorithm],'source':'frozen training logs, episode metrics'})
dump(OUT/'dqn_late_q_audit.json',{'rows':qa,'source':'DQN late-state development diagnostic'})
print('Generated',len(grouped),'replays and',len(tr),'training episode records')
