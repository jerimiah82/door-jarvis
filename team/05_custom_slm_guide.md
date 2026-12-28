# Building & Training a Tiny Transformer (10M–50M) From Scratch in PyTorch

*A clear, honest beginner guide for the **Door Jarvis** project — targeting a single home GPU (RTX 3060 12 GB).*

---

## 1. The Honest Truth Up Front

Training a **10M–50M parameter** language model from scratch on one home GPU is one of the best ways to truly understand how modern AI works. Every piece—tokenization, attention, loss, backprop, sampling—fits in a few hundred lines of readable PyTorch.

**Set expectations realistically before you start:**
- A 10M–50M model trained from scratch **will not** behave like ChatGPT, Claude, or even a pretrained 3B–8B model. It won't reliably know world facts, do multi-step reasoning, or hold open-ended conversations.
- What it **can** do well: learn clean grammar on a focused domain (like short stories or simple English), run blazingly fast on CPU/edge hardware, and—after a tiny fine-tune—handle **narrow, structured Door Jarvis tasks** (e.g., classifying door commands, routing intents, or generating short templated responses).
- **Smart Door Jarvis architecture:** Build this scratch SLM to master the fundamentals (and optionally use it as a fast local intent router), while relying on a pretrained quantized 1.5B–3B+ model (via `llama.cpp` / Ollama) whenever Door Jarvis needs open-ended intelligence.

---

## 2. Hardware Reality Check: RTX 3060 (12 GB VRAM)

An **RTX 3060 (12 GB)** is actually a great starter card for tiny transformers because of its 12 GB VRAM and Ampere Tensor Cores (`bfloat16` / `float16` support):

- **Parameter + Optimizer Memory (AdamW + mixed precision):** Roughly **16–18 bytes per parameter** during training (FP32 master weights, FP32 AdamW momentum/variance, gradients).
  - **15M params:** ~0.27 GB for weights/optimizer (leaves >11 GB for activations & batch size).
  - **30M params:** ~0.54 GB for weights/optimizer.
  - **50M params:** ~0.90 GB for weights/optimizer.
- **What actually eats VRAM:** **Activations** (batch size × sequence length × hidden size × layers). Use **gradient accumulation** (small micro-batch like 8–16, accumulate 4–8 steps) and PyTorch's fused `scaled_dot_product_attention` (FlashAttention) to keep VRAM comfortably under 8–10 GB.

---

## 3. Step 1 — Tokenizer (Keep the Vocab Small!)

A common beginner mistake is copying GPT-2's 50,257-token vocabulary onto a 15M-parameter model. At `d_model = 384`, a 50k vocab spends **19.3M parameters** just on the embedding table—more than the entire transformer!

**Rule of thumb for tiny models:**
- **10M–20M model:** `vocab_size = 4,096` to `8,192`
- **30M–50M model:** `vocab_size = 8,192` to `16,384`

Train a fast Byte-Level BPE tokenizer on your dataset using Hugging Face `tokenizers`:

```python
# pip install tokenizers
from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers

tokenizer = Tokenizer(models.BPE())
tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tokenizer.decoder = decoders.ByteLevel()

trainer = trainers.BpeTrainer(
    vocab_size=8192,
    min_frequency=2,
    special_tokens=["<|endoftext|>", "<|pad|>", "<|user|>", "<|jarvis|>"],
)

tokenizer.train(["data/train.txt"], trainer)
tokenizer.save("tokenizer_8k.json")
```

This takes under a minute on a few hundred MB of text and gives you compact token IDs that fit inside `uint16` (2 bytes per token).

---

## 4. Step 2 — Dataset Preparation

### How much data do you need?
A useful compute-optimal baseline (Chinchilla scaling) is **~20 tokens per parameter**:
- **15M params:** ~300M tokens (~1.2 GB of raw text)
- **30M params:** ~600M tokens (~2.4 GB of raw text)
- **50M params:** ~1.0B tokens (~4.0 GB of raw text)

*(You can train on less to verify your code works, or train slightly longer—30–50 tokens/param—for better small-model quality.)*

