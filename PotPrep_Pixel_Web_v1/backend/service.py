"""Fast read-only archive APIs, with optional lazy Stable-Baselines3 inference."""
import json
import os
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
ALGOS=('DQN','PPO','A2C')
SCENARIOS=('weekday','weekend','holiday','surge','drop')
MODES=('pure','late_stop')
CONTROLLERS=tuple([f'{a}_{m}' for a in ALGOS for m in MODES]+['Cutoff_20_15'])
OPTIONAL_CONTROLLERS=tuple(f'{a}_late_stop_surge' for a in ALGOS)
SCENARIO_LABELS={'weekday':'Weekday','weekend':'Weekend','holiday':'Holiday','surge':'Unexpected Surge','drop':'Unexpected Drop'}


def jsonfile(path):
    return json.loads(path.read_text(encoding='utf-8'))


def read_replay(controller,scenario):
    if controller not in (*CONTROLLERS,*OPTIONAL_CONTROLLERS) or scenario not in SCENARIOS:
        raise ValueError('Unknown controller or scenario')
    path=DATA/'replays'/f'{controller}__{scenario}.json'
    if not path.is_file():raise FileNotFoundError('Recorded day not available')
    return jsonfile(path)

@lru_cache(maxsize=1)
def performance():
    return jsonfile(DATA/'performance.json')

@lru_cache(maxsize=3)
def training(algorithm):
    if algorithm not in ALGOS:raise ValueError('Unknown algorithm')
    return jsonfile(DATA/f'training_{algorithm.lower()}.json')


def inference_enabled():
    return os.getenv('REPLAY_ONLY','1').strip().lower() in ('0','false','no')


def fresh_simulation(algorithm,scenario,seed,mode):
    if not inference_enabled():raise RuntimeError('Fresh inference is disabled in replay-only mode. Enable it in Advanced Settings on a machine with model dependencies.')
    if algorithm not in (*ALGOS,'Cutoff') or scenario not in SCENARIOS or mode not in MODES:
        raise ValueError('Invalid simulation choice')
    if seed < 3000 or seed > 3019:raise ValueError('Only development seeds 3000–3019 are supported in the demo')
    from .inference import simulate_day
    return simulate_day(algorithm,scenario,seed,mode)
