"""Deterministic NumPy inference from the verified 04J layer schema."""
from functools import lru_cache
from pathlib import Path
import hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parent/'models'
NETWORKS={'DQN':'DQN_control','PPO':'PPO_entropy','A2C':'A2C_control'}
@lru_cache(maxsize=1)
def model_index(): return json.loads((ROOT/'model_index.json').read_text())
class FrozenLitePolicy:
    def __init__(self,name):
        self.name=name; meta=model_index()[name]; self.output=meta['output']; path=ROOT/f'{name}.npz'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=meta['npz_sha256']:raise RuntimeError(f'Frozen model hash mismatch: {name}')
        self.layers=[]
        with np.load(path,allow_pickle=False) as archive:
            for layer in meta['layers']:
                typ=layer['type']
                if typ=='linear':self.layers.append((typ,archive[layer['weight']].copy(),archive[layer['bias']].copy()))
                elif typ in ('relu','tanh'):self.layers.append((typ,))
                else:raise ValueError(f'Unsupported layer: {typ}')
        if [x[1].shape for x in self.layers if x[0]=='linear']!=[(64,13),(64,64),(9,64)]:raise ValueError('Unexpected frozen architecture')
    def logits_or_q(self,obs):
        x=np.asarray(obs,dtype=np.float32)
        if x.ndim not in (1,2) or x.shape[-1]!=13:raise ValueError('Expected 13 observation features')
        for layer in self.layers:
            if layer[0]=='linear':x=x@layer[1].T+layer[2]
            elif layer[0]=='relu':x=np.maximum(x,0)
            else:x=np.tanh(x)
        return x
    def predict(self,obs,deterministic=True):
        if not deterministic:raise ValueError('Only deterministic inference is supported')
        return np.argmax(self.logits_or_q(obs),axis=-1),None
    def decision_scores(self,obs):
        x=self.logits_or_q(obs)
        if self.output=='q_values':return 'Predicted action Q-values',x.ravel().astype(float).tolist()
        exps=np.exp(x-np.max(x,axis=-1,keepdims=True));return 'Policy action probabilities',(exps/exps.sum(axis=-1,keepdims=True)).ravel().astype(float).tolist()
@lru_cache(maxsize=5)
def load_lite_model(name):return FrozenLitePolicy(NETWORKS.get(name,name))
