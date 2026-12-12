"""Fresh inference smoke and archived policy parity tests.

Requires the lite runtime dependencies in requirements.txt; tests are skipped
if Gymnasium is unavailable (the replay-only dev environment).
"""
import json
import os
import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec('gymnasium') is None,
    reason='Gymnasium is required for fresh simulation integration tests',
)


def test_new_day_api(monkeypatch):
    from fastapi.testclient import TestClient
    from backend.main import app
    monkeypatch.setenv('REPLAY_ONLY', '0')
    monkeypatch.setenv('INFERENCE_BACKEND', 'lite')
    client = TestClient(app)
    health = client.get('/api/health').json()
    assert health['fresh_inference_enabled'] is True
    for algorithm in ('DQN', 'PPO', 'A2C', 'Ensemble'):
        response = client.post('/api/simulate', json={
            'algorithm': algorithm, 'scenario': 'surge',
            'seed': 20009, 'mode': 'late_stop',
        })
        assert response.status_code == 200, response.text[:200]
        day = response.json()
        assert day['seed'] == 20009
        assert len(day['timeline']) == 750
        assert len(day['decisions']) == 49
        assert day['summary']['started_sets'] == (
            day['summary']['served'] + day['summary']['wasted_sets']
        )
        assert all(d['requested_action'] == 0 for d in day['decisions']
                   if d['decision_minute'] >= 660 and d['waiting_before'] == 0)
    protected = client.post('/api/simulate', json={
        'algorithm': 'PPO', 'scenario': 'weekday', 'seed': 9000,
        'mode': 'late_stop',
    })
    assert protected.status_code == 400  # Reserved held-out seeds


def test_lite_matches_original_archives(monkeypatch):
    from backend.inference import simulate_day
    monkeypatch.setenv('INFERENCE_BACKEND', 'lite')
    root = Path(__file__).resolve().parents[1] / 'backend/data/replays'
    for algorithm in ('DQN', 'PPO', 'A2C', 'Ensemble'):
        for mode in ('pure', 'late_stop','late_stop_surge'):
            for scenario in ('weekday', 'weekend', 'holiday', 'surge', 'drop'):
                recorded = json.loads(
                    (root / f'{algorithm}_{mode}__{scenario}.json').read_text(encoding='utf-8')
                )
                fresh = simulate_day(algorithm, scenario, 3000, mode)
                actions = lambda day: [
                    (d['raw_policy_action'], d['requested_action'], d['executed_action'])
                    for d in day['decisions']
                ]
                assert actions(fresh) == actions(recorded), (algorithm, mode, scenario)
                for metric in ('served', 'started_sets', 'wasted_sets',
                               'ingredient_abandoned', 'capacity_rejected'):
                    assert fresh['summary'][metric] == recorded['summary'][metric]
