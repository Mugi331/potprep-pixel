"""Fast read-only archive APIs, with optional lazy Stable-Baselines3 inference."""
import json
import os
import importlib.util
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
    if os.getenv('REPLAY_ONLY', '1').strip().lower() not in ('0', 'false', 'no'):
        return False
    if importlib.util.find_spec('numpy') is None or importlib.util.find_spec('gymnasium') is None:
        return False
    backend = os.getenv('INFERENCE_BACKEND', 'lite').strip().lower()
    if backend == 'lite':
        return all((ROOT / 'models' / f'{a.lower()}_policy_lite.npz').is_file() for a in ALGOS)
    if backend == 'sb3':
        return importlib.util.find_spec('stable_baselines3') is not None
    return False


def valid_demo_seed(seed):
    # Development samples remain reproducible; 9000–9019 are held-out test seeds.
    # 20000+ allows genuinely new demo days without touching held-out evaluation.
    return 3000 <= seed <= 3019 or 20000 <= seed <= 999999999


def fresh_simulation(algorithm,scenario,seed,mode):
    if algorithm not in (*ALGOS,'Cutoff') or scenario not in SCENARIOS or mode not in MODES:
        raise ValueError('Invalid simulation choice')
    if not valid_demo_seed(seed):raise ValueError('Choose development seeds 3000–3019 or fresh demonstration seeds 20000–999999999; held-out test seeds are excluded')
    if not inference_enabled():raise RuntimeError('Fresh inference is disabled or the selected inference dependencies are unavailable. Verify REPLAY_ONLY, INFERENCE_BACKEND and installed requirements.')
    from .inference import simulate_day
    return simulate_day(algorithm,scenario,seed,mode)
