"""Tests: run python -m pytest -q after pip install -r requirements.txt pytest httpx."""
from fastapi.testclient import TestClient
from backend.main import app
client=TestClient(app)

def test_health_and_config():
    h=client.get('/api/health');assert h.status_code==200
    assert h.json()['replay_ready']
    c=client.get('/api/config').json()
    assert c['default_controller']=='Ensemble_late_stop'
    assert 'late_stop_surge' in c['operation_modes']
    assert c['seat_capacity']==50 and c['patience_min']==20 and c['patience_max']==35
    assert c['prep_minutes']==20 and c['decision_minutes']==15

def test_real_archived_replays():
    for controller in ('DQN_pure','DQN_late_stop','PPO_pure','PPO_late_stop','A2C_pure','A2C_late_stop','A2C_late_stop_surge','Ensemble_late_stop','Ensemble_late_stop_surge','Cutoff_20_15'):
        for scenario in ('weekday','surge'):
            r=client.get('/api/replay',params={'controller':controller,'scenario':scenario})
            assert r.status_code==200,(controller,scenario,r.text[:100])
            day=r.json()
            assert len(day['timeline'])==750
            assert len(day['decisions'])==49
            assert day['summary']['started_sets']==day['summary']['served']+day['summary']['wasted_sets']
            assert all(e['minute']<660 for e in day['events'] if e['event']=='admitted')
            assert all(d['executed_action']<=d['legal_action_max'] for d in day['decisions'])
            if controller.endswith('_late_stop'):
                assert all(d['requested_action']==0 for d in day['decisions'] if d['decision_minute']>=660 and d['waiting_before']==0)

def test_scorecard_and_training():
    p=client.get('/api/performance').json()
    assert len(p['controllers'])==13 and len(p['scenarios'])==65
    assert p['split']=='heldout'
    assert len(client.get('/api/partitions').json()['controllers'])==52
    assert next(x for x in p['controllers'] if x['controller']=='Cutoff_20_15')['mean_daily_waste_rate']<.10
    for algorithm in ('DQN','PPO','A2C'):
        data=client.get('/api/training',params={'algorithm':algorithm}).json()
        assert len(data['episodes'])>=900

def test_no_invalid_paths_or_experimental_seeds(monkeypatch):
    monkeypatch.setenv("REPLAY_ONLY", "1")
    assert client.get('/api/replay',params={'controller':'../../etc/passwd','scenario':'weekday'}).status_code==400
    assert client.get('/api/replay',params={'controller':'DQN_pure','scenario':'../'}).status_code==400
    assert client.post('/api/simulate',json={'algorithm':'PPO','scenario':'weekday','seed':9000,'mode':'late_stop'}).status_code==400
    assert client.post('/api/simulate',json={'algorithm':'PPO','scenario':'weekday','seed':3001,'mode':'late_stop'}).status_code==503
    assert client.get('/api/action-insight').status_code==503

def test_static_assets():
    assert client.get('/').status_code==200
    for path in ('/static/styles.css','/static/app.js','/static/scene.js','/static/assets/props/table.webp','/static/assets/characters/boy1_profile.png'):
        assert client.get(path).status_code==200

def test_final_research_and_trial_routes():
    r=client.get('/api/research');assert r.status_code==200
    data=r.json();assert len(data['stress'])==15 and len(data['stress_scenarios'])==75
    assert len(data['stress_ci'])==60 and len(data['heldout_ci'])==32
    assert len(data['ensemble'])==68
    for algo,lab in data['lab'].items():
        assert len(lab['trials'])==4 and lab['selected'] in lab['trials']
        for trial,meta in lab['trials'].items():
            hist=client.get('/api/trial-history',params={'algorithm':algo,'trial':trial})
            assert hist.status_code==200
            rows=hist.json();assert len(rows)>=900
            assert all('ingredient_abandoned' in x and 'capacity_rejected' in x for x in rows)
            assert any(x['step']==meta['checkpoint'] for x in meta['validation'])
    assert client.get('/api/trial-history',params={'algorithm':'DQN','trial':'../../passwd'}).status_code==400
    assert client.get('/static/analytics.js').status_code==200

def test_all_replay_running_reward_reconciles():
    from backend import service
    for controller in service.CONTROLLERS:
        for scenario in service.SCENARIOS:
            day=service.read_replay(controller,scenario);r=day['timeline'][-1];s=day['summary']
            running=6*r['served_total']-4*r['started_sets_total']-.05*r['waiting_customer_minutes']-12*(r['abandoned_total']+s['unfulfilled_at_close'])
            assert abs(running-s['cumulative_reward'])<1e-6
