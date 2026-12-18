import numpy as np


class NumPyRidge:
    """Transparent Ridge Regression solved directly with NumPy."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.mean = None
        self.scale = None
        self.weights = None

    def fit(self, x: np.ndarray, y: np.ndarray):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float).reshape(-1)
        self.mean = x.mean(axis=0)
        self.scale = x.std(axis=0)
        self.scale[self.scale == 0] = 1.0
        xs = (x - self.mean) / self.scale
        xs = np.column_stack([np.ones(len(xs)), xs])
        identity = np.eye(xs.shape[1])
        identity[0, 0] = 0.0
        self.weights = np.linalg.solve(xs.T @ xs + self.alpha * identity, xs.T @ y)
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        xs = (x - self.mean) / self.scale
        xs = np.column_stack([np.ones(len(xs)), xs])
        return xs @ self.weights
