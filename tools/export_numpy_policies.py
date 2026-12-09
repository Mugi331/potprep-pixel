"""One-time offline export of *frozen* SB3 policy tensors to tiny NumPy files.

Run from the repository root with PyTorch installed (no SB3 required):
    python tools/export_numpy_policies.py

The v1.5 networks use two 64-unit hidden layers. DQN has ReLU and a
9-output Q-network; PPO and A2C have Tanh policy layers with 9 action logits.
This export does not train or modify the policies. It uses the existing
policy.pth weights inside each frozen SB3 model zip.
"""
from pathlib import Path
import io
import zipfile
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'backend' / 'models'


def extract_tensors(algorithm):
    model_file = DEST / f'{algorithm.lower()}_selected.zip'
    with zipfile.ZipFile(model_file) as archive:
        tensors = torch.load(io.BytesIO(archive.read('policy.pth')),
                             map_location='cpu', weights_only=True)
    prefix = 'q_net.q_net.' if algorithm == 'DQN' else 'mlp_extractor.policy_net.'
    layer_keys = [prefix + '0.', prefix + '2.']
    out_key = 'q_net.q_net.4.' if algorithm == 'DQN' else 'action_net.'
    layer_keys.append(out_key)
    arrays = {}
    for i, key in enumerate(layer_keys):
        for label, suffix in [('w', 'weight'), ('b', 'bias')]:
            arrays[f'{label}{i}'] = tensors[key + suffix].detach().cpu().numpy().astype(np.float32)
    arrays['algorithm'] = np.array(algorithm)
    if algorithm != 'DQN':
        arrays['value_w2'] = tensors['value_net.weight'].detach().cpu().numpy().astype(np.float32)
        arrays['value_b2'] = tensors['value_net.bias'].detach().cpu().numpy().astype(np.float32)
        for i, k in enumerate(['mlp_extractor.value_net.0.', 'mlp_extractor.value_net.2.']):
            for label, suffix in [('w','weight'),('b','bias')]:
                arrays[f'value_{label}{i}'] = tensors[k+suffix].detach().cpu().numpy().astype(np.float32)
    dest = DEST / f'{algorithm.lower()}_policy_lite.npz'
    np.savez_compressed(dest, **arrays)
    return dest, tensors


def verify_against_torch(algorithm, arrays, tensor_dict):
    """Compare policy Q/logit values and argmax over 1000 realistic-sized obs."""
    rng = np.random.default_rng(20261209)
    observations = rng.uniform(0.0, 1.0, (1000, 13)).astype(np.float32)
    # ReLU DQN, tanh PPO/A2C. Uses the same matrices as the frozen checkpoints.
    x = torch.from_numpy(observations)
    with torch.no_grad():
        if algorithm == 'DQN':
            p = 'q_net.q_net.'
            for i in (0,2):
                x = torch.relu(torch.nn.functional.linear(x, tensor_dict[f'{p}{i}.weight'],tensor_dict[f'{p}{i}.bias']))
            x = torch.nn.functional.linear(x,tensor_dict[f'{p}4.weight'],tensor_dict[f'{p}4.bias'])
        else:
            p = 'mlp_extractor.policy_net.'
            for i in (0,2):
                x = torch.tanh(torch.nn.functional.linear(x,tensor_dict[f'{p}{i}.weight'],tensor_dict[f'{p}{i}.bias']))
            x = torch.nn.functional.linear(x,tensor_dict['action_net.weight'],tensor_dict['action_net.bias'])
        reference=x.numpy()
    y=observations
    activation = (lambda a: np.maximum(a,0)) if algorithm=='DQN' else np.tanh
    for i in (0,1):
        y=activation(y@arrays[f'w{i}'].T+arrays[f'b{i}'])
    y=y@arrays['w2'].T+arrays['b2']
    delta=float(np.max(np.abs(reference-y)))
    matching=int(np.sum(reference.argmax(axis=1)==y.argmax(axis=1)))
    assert delta < 0.0002, (algorithm,delta)
    assert matching==1000,(algorithm,matching)
    return delta,matching


if __name__=='__main__':
    for alg in ('DQN','PPO','A2C'):
        file,tensors=extract_tensors(alg)
        with np.load(file,allow_pickle=False) as loaded:
            arrays={k:loaded[k] for k in loaded.files}
        delta,matching=verify_against_torch(alg,arrays,tensors)
        print(f'{alg}: {file.name} ({file.stat().st_size} bytes); '
              f'1000/1000 actions agree with PyTorch; max logit/Q delta {delta:.7g}')
