"""CPU-only inference for frozen PotPrep v1.5 policies, using NumPy.

These files were exported directly from the existing SB3 policy.pth tensors.
No model retraining, ONNX, PyTorch, or SB3 is required on the web server.
The original v1.5 simulator is still used to generate each new day.

DQN: ReLU(13→64) → ReLU(64→64) → 9 action Q-values → argmax.
PPO/A2C: Tanh(13→64) → Tanh(64→64) → 9 action logits → argmax.
"""
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent

class FrozenLitePolicy:
    def __init__(self, algorithm):
        if algorithm not in ('DQN', 'PPO', 'A2C'):
            raise ValueError(f'Unknown frozen policy {algorithm}')
        self.algorithm = algorithm
        path = ROOT / 'models' / f'{algorithm.lower()}_policy_lite.npz'
        if not path.exists():
            raise FileNotFoundError(f'Missing exported lite policy {path.name}')
        with np.load(path, allow_pickle=False) as archive:
            self.weights = tuple(archive[f'w{i}'].copy() for i in range(3))
            self.biases = tuple(archive[f'b{i}'].copy() for i in range(3))
            assert str(archive['algorithm']) == algorithm
        assert self.weights[0].shape == (64, 13)
        assert self.weights[1].shape == (64, 64)
        assert self.weights[2].shape == (9, 64)

    def logits_or_q(self, obs):
        # Corresponds to SB3 preprocessing for a 13-feature float32 Box:
        # unnormalised observations are passed directly to the MLP.
        x = np.asarray(obs, dtype=np.float32)
        if x.ndim not in (1, 2) or x.shape[-1] != 13:
            raise ValueError('Expected observations with 13 features')
        for i in (0, 1):
            x = x @ self.weights[i].T + self.biases[i]
            x = np.maximum(x, 0) if self.algorithm == 'DQN' else np.tanh(x)
        return x @ self.weights[2].T + self.biases[2]

    def predict(self, obs, deterministic=True):
        # The project's evaluations always used deterministic=True.
        if not deterministic:
            raise ValueError('This deployment supports deterministic policies only')
        scores = self.logits_or_q(obs)
        result = np.argmax(scores, axis=-1)
        return result, None

    def decision_scores(self, obs):
        scores = self.logits_or_q(obs)
        if self.algorithm == 'DQN':
            return 'Predicted action Q-values', np.asarray(scores).ravel().astype(float).tolist()
        shifted = scores - np.max(scores, axis=-1, keepdims=True)
        exps = np.exp(shifted)
        probabilities = exps / np.sum(exps, axis=-1, keepdims=True)
        return 'Policy action probabilities', np.asarray(probabilities).ravel().astype(float).tolist()


@lru_cache(maxsize=1)  # Avoid accumulating unnecessary models in Render RAM
def load_lite_model(algorithm):
    return FrozenLitePolicy(algorithm)