### Best beginner datasets
1. **TinyStories (`roneneldan/TinyStories`)** — ~500M tokens of clean, simple English. **Start here.** Even a 10M–15M model produces shockingly coherent paragraphs on TinyStories in ~1–2 hours, which proves your code has no bugs.
2. **FineWeb-Edu (10BT sample, slice the first 500M–1B tokens)** — Much higher-quality educational web text if you want a 30M–50M model with broader vocabulary.
3. **Custom Door Jarvis SFT dataset (Stage 2)** — 1,000–5,000 short examples of commands, greetings, and structured JSON intents (see Step 5).

### Pre-tokenize into binary `memmap` shards
Never tokenize text on the fly inside the PyTorch training loop—it will starve your GPU. Tokenize once into a flat `uint16` binary file:

```python
import numpy as np
from tokenizers import Tokenizer

tok = Tokenizer.from_file("tokenizer_8k.json")
eos_id = tok.token_to_id("<|endoftext|>")

ids = []
with open("data/train.txt", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            ids.extend(tok.encode(line).ids)
            ids.append(eos_id)

arr = np.array(ids, dtype=np.uint16)
arr.tofile("data/train.bin")
print(f"Saved {len(arr):,} tokens")
```

During training, load it with `np.memmap("data/train.bin", dtype=np.uint16, mode="r")` and slice random `ctx_len + 1` chunks (`x = chunk[:-1]`, `y = chunk[1:]`).

---

## 5. Step 3 — Model Architecture (10M–50M in Clean PyTorch)

### Recommended Configs (with tied input/output embeddings)

| Tier | Approx. Params | `vocab` | `d_model` | `n_layers` | `n_heads` | `ctx_len` | Best Use |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Starter** | **~13.8M** | 8,192 | 384 | 6 | 6 | 512 | Fast debugging & TinyStories |
| **Sweet Spot** | **~29.9M** | 8,192 | 512 | 8 | 8 | 512–1024 | Best balance on RTX 3060 |
| **Upper Practical** | **~59.8M** | 16,384 | 640 | 10 | 10 | 1024 | Max realistic scratch run |

*(Tip: Setting `vocab=8192`, `d_model=576`, `n_layers=10`, `n_heads=9` lands right around **~45M** parameters.)*

### Minimal, Modern Decoder-Only Transformer

```python
import torch
import torch.nn as nn
import torch.nn.functional as F

class CausalSelfAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.0):
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.proj = nn.Linear(d_model, d_model, bias=False)
        self.dropout = dropout

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        k = k.view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        v = v.view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        # Uses FlashAttention automatically on RTX 3060 (Ampere) in bf16/fp16
        y = F.scaled_dot_product_attention(
            q, k, v, is_causal=True, dropout_p=self.dropout if self.training else 0.0
        )
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.proj(y)

class Block(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.0):
        super().__init__()
        self.ln1 = nn.RMSNorm(d_model)
        self.attn = CausalSelfAttention(d_model, n_heads, dropout)
        self.ln2 = nn.RMSNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, 4 * d_model, bias=False),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model, bias=False),
        )

    def forward(self, x):
        x = x + self.attn(self.ln1(x))
        x = x + self.mlp(self.ln2(x))
        return x

class TinyLM(nn.Module):
    def __init__(self, vocab_size=8192, d_model=512, n_layers=8, n_heads=8, ctx_len=512):
        super().__init__()
        self.ctx_len = ctx_len
        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(ctx_len, d_model)
        self.blocks = nn.ModuleList([Block(d_model, n_heads) for _ in range(n_layers)])
        self.ln_f = nn.RMSNorm(d_model)
        self.lm_head = nn.Linear(d_model, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight  # Weight tying saves millions of params

    def forward(self, idx, targets=None):
        B, T = idx.shape
        pos = torch.arange(T, device=idx.device)
        x = self.tok_emb(idx) + self.pos_emb(pos)
        for blk in self.blocks:
            x = blk(x)
        logits = self.lm_head(self.ln_f(x))
        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.view(-1, logits.size(-1)), targets.view(-1))
        return logits, loss
```

---

## 6. Step 4 — Training Setup & RTX 3060 Time Estimates

