#!/usr/bin/env python3
"""
train_brain_pytorch.py - the same Door Jarvis brain, written in PyTorch.

Reference version for when you have PyTorch installed (pip install torch).
It uses the same training phrases as train_brain.py and the same 2-layer
network (bag of words -> ReLU hidden layer -> softmax), but lets PyTorch's
autograd compute the backpropagation for you.

The saved file (brain_weights_pytorch.pt) is a PyTorch checkpoint. The runtime
jarvis_door.py loads the NumPy file brain_weights.npz, so train_brain.py is the
one to run for the door assistant itself.

    python3 train_brain_pytorch.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

try:
    import torch
    import torch.nn as nn
except ImportError:
    print("PyTorch is not installed. Install it with:  pip install torch")
    print("Meanwhile, the NumPy version trains the same kind of network:")
    print("    python3 train_brain.py")
    sys.exit(0)

import numpy as np

from brain import build_vocab, greeting_features, vectorize
from train_brain import (
    GREETING_LABELS, INTENT_DATA, INTENT_TEST, PRIORITY_DATA, PRIORITY_TEST,
    augment, greeting_rule,
)


class MLP(nn.Module):
    """input -> Linear -> ReLU -> Linear -> (softmax inside CrossEntropyLoss)."""

    def __init__(self, n_in: int, n_hidden: int, n_out: int):
        super().__init__()
        self.hidden = nn.Linear(n_in, n_hidden)
        self.out = nn.Linear(n_hidden, n_out)

    def forward(self, x):
        return self.out(torch.relu(self.hidden(x)))


def fit(X, y, n_out, hidden, epochs, lr, name):
    torch.manual_seed(7)
    model = MLP(X.shape[1], hidden, n_out)
    opt = torch.optim.SGD(model.parameters(), lr=lr, weight_decay=1e-4)
    loss_fn = nn.CrossEntropyLoss()
    Xt = torch.tensor(X, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.long)
    for epoch in range(1, epochs + 1):
        opt.zero_grad()
        loss = loss_fn(model(Xt), yt)   # forward pass
        loss.backward()                 # backpropagation (autograd)
        opt.step()                      # gradient descent
        if epoch == 1 or epoch % 200 == 0 or epoch == epochs:
            acc = (model(Xt).argmax(1) == yt).float().mean().item()
            print(f"  [{name}] epoch {epoch:4d}  loss={loss.item():.4f}  train_acc={acc:.3f}")
    return model


def accuracy(model, X, y) -> float:
    with torch.no_grad():
        pred = model(torch.tensor(X, dtype=torch.float32)).argmax(1).numpy()
    return float((pred == np.asarray(y)).mean())


def text_dataset(data):
    texts, labels = [], []
    names = list(data.keys())
    for lab, phrases in data.items():
        for p in phrases:
            for v in augment([p]):
                if v not in texts:
                    texts.append(v)
                    labels.append(names.index(lab))
    return texts, labels, names


def train_text_head(name, data, held_out, hidden):
    texts, labels, names = text_dataset(data)
    vocab = build_vocab(texts)
    X = vectorize(texts, vocab)
    model = fit(X, labels, len(names), hidden, epochs=600, lr=0.8, name=name)
    Xt = vectorize([p for p, _ in held_out], vocab)
    yt = [names.index(l) for _, l in held_out]
    print(f"  [{name}] held-out paraphrase accuracy = {accuracy(model, Xt, yt):.3f}")
    return {"state_dict": model.state_dict(), "vocab": vocab, "labels": names,
            "hidden": hidden}


def main() -> None:
    print(f"PyTorch {torch.__version__}")
    intent = train_text_head("intent", INTENT_DATA, INTENT_TEST, hidden=48)
    priority = train_text_head("priority", PRIORITY_DATA, PRIORITY_TEST, hidden=24)

    X, y = [], []
    for hour in range(24):
        for n in range(8):
            X.append(greeting_features(hour, n))
            y.append(GREETING_LABELS.index(greeting_rule(hour, n)))
    greet = fit(np.array(X), y, len(GREETING_LABELS), 16, epochs=1500, lr=0.5, name="greeting")

    out = HERE / "brain_weights_pytorch.pt"
    torch.save({"intent": intent, "priority": priority,
                "greeting": {"state_dict": greet.state_dict(), "labels": GREETING_LABELS}}, out)
    print(f"Saved PyTorch checkpoint -> {out}")


if __name__ == "__main__":
    main()
