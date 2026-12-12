import hashlib,json
from pathlib import Path
import numpy as np
from backend.lite_policy import load_lite_model,model_index
ROOT=Path(__file__).resolve().parents[1]/'backend'
def test_all_exported_models():
    for name,meta in model_index().items():
        assert hashlib.sha256((ROOT/'models'/f'{name}.zip').read_bytes()).hexdigest()==meta['checkpoint_sha256']
        model=load_lite_model(name)
        a,_=model.predict(np.zeros(13,dtype=np.float32))
        assert 0<=int(a)<=8

def test_recorded_parity_evidence():
    report=json.loads((ROOT/'data/research/integration_parity.json').read_text())
    assert len(report['results'])==130
    assert sum(r['decisions'] for r in report['results'])==6370
    assert all(r['result']=='match' for r in report['results'])
