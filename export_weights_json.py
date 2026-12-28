#!/usr/bin/env python3
"""Export brain_weights.npz (the trained NumPy brain) to brain_weights.json
so the GitHub Pages site can run the same forward pass in JavaScript."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HEADS = ("intent", "greeting", "priority")


def export(src: Path = HERE / "brain_weights.npz", dst: Path = HERE / "brain_weights.json") -> Path:
    data = np.load(src, allow_pickle=False)
    info = json.loads(str(data["__info__"]))
    out = {
        "format": "door-jarvis-brain-v1",
        "architecture": "bag-of-words -> ReLU hidden -> softmax (per head)",
        "vocabs": info["vocabs"],
        "labels": info["labels"],
        "meta": info.get("meta", {}),
        "heads": {},
    }
    for name in HEADS:
        out["heads"][name] = {
            k: np.round(data[f"{name}.{k}"].astype(np.float64), 8).tolist()
            for k in ("W1", "b1", "W2", "b2")
        }
    dst.write_text(json.dumps(out, separators=(",", ":")))
    return dst


if __name__ == "__main__":
    p = export()
    print(f"wrote {p} ({p.stat().st_size} bytes)")
