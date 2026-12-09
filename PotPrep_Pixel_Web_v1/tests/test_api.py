"""Tests: run python -m pytest -q after pip install -r requirements.txt pytest httpx."""
from fastapi.testclient import TestClient
from backend.main import app
client=TestClient(app)

def test_health_and_config():
    h=client.get('/api/health');assert h.status_code==200
    assert h.json()['replay_ready']
    c=client.get('/api/config').json()
    assert c['seat_capacity']==50 and c['patience_min']==20 and c['patience_max']==35
    assert c['prep_minutes']==20 and c['decision_minutes']==15

def test_real_archived_replays():
    for controller in ('DQN_pure','DQN_late_stop','PPO_pure','PPO_late_stop','A2C_pure','A2C_late_stop','Cutoff_20_15'):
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
    assert len(p['controllers'])==10 and len(p['scenarios'])==50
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
