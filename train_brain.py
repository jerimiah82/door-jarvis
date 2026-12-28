#!/usr/bin/env python3
"""
train_brain.py - train Jerimiah's custom Door Jarvis brain from scratch (NumPy).

Trains three small neural networks with real forward passes and backpropagation:
  intent    - understands spoken commands ("what do I have left", "add task ...")
  greeting  - picks a greeting style from the time of day and how much is left
  priority  - ranks a task as high / medium / low

Saves everything to brain_weights.npz. Run:
    python3 train_brain.py
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

from brain import (
    Brain, DEFAULT_WEIGHTS, build_vocab, greeting_features, train_mlp, vectorize,
)

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# 1. Intent data: (phrase, intent)
# ---------------------------------------------------------------------------

INTENT_DATA: dict[str, list[str]] = {
    "briefing": [
        "what do i have left", "what's left to do", "what is left", "whats left",
        "remind me what i have to do", "what are my tasks", "read my list",
        "anything left", "what do i still need to do", "tell me my tasks",
        "briefing", "give me my briefing", "what's on my list today",
        "do i have anything left", "what do i need to do today", "list my tasks",
        "what tasks are left", "read me my to do list", "what's left on my list",
        "jarvis what do i have left", "catch me up", "what should i do",
        "anything i still need to do", "show my tasks", "what is on my list",
        "tell me what's left", "do i still have stuff to do", "my tasks please",
    ],
    "add_task": [
        "add a task", "add homework", "remind me to study", "put this on my list",
        "new task finish the essay", "add finish the essay", "remember to charge the battery",
        "add buy solder", "add task clean my room", "remind me to call grandma",
        "put homework on my list", "add study physics to my list", "new task edit the video",
        "remember to do laundry", "add email my teacher", "remind me to pack my bag",
        "add practice guitar", "new task write my essay", "add read chapter four",
        "put wash the dishes on my list", "remember to submit the assignment",
        "add film the intro", "remind me to water the plants", "add task order parts",
    ],
    "complete_task": [
        "i finished homework", "mark it done", "task complete", "i did it",
        "check off homework", "done with the essay", "finished my task",
        "mark homework complete", "i finished the essay", "mark study physics done",
        "homework is done", "i completed the video edit", "check off laundry",
        "mark the dishes as done", "finished cleaning my room", "i did my homework",
        "cross off buy solder", "mark email my teacher complete", "done with guitar practice",
        "i finished reading chapter four", "the assignment is done", "mark packing done",
        "completed the intro", "i'm done with homework",
    ],
    "greeting": [
        "hello", "hey jarvis", "good morning", "hi", "good evening", "hey",
        "good afternoon", "hello jarvis", "hi jarvis", "hey there", "morning jarvis",
        "yo jarvis", "hello there", "hi there jarvis", "good morning jarvis",
        "evening jarvis", "hey buddy", "what's up jarvis",
    ],
    "status": [
        "system status", "are you online", "status report", "how are you running",
        "diagnostics", "are you working", "status", "run diagnostics",
        "are you there", "is everything working", "system check", "are you ok",
        "report status", "how is the system", "are all systems online", "health check",
    ],
    "stop": [
        "never mind", "stop", "that's all", "goodbye", "quiet", "cancel",
        "bye jarvis", "stop talking", "be quiet", "that's it", "shut up",
        "go to sleep", "thanks that's all", "ok stop", "bye", "see you later",
        "cancel that", "nevermind",
    ],
}

# Held-out paraphrases: never seen during training, used to measure generalization.
INTENT_TEST: list[tuple[str, str]] = [
    ("what do i have left to do", "briefing"),
    ("tell me what is left", "briefing"),
    ("jarvis read my tasks", "briefing"),
    ("anything left on my list", "briefing"),
    ("give me a briefing", "briefing"),
    ("add task study chemistry", "add_task"),
    ("remind me to finish homework", "add_task"),
    ("remember to edit the video", "add_task"),
    ("put laundry on my list", "add_task"),
    ("new task buy a reed switch", "add_task"),
    ("i finished the video", "complete_task"),
    ("mark the essay done", "complete_task"),
    ("check off study physics", "complete_task"),
    ("laundry is done", "complete_task"),
    ("done with homework", "complete_task"),
    ("hey jarvis good morning", "greeting"),
    ("hi there", "greeting"),
    ("hello jarvis good evening", "greeting"),
    ("system status report", "status"),
    ("are you online jarvis", "status"),
    ("run a system check", "status"),
    ("ok that's all", "stop"),
    ("goodbye jarvis", "stop"),
    ("stop please", "stop"),
]

# ---------------------------------------------------------------------------
# 2. Greeting-style data: rules that describe how Jerimiah wants to be greeted.
#    The net learns the mapping (time of day, workload) -> greeting style.
# ---------------------------------------------------------------------------

GREETING_LABELS = ["morning_clear", "morning_busy", "afternoon", "evening", "night", "all_done"]


def greeting_rule(hour: int, open_tasks: int) -> str:
    if open_tasks == 0 and 5 <= hour < 22:
        return "all_done" if hour >= 17 else "morning_clear" if hour < 12 else "all_done"
    if 5 <= hour < 12:
        return "morning_busy"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


# ---------------------------------------------------------------------------
# 3. Priority data: (task text, priority)
# ---------------------------------------------------------------------------

PRIORITY_DATA: dict[str, list[str]] = {
    "high": [
        "homework due tomorrow", "urgent call from school", "fix the bug before the deadline",
        "prep for the final exam", "finish essay due tonight", "study for the physics test",
        "submit assignment", "math test tomorrow", "pay phone bill", "project deadline friday",
        "turn in lab report", "exam prep", "chemistry quiz tomorrow", "finish application deadline",
        "call the doctor today", "urgent fix the code", "scholarship essay due",
        "study for exam", "assignment due today", "submit the form before deadline",
        "test on monday", "finish project due friday", "important meeting tomorrow",
    ],
    "medium": [
        "edit the video", "edit the tiktok clip", "film the build video",
        "practice piano", "sketch the circuit layout", "order jumper wires", "practice guitar", "read chapter four", "film the intro",
        "order parts", "write code for the door sensor", "work on the website",
        "study spanish", "plan the next build", "record voiceover", "organize my desk",
        "research raspberry pi camera", "sketch the enclosure", "update the playlist",
        "learn numpy", "design the thumbnail", "solder the circuit", "write a poem",
        "review notes", "train the model",
    ],
    "low": [
        "clean my room", "clean the garage", "tidy up later", "sort the toolbox",
        "wash the car sometime", "organize my backpack", "do laundry", "wash the dishes", "water the plants",
        "take out the trash", "organize cables", "tidy the desk", "vacuum",
        "fold clothes", "watch a movie", "clean the keyboard", "sort the screws",
        "wipe the monitor", "put away tools", "charge headphones sometime",
        "rearrange the shelf", "dust the shelf", "clean the skateboard bearings",
        "organize the drawer", "sweep the floor",
    ],
}

PRIORITY_TEST: list[tuple[str, str]] = [
    ("history test tomorrow", "high"),
    ("essay due tonight", "high"),
    ("submit the lab report", "high"),
    ("edit the tiktok video", "medium"),
    ("practice the guitar solo", "medium"),
    ("write code for the dashboard", "medium"),
    ("do the laundry", "low"),
    ("clean my desk", "low"),
    ("take the trash out", "low"),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def augment(phrases: list[str]) -> list[str]:
    """Add polite / addressed variants so the net ignores filler words."""
    out = list(phrases)
    for p in phrases:
        out.append(f"jarvis {p}")
        out.append(f"please {p}")
        out.append(f"{p} please")
        out.append(f"hey jarvis {p}")
    # de-duplicate, keep order
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def split(items: list, frac: float, rng: np.random.Generator):
    idx = rng.permutation(len(items))
    k = max(1, int(round(len(items) * frac)))
    val = [items[i] for i in idx[:k]]
    train = [items[i] for i in idx[k:]]
    return train, val


def encode(labels: list[str], names: list[str]) -> np.ndarray:
    return np.array([names.index(l) for l in labels])


def train_text_head(name, data, held_out, hidden, epochs, lr, seed, log_every):
    rng = np.random.default_rng(seed)
    label_names = list(data.keys())
    pairs = [(p, lab) for lab, ps in data.items() for p in ps]
    # Augment every phrase, then hold out 20% of the augmented sentences
    # (stratified by intent) for validation. Held-out sentences are new
    # phrasings built from words the net can see in other sentences.
    aug_pairs, seen = [], set()
    for p, lab in pairs:
        for variant in augment([p]):
            if variant in seen:
                continue  # same sentence produced by two base phrases
            seen.add(variant)
            aug_pairs.append((variant, lab))
    train_texts, train_labels, val_pairs = [], [], []
    for lab in label_names:
        lab_pairs = [pr for pr in aug_pairs if pr[1] == lab]
        tr, va = split(lab_pairs, 0.2, rng)
        train_texts += [t for t, _ in tr]
        train_labels += [l for _, l in tr]
        val_pairs += va
    vocab = build_vocab(train_texts)
    X = vectorize(train_texts, vocab)
    y = encode(train_labels, label_names)
    Xv = vectorize([p for p, _ in val_pairs], vocab)
    yv = encode([l for _, l in val_pairs], label_names)
    Xt = vectorize([p for p, _ in held_out], vocab)
    yt = encode([l for _, l in held_out], label_names)

    print(f"\n[{name}] {len(train_texts)} training phrases, {len(val_pairs)} validation, "
          f"{len(held_out)} held-out paraphrases, vocab {len(vocab)}, hidden {hidden}")
    net, hist = train_mlp(X, y, len(label_names), n_hidden=hidden, epochs=epochs, lr=lr,
                          seed=seed, X_val=Xv, y_val=yv, log_every=log_every)
    res = {
        "train_acc": net.accuracy(X, y),
        "val_acc": net.accuracy(Xv, yv),
        "heldout_acc": net.accuracy(Xt, yt),
        "final_loss": hist[-1]["loss"],
    }
    print(f"[{name}] train_acc={res['train_acc']:.3f}  val_acc={res['val_acc']:.3f}  "
          f"heldout_acc={res['heldout_acc']:.3f}")
    misses = [(p, l, label_names[int(net.predict(vectorize([p], vocab))[0])])
              for p, l in held_out
              if label_names[int(net.predict(vectorize([p], vocab))[0])] != l]
    for p, l, got in misses:
        print(f"    miss: '{p}' expected {l}, got {got}")
    return net, vocab, label_names, res


def train_greeting_head(hidden, epochs, lr, seed, log_every):
    X, y = [], []
    for hour in range(24):
        for n in range(0, 8):
            X.append(greeting_features(hour, n))
            y.append(greeting_rule(hour, n))
    X = np.array(X)
    y = encode(y, GREETING_LABELS)
    print(f"\n[greeting] {len(y)} (hour, open tasks) situations, hidden {hidden}")
    net, hist = train_mlp(X, y, len(GREETING_LABELS), n_hidden=hidden, epochs=epochs,
                          lr=lr, seed=seed, log_every=log_every)
    acc = net.accuracy(X, y)
    print(f"[greeting] train_acc={acc:.3f}")
    return net, {"train_acc": acc, "final_loss": hist[-1]["loss"]}


def main() -> None:
    ap = argparse.ArgumentParser(description="Train the Door Jarvis brain (NumPy, from scratch).")
    ap.add_argument("--out", default=str(DEFAULT_WEIGHTS), help="weights file to save")
    ap.add_argument("--epochs", type=int, default=600)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--quiet", action="store_true", help="only print final results")
    args = ap.parse_args()
    log_every = 0 if args.quiet else 100
    t0 = time.time()

    intent_net, intent_vocab, intent_labels, intent_res = train_text_head(
        "intent", INTENT_DATA, INTENT_TEST, hidden=48, epochs=args.epochs, lr=0.8,
        seed=args.seed, log_every=log_every)
    prio_net, prio_vocab, prio_labels, prio_res = train_text_head(
        "priority", PRIORITY_DATA, PRIORITY_TEST, hidden=24, epochs=args.epochs, lr=0.8,
        seed=args.seed, log_every=log_every)
    greet_net, greet_res = train_greeting_head(hidden=16, epochs=1500, lr=0.5,
                                               seed=args.seed, log_every=0 if args.quiet else 500)

    meta = {
        "framework": "numpy-from-scratch",
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "results": {"intent": intent_res, "priority": prio_res, "greeting": greet_res},
    }
    brain = Brain(
        heads={"intent": intent_net, "greeting": greet_net, "priority": prio_net},
        vocabs={"intent": intent_vocab, "priority": prio_vocab},
        labels={"intent": intent_labels, "greeting": GREETING_LABELS, "priority": prio_labels},
        meta=meta,
    )
    path = brain.save(Path(args.out))
    print(f"\nSaved trained weights -> {path}  ({time.time() - t0:.1f}s)")

    # Quick sanity check by reloading the file exactly as the runtime does.
    reloaded = Brain.load(path)
    for phrase in ["what do i have left", "add task buy solder", "i finished homework", "hey jarvis"]:
        r = reloaded.classify_intent(phrase)
        print(f"  '{phrase}' -> {r['label']} ({r['confidence']:.2f})")


if __name__ == "__main__":
    main()