### Essential Training Hyperparameters
- **Precision:** `torch.amp.autocast("cuda", dtype=torch.bfloat16)` (RTX 3060 supports native `bf16`—no `GradScaler` headaches).
- **Optimizer:** `torch.optim.AdamW(model.parameters(), lr=6e-4, betas=(0.9, 0.95), weight_decay=0.1, fused=True)`
- **Schedule:** Linear warmup for the first 2–5% of steps, then cosine decay down to `6e-5`.
- **Gradient clipping:** `torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)`.
- **Effective batch size:** Target **~65k–131k tokens per optimizer step** (e.g., `micro_batch=16`, `ctx_len=512`, `grad_accum=8` → `65,536` tokens/step).
- **Compile:** `model = torch.compile(model)` gives a free 15–30% speedup on Linux (optional on Windows).

### Realistic Training Time on an RTX 3060 (12 GB)

Assuming `bf16` mixed precision + FlashAttention + `ctx_len=512` (actual speed varies with `torch.compile`, sequence length, and GPU thermals):

| Model Size | Target Tokens | Typical Throughput (RTX 3060) | Est. Wall-Clock Time |
| :--- | :---: | :---: | :---: |
| **~12M–15M** | 200M–300M | ~45,000 – 80,000 tok/s | **~45 min – 2 hours** |
| **~30M** | 600M | ~20,000 – 40,000 tok/s | **~4 – 8 hours** (overnight) |
| **~50M** | 1.0B | ~10,000 – 22,000 tok/s | **~12 – 28 hours** (full day+) |

**Sanity-check milestones:**
- **Step 0:** Initial loss should be close to `ln(vocab_size)` (for 8,192 vocab, `ln(8192) ≈ 9.01`). If it's wildly different, check your initialization or labels.
- **First 15 minutes:** Loss should drop rapidly below `4.5`, and greedy/top-k samples should start forming real English words.
- **Good TinyStories convergence:** Validation loss around `1.3 – 1.8`.
- **Good FineWeb-Edu convergence (30M–50M):** Validation loss around `2.8 – 3.4`.

---

## 7. Step 5 — Adapting It for Door Jarvis (Supervised Fine-Tuning)

Once your base model speaks coherent English, you can specialize it for Door Jarvis in **2–5 minutes** using Supervised Fine-Tuning (SFT):

1. Build a small JSONL dataset of 1,000–5,000 Door Jarvis examples:
   ```text
   <|user|>Unlock the front door for 30 seconds<|jarvis|>{"intent":"unlock_door","duration_sec":30,"reply":"Unlocking the front door for 30 seconds."}<|endoftext|>
   <|user|>Who was at the door earlier?<|jarvis|>{"intent":"check_door_log","reply":"Let me check the recent door activity for you."}<|endoftext|>
   ```
2. Mask out the loss (`ignore_index=-100`) on `<|user|>...` tokens so the model only learns to predict the `<|jarvis|>` output.
3. Fine-tune with a lower learning rate (`lr=5e-5`) for **2–3 epochs** and watch validation loss so it doesn't overfit.

---

## 8. Realistic Capabilities & Bottom Line

### What a 10M–50M scratch model CAN do
- **Ultra-fast local inference:** Runs at 50–200+ tokens/sec on a modest CPU or Raspberry Pi without needing a GPU.
- **Structured intent routing:** Turn predictable spoken phrases into JSON commands (`lock`, `unlock`, `status`, `greet`, `alert`) with near-zero latency.
- **Domain-specific short text:** Generate short, grammatical, on-theme replies when the vocabulary and patterns match its training set.
- **Complete transparency:** You own 100% of the weights, tokenizer, and training data—and you'll understand transformers inside and out.

### What it CANNOT do
- **General knowledge or reasoning:** It will hallucinate basic facts and fail at multi-step logic or math.
- **Robust handling of weird/unseen phrasing:** If someone says something far outside its SFT examples, a 30M scratch model will stumble.
- **Replacing a modern LLM:** A pretrained 1.5B–3B model (trained on trillions of tokens) will crush a 50M scratch model on open-ended conversation.

### Recommended Path for Door Jarvis
1. **Weekend 1 (Learning + Proof of Concept):** Train a **~15M** model on TinyStories (~1 hour on RTX 3060) to verify your pipeline end-to-end.
2. **Weekend 2 (Useful Toy / Router):** Train a **~30M** model on FineWeb-Edu (~6 hours overnight), then SFT it on Door Jarvis intents + short responses.
3. **Production Door Jarvis Brain:** Keep your custom 30M model as an optional instant local intent/command router (or portfolio centerpiece), and hand complex open-ended questions off to a pretrained quantized 3B–8B local model or cloud API.
