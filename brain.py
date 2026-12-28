#!/usr/bin/env python3
"""
brain.py - Jerimiah's custom neural network, written from scratch in NumPy.

Shared by train_brain.py (training), jarvis_door.py (runtime) and web_dashboard.py.

Architecture (a 2-layer multilayer perceptron, one per "head"):

    text --> bag-of-words vector x (one count per vocabulary word)
         --> hidden  h = ReLU(x @ W1 + b1)
         --> logits  z = h @ W2 + b2
         --> probs   p = softmax(z)

Training uses real backpropagation: the gradient of the cross-entropy loss is
pushed back through the softmax, the output layer, the ReLU and the input layer,
and plain gradient descent nudges every weight.

Three heads live in one weights file (brain_weights.npz):
  intent    - what a spoken command means (briefing, add_task, complete_task, ...)
  greeting  - which greeting style fits the moment (time of day + workload)
  priority  - how urgent a task is (high / medium / low)
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DEFAULT_WEIGHTS = HERE / "brain_weights.npz"

HEADS = ("intent", "greeting", "priority")

# ---------------------------------------------------------------------------
# Text -> numbers
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(r"[a-z0-9']+")

# Contractions are expanded so "what's" and "what is" look the same to the net.
_CONTRACTIONS = {
    "what's": "what is", "whats": "what is", "i'm": "i am", "im": "i am",
    "i've": "i have", "ive": "i have", "don't": "do not", "dont": "do not",
    "can't": "cannot", "cant": "cannot", "it's": "it is", "that's": "that is",
    "thats": "that is", "let's": "let us", "you're": "you are", "i'll": "i will",
    "didn't": "did not", "haven't": "have not", "isn't": "is not",
}


def tokenize(text: str) -> list[str]:
    text = text.lower().replace("\u2019", "'")
    words = _TOKEN_RE.findall(text)
    out: list[str] = []
    for w in words:
        w = w.strip("'")
        if not w:
            continue
        out.extend(_CONTRACTIONS.get(w, w).split())
    return out


def vectorize(texts: list[str], vocab: list[str]) -> np.ndarray:
    """Bag-of-words count matrix, shape (len(texts), len(vocab))."""
    index = {w: i for i, w in enumerate(vocab)}
    X = np.zeros((len(texts), len(vocab)), dtype=np.float64)
    for r, t in enumerate(texts):
        for w in tokenize(t):
            j = index.get(w)
            if j is not None:
                X[r, j] += 1.0
    return X


def build_vocab(texts: list[str], min_count: int = 1) -> list[str]:
    counts: dict[str, int] = {}
    for t in texts:
        for w in set(tokenize(t)):
            counts[w] = counts.get(w, 0) + 1
    return sorted(w for w, c in counts.items() if c >= min_count)


# ---------------------------------------------------------------------------
# The network
# ---------------------------------------------------------------------------

def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


class NeuralNet:
    """2-layer MLP: input -> ReLU hidden -> softmax output."""

    def __init__(self, n_in: int, n_hidden: int, n_out: int, seed: int = 0):
        rng = np.random.default_rng(seed)
        # He initialization keeps ReLU activations well scaled at the start.
        self.W1 = rng.normal(0, np.sqrt(2.0 / n_in), size=(n_in, n_hidden))
        self.b1 = np.zeros(n_hidden)
        self.W2 = rng.normal(0, np.sqrt(2.0 / n_hidden), size=(n_hidden, n_out))
        self.b2 = np.zeros(n_out)

    # ---- forward pass -----------------------------------------------------
    def forward(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        h = np.maximum(X @ self.W1 + self.b1, 0.0)
        probs = softmax(h @ self.W2 + self.b2)
        return h, probs

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.forward(X)[1]

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.predict_proba(X).argmax(axis=1)

    # ---- loss + backward pass --------------------------------------------
    @staticmethod
    def loss(probs: np.ndarray, y: np.ndarray) -> float:
        n = len(y)
        return float(-np.log(probs[np.arange(n), y] + 1e-12).mean())

    def backward(self, X, h, probs, y, l2: float = 0.0) -> dict[str, np.ndarray]:
        n = len(y)
        # dL/dz for softmax + cross-entropy is simply (p - one_hot(y)) / n
        dz = probs.copy()
        dz[np.arange(n), y] -= 1.0
        dz /= n
        dW2 = h.T @ dz + l2 * self.W2
        db2 = dz.sum(axis=0)
        dh = dz @ self.W2.T
        dh[h <= 0.0] = 0.0  # ReLU derivative
        dW1 = X.T @ dh + l2 * self.W1
        db1 = dh.sum(axis=0)
        return {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2}

    def step(self, grads: dict[str, np.ndarray], lr: float) -> None:
        self.W1 -= lr * grads["W1"]
        self.b1 -= lr * grads["b1"]
        self.W2 -= lr * grads["W2"]
        self.b2 -= lr * grads["b2"]

    def accuracy(self, X: np.ndarray, y: np.ndarray) -> float:
        return float((self.predict(X) == y).mean())


def train_mlp(
    X: np.ndarray,
    y: np.ndarray,
    n_out: int,
    n_hidden: int = 32,
    epochs: int = 400,
    lr: float = 0.5,
    l2: float = 1e-4,
    seed: int = 0,
    X_val: np.ndarray | None = None,
    y_val: np.ndarray | None = None,
    log_every: int = 0,
) -> tuple[NeuralNet, list[dict]]:
    net = NeuralNet(X.shape[1], n_hidden, n_out, seed=seed)
    history: list[dict] = []
    for epoch in range(1, epochs + 1):
        h, probs = net.forward(X)
        loss = net.loss(probs, y)
        net.step(net.backward(X, h, probs, y, l2=l2), lr)
        row = {"epoch": epoch, "loss": loss, "train_acc": net.accuracy(X, y)}
        if X_val is not None and y_val is not None:
            row["val_acc"] = net.accuracy(X_val, y_val)
        history.append(row)
        if log_every and (epoch == 1 or epoch % log_every == 0 or epoch == epochs):
            extra = f"  val_acc={row['val_acc']:.3f}" if "val_acc" in row else ""
            print(f"  epoch {epoch:4d}  loss={loss:.4f}  train_acc={row['train_acc']:.3f}{extra}")
    return net, history


# ---------------------------------------------------------------------------
# Greeting / priority feature builders
# ---------------------------------------------------------------------------

TIME_BUCKETS = ("morning", "afternoon", "evening", "night")
LOAD_BUCKETS = ("none", "few", "many")


def time_bucket(hour: int) -> str:
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def load_bucket(open_tasks: int) -> str:
    if open_tasks <= 0:
        return "none"
    if open_tasks <= 3:
        return "few"
    return "many"


def greeting_features(hour: int, open_tasks: int) -> np.ndarray:
    """One-hot time bucket + one-hot workload bucket (7 inputs)."""
    x = np.zeros(len(TIME_BUCKETS) + len(LOAD_BUCKETS))
    x[TIME_BUCKETS.index(time_bucket(hour))] = 1.0
    x[len(TIME_BUCKETS) + LOAD_BUCKETS.index(load_bucket(open_tasks))] = 1.0
    return x


# ---------------------------------------------------------------------------
# Saved brain: three heads + vocabularies + labels
# ---------------------------------------------------------------------------

class Brain:
    def __init__(self, heads: dict[str, NeuralNet], vocabs: dict[str, list[str]],
                 labels: dict[str, list[str]], meta: dict | None = None):
        self.heads = heads
        self.vocabs = vocabs
        self.labels = labels
        self.meta = meta or {}

    # ---- persistence ------------------------------------------------------
    def save(self, path: Path | str = DEFAULT_WEIGHTS) -> Path:
        path = Path(path)
        arrays: dict[str, np.ndarray] = {}
        for name, net in self.heads.items():
            arrays[f"{name}.W1"] = net.W1
            arrays[f"{name}.b1"] = net.b1
            arrays[f"{name}.W2"] = net.W2
            arrays[f"{name}.b2"] = net.b2
        info = {"vocabs": self.vocabs, "labels": self.labels, "meta": self.meta}
        arrays["__info__"] = np.array(json.dumps(info))
        np.savez(path, **arrays)
        return path

    @classmethod
    def load(cls, path: Path | str = DEFAULT_WEIGHTS) -> "Brain":
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"{path} not found. Run: python3 train_brain.py")
        data = np.load(path, allow_pickle=False)
        info = json.loads(str(data["__info__"]))
        heads = {}
        for name in HEADS:
            net = NeuralNet.__new__(NeuralNet)
            net.W1 = data[f"{name}.W1"]
            net.b1 = data[f"{name}.b1"]
            net.W2 = data[f"{name}.W2"]
            net.b2 = data[f"{name}.b2"]
            heads[name] = net
        return cls(heads, info["vocabs"], info["labels"], info.get("meta", {}))

    # ---- inference --------------------------------------------------------
    def _classify_text(self, head: str, text: str) -> dict:
        X = vectorize([text], self.vocabs[head])
        probs = self.heads[head].predict_proba(X)[0]
        order = probs.argsort()[::-1]
        known = int(X.sum())
        return {
            "label": self.labels[head][int(order[0])],
            "confidence": float(probs[order[0]]),
            "known_words": known,
            "scores": {self.labels[head][int(i)]: round(float(probs[i]), 4) for i in order},
        }

    def classify_intent(self, text: str, min_confidence: float = 0.45) -> dict:
        res = self._classify_text("intent", text)
        # If the sentence shares no words with anything it was trained on,
        # or the net is unsure, say so instead of guessing.
        if res["known_words"] == 0 or res["confidence"] < min_confidence:
            res["label"] = "unknown"
        return res

    def classify_priority(self, task_text: str) -> dict:
        return self._classify_text("priority", task_text)

    def choose_greeting(self, hour: int, open_tasks: int) -> dict:
        X = greeting_features(hour, open_tasks)[None, :]
        probs = self.heads["greeting"].predict_proba(X)[0]
        i = int(probs.argmax())
        return {"label": self.labels["greeting"][i], "confidence": float(probs[i])}


# Greeting templates. The neural net picks the style; the template fills in the name.
GREETING_TEMPLATES = {
    "morning_clear": "Good morning, {name}. Your list is clear.",
    "morning_busy": "Good morning, {name}.",
    "afternoon": "Good afternoon, {name}.",
    "evening": "Good evening, {name}.",
    "night": "Hey {name}, it's late.",
    "all_done": "Nice work, {name}. Everything on your list is done.",
}
