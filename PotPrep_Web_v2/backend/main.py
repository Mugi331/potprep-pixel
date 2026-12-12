"""PotPrep pixel restaurant · static UI + read-only academic simulation data."""
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from . import service

ROOT=Path(__file__).resolve().parents[1]
FRONTEND=ROOT/'frontend'
app=FastAPI(title='PotPrep API',version='1.5.3',docs_url='/api/docs',redoc_url=None)
app.mount('/static',StaticFiles(directory=str(FRONTEND)),name='static')

@app.middleware('http')
async def prevent_stale_frontend(request, call_next):
    response = await call_next(request)
    path = request.url.path
    # HTML, executable UI and JSON must agree after a deployment. Large artwork/audio
    # can retain normal cache behaviour; no need to re-download those each visit.
    if path == '/' or path.startswith('/api/') or (path.startswith('/static/') and path.endswith(('.js', '.css', '.html'))):
        response.headers['Cache-Control'] = 'no-store, max-age=0'
    return response


class FreshRequest(BaseModel):
    algorithm:str='Ensemble'
    scenario:str='weekday'
    seed:int=Field(default=3000,ge=3000,le=999999999)
    mode:str='late_stop'

@app.get('/api/health')
def health():
    return {'status':'ok','app':'PotPrep','version':'1.5.3','replay_ready':True,
            'fresh_inference_enabled':service.inference_enabled()}

@app.get('/api/config')
def config():
    return {'algorithms':list(service.ALGOS),'scenarios':service.SCENARIO_LABELS,
            'controllers':list(service.CONTROLLERS),'operation_modes':list(service.MODES),
            'default_controller':'Ensemble_late_stop','default_algorithm':'Ensemble','default_mode':'late_stop','preferred_modes':service.PREFERRED,'freeze_id':'PotPrep_v1_5_04G','default_scenario':'weekday',
            'default_seed':3000,'recorded_seed':3000,'fresh_inference_enabled':service.inference_enabled(),
            'fresh_seed_min':20000,'fresh_seed_max':999999999,
            'seat_capacity':50,'tables':50,'decision_minutes':15,'prep_minutes':20,
            'admissions_close':'21:00','closing':'22:00','patience_min':20,'patience_max':35,'patience_grace':5,
            'waste_target':0.10,'per_scenario_service_target':0.90}

@app.get('/api/replay')
def replay(controller:str=Query('Ensemble_late_stop'),scenario:str=Query('weekday')):
    try:return service.read_replay(controller,scenario)
    except (ValueError,FileNotFoundError) as e:raise HTTPException(400,detail=str(e))

@app.get('/api/performance')
def performance():
    return service.performance()

@app.get('/api/partitions')
def partitions():
    return service.partitions()

@app.get('/api/research')
def research():
    return service.dashboard_research()

@app.get('/api/trial-history')
def trial_history(algorithm:str=Query('DQN'),trial:str=Query('control')):
    try:return service.trial_history(algorithm,trial)
    except ValueError as e:raise HTTPException(400,detail=str(e))

@app.get('/api/training')
def training(algorithm:str=Query('DQN')):
    try:return service.training(algorithm)
    except ValueError as e:raise HTTPException(400,detail=str(e))

@app.post('/api/simulate')
def simulate(req:FreshRequest):
    try:
        return service.fresh_simulation(req.algorithm,req.scenario,req.seed,req.mode)
    except ValueError as e:raise HTTPException(400,detail=str(e))
    except RuntimeError as e:raise HTTPException(503,detail=str(e))
    except (ImportError,FileNotFoundError) as e:raise HTTPException(503,detail='Optional model inference dependencies or checkpoint unavailable: '+str(e))

@app.get('/api/action-insight')
def action_insight(algorithm:str='DQN',scenario:str='weekday',seed:int=3000,step:int=0,mode:str='pure'):
    if algorithm not in service.ALGOS or scenario not in service.SCENARIOS or mode not in service.MODES or not service.valid_demo_seed(seed) or not (0<=step<=48):
        raise HTTPException(400,detail='Invalid insight selection')
    if not service.inference_enabled():raise HTTPException(503,detail='Optional inference disabled in replay-only mode')
    try:
        from .inference import action_insight as f
        return f(algorithm,scenario,seed,step,mode)
    except (ImportError,FileNotFoundError) as e:raise HTTPException(503,detail='Model dependencies unavailable: '+str(e))

@app.get('/')
def index():return FileResponse(FRONTEND/'index.html')
