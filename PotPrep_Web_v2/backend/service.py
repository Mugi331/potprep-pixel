"""Fast read-only archive APIs, with optional lazy Stable-Baselines3 inference."""
import json
import os
import importlib.util
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
ALGOS=('DQN','PPO','A2C','Ensemble')
PREFERRED={'DQN':'late_stop','PPO':'late_stop','A2C':'late_stop_surge','Ensemble':'late_stop','Cutoff':'pure'}
NETWORKS=('DQN_control','PPO_entropy','A2C_control','PPO_clip','A2C_lower')
SCENARIOS=('weekday','weekend','holiday','surge','drop')
MODES=('pure','late_stop','late_stop_surge')
CONTROLLERS=tuple([f'{a}_{m}' for a in ALGOS for m in MODES]+['Cutoff_20_15'])
OPTIONAL_CONTROLLERS=()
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

@lru_cache(maxsize=1)
def partitions():
    return jsonfile(DATA/'research'/'partitions.json')

@lru_cache(maxsize=3)
def training(algorithm):
    if algorithm not in ('DQN','PPO','A2C'):raise ValueError('Unknown training algorithm')
    return jsonfile(DATA/f'training_{algorithm.lower()}.json')


def inference_enabled():
    if os.getenv('REPLAY_ONLY', '1').strip().lower() not in ('0', 'false', 'no'):
        return False
    if importlib.util.find_spec('numpy') is None or importlib.util.find_spec('gymnasium') is None:
        return False
    backend = os.getenv('INFERENCE_BACKEND', 'lite').strip().lower()
    if backend == 'lite':
        return all((ROOT / 'models' / f'{a}.npz').is_file() for a in NETWORKS)
    if backend == 'sb3':
        return importlib.util.find_spec('stable_baselines3') is not None and all((ROOT/'models'/f'{a}.zip').is_file() for a in NETWORKS)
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


@lru_cache(maxsize=1)
def dashboard_research():
    return jsonfile(DATA/'research'/'dashboard.json')

@lru_cache(maxsize=12)
def trial_history(algorithm,trial):
    lab=dashboard_research()['lab']
    if algorithm not in lab or trial not in lab[algorithm]['trials']:
        raise ValueError('Unknown model or trial')
    return jsonfile(DATA/'research'/f'lab_{algorithm}_{trial}.json')
