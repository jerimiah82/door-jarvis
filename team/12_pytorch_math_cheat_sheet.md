# PyTorch & Neural Network Math Cheat Sheet

A plain-English, literal breakdown of what actually happens inside a PyTorch neural network—written so you understand the real mechanics and can explain every piece cleanly on camera.

---

## 1. Weights (and Biases)

**What they literally are:**
Weights are just floating-point numbers stored inside PyTorch tensors (`nn.Parameter`). Every connection between an input number and a neuron has a weight. A **bias** is one extra number added per neuron so the neuron can shift its output up or down even when all inputs are zero.

**The math (one neuron):**
$$z = w_1 x_1 + w_2 x_2 + \dots + w_n x_n + b$$

For a whole layer in matrix form:
$$z = Wx + b$$

- $x$: input vector (the raw numbers you feed in, such as sensor readings, audio features, or pixels)
- $W$: weight matrix (how much each input matters for each neuron)
- $b$: bias vector (baseline offset)
- $z$: raw output before the activation function

**In PyTorch:**
`nn.Linear(in_features, out_features)` creates `weight` (shape `[out_features, in_features]`) and `bias` (shape `[out_features]`) filled with small random starting numbers. **Training a neural network literally means finding better numbers for `W` and `b`.**

**Say it on camera:**
> "A neural network's memory isn't magic—it's just a grid of decimal numbers called weights. Each weight multiplies an input to decide how much that input counts, and training is just nudging those numbers until the outputs are right."

---

## 2. Activations

**What they literally are:**
An activation function is a fixed, non-linear math rule applied element-by-element to a layer's raw output $z$.

**Why you need them:**
If you stack two linear layers with no activation between them, $W_2(W_1 x + b_1) + b_2$ algebraically collapses into a single linear equation $W_{\text{new}} x + b_{\text{new}}$. No matter how many layers you add, the network could only ever draw straight lines or flat planes. Activations bend the math so the network can represent curves, thresholds, and complex patterns.

**The three you will actually use in PyTorch:**
- **ReLU** (`nn.ReLU()`): $\text{ReLU}(z) = \max(0, z)$. Negative numbers become `0`; positive numbers stay as they are. Fast, simple, default choice for hidden layers.
- **Sigmoid** (`torch.sigmoid(z)`): $\sigma(z) = \frac{1}{1 + e^{-z}}$. Squashes any number into the range $(0, 1)$, used for yes/no binary probabilities (for example, "is someone at the door?").
- **Softmax** (`nn.Softmax(dim=-1)`): $\text{Softmax}(z_i) = \frac{e^{z_i}}{\sum_j e^{z_j}}$. Turns a list of raw scores (logits) into probabilities that are all positive and add up to `1.0`, used for multi-class classification (for example, "open / closed / knocking / voice").

**Say it on camera:**
> "Without an activation function, a 100-layer neural network is mathematically identical to a single straight-line equation. An activation like ReLU simply zeroes out negative values, which bends the math enough for the network to learn complex shapes and decisions."

---

## 3. Loss

**What it literally is:**
The loss is a **single scalar number** that measures how wrong the model's prediction $\hat{y}$ is compared to the true answer $y$.
- High loss = bad prediction.
- Zero loss = exact match.
- Training is an optimization problem: **make the loss number as small as possible.**

**The two standard loss functions in PyTorch:**
- **Regression (predicting a continuous number):** Mean Squared Error (`nn.MSELoss()`).
  $$L = \frac{1}{N}\sum_{i=1}^{N}(\hat{y}_i - y_i)^2$$
  It takes each error, squares it (so negative and positive errors don't cancel out, and big mistakes hurt much more), and averages them.
- **Classification (picking a category):** Cross-Entropy Loss (`nn.CrossEntropyLoss()`).
  $$L = -\log(p_{\text{correct}})$$
  If the model assigns probability `0.99` to the right class, $-\log(0.99) \approx 0.01$ (tiny penalty). If it assigns `0.01` to the right class, $-\log(0.01) \approx 4.61$ (huge penalty). Note: in PyTorch, `nn.CrossEntropyLoss()` expects raw logits (before Softmax) because it applies log-softmax internally for numerical stability.

**Say it on camera:**
> "Loss is the model's scorecard—one single number telling you how wrong its guess was. The entire point of training is to drive that number down."

---

## 4. Backpropagation (and Gradient Descent)

**What it literally is:**
Backpropagation is the **chain rule from calculus** run backward from the loss to every single weight in the network.

For each weight $w$, backpropagation computes one number: its **gradient**, $\frac{\partial L}{\partial w}$.
- The **sign** of the gradient tells you which direction increases the loss.
- The **magnitude** tells you how sensitive the loss is to that weight.

Once you have the gradient, the optimizer updates every weight in the **opposite** direction of the gradient (downhill on the loss curve):
$$w_{\text{new}} = w_{\text{old}} - \eta \cdot \frac{\partial L}{\partial w}$$

- $\eta$ (**learning rate**, e.g. `1e-3`): step size. Too big and the weights overshoot and bounce around; too small and training crawls.
- **Adam / AdamW** (`torch.optim.AdamW`): the standard PyTorch optimizer—still gradient descent, just with adaptive per-weight step sizes and momentum so it converges faster than plain SGD.

**The 3 mandatory PyTorch lines:**
1. `optimizer.zero_grad()` — clears old gradients from the previous step (PyTorch adds/accumulates gradients by default).
2. `loss.backward()` — runs backpropagation and fills `param.grad` for every weight.
3. `optimizer.step()` — updates every weight using `param.grad` and the learning rate.

**Say it on camera:**
> "Backpropagation is just the chain rule from calculus running backward from the error. For every weight in the model, it calculates one slope—the gradient—telling us whether nudging that weight up or down makes the error smaller. Then the optimizer takes a small step downhill."

---

## 5. Epochs (vs. Batches and Steps)

**What they literally are:**
Suppose you have **1,000 training examples** and a **batch size of 50**:
- **1 sample:** one training example (input + true label).
- **1 batch:** 50 samples processed together in parallel on the CPU/GPU.
- **1 step (iteration):** one forward pass + one `loss.backward()` + one `optimizer.step()` on a single batch. With 1,000 samples and batch size 50, there are **20 steps per epoch**.
- **1 epoch:** **one complete pass** through all 1,000 training examples (all 20 batches).

**Why you need multiple epochs:**
One pass only gives each weight a handful of small nudges (controlled by the learning rate). Running multiple epochs lets the weights gradually settle into low-loss values. You shuffle the dataset each epoch (`DataLoader(..., shuffle=True)`) so the model doesn't learn the order of the examples.

**Say it on camera:**
> "An epoch is one full pass through the entire training dataset. We split each epoch into smaller batches so the GPU can process them efficiently, and we repeat for multiple epochs because each update only nudges the weights a little bit at a time."

---

## 6. Overfitting

**What it literally is:**
Overfitting happens when a model achieves very low loss on the **training data** by memorizing specific examples and background noise, but performs poorly on **new, unseen data** (your validation or test set).

**How to spot it immediately:**
Track two curves every epoch:
- **Training loss** goes down, **validation loss** goes down → the model is genuinely learning patterns (**generalizing**).
- **Training loss** keeps going down, **validation loss** flattens out or starts going **up** → the model is **overfitting**.

**Literal fixes in PyTorch:**
1. **More or more varied data** (and data augmentation)—harder to memorize when examples vary.
2. **Smaller model**—fewer weights means less capacity to memorize noise.
3. **Dropout** (`nn.Dropout(p=0.2)`)—randomly zeroes out a fraction of neuron outputs during training so the network cannot rely on any single memorized path. (Turned off automatically during `model.eval()`.)
4. **Weight decay / L2 regularization** (`AdamW(..., weight_decay=1e-2)`)—adds a penalty proportional to $w^2$, keeping weights small and smooth instead of extreme.
5. **Early stopping**—save the checkpoint with the lowest validation loss and stop training when validation loss stops improving.

**Say it on camera:**
> "Overfitting is memorizing the practice test instead of learning the subject. You spot it the moment training loss keeps dropping while validation loss starts climbing back up."

---

## How All 6 Pieces Fit in One PyTorch Loop

```python
for epoch in range(num_epochs):                 # 5. EPOCH: full pass over dataset
    model.train()
    for x, y in train_loader:                   # 5. BATCH: chunk of examples
        optimizer.zero_grad()                   # 4. Clear old gradients
        preds = model(x)                        # 1. WEIGHTS (Wx+b) + 2. ACTIVATIONS
        loss = criterion(preds, y)              # 3. LOSS: single error score
        loss.backward()                         # 4. BACKPROP: compute dL/dw for every weight
        optimizer.step()                        # 4. UPDATE: nudge weights downhill

    # 6. OVERFITTING CHECK: measure loss on unseen validation data
    model.eval()
    with torch.no_grad():
        val_loss = sum(criterion(model(vx), vy).item() for vx, vy in val_loader) / len(val_loader)
```

---

## Quick On-Camera Flow (30-Second Summary)

1. **Weights** multiply the inputs to make a guess.
2. **Activations** bend the math so the network can learn non-linear patterns.
3. **Loss** scores how wrong that guess is in one number.
4. **Backpropagation** uses the chain rule to find how each weight contributed to that error, and the optimizer nudges every weight downhill.
5. **Epochs** repeat that process across the full dataset until the weights settle.
6. **Overfitting** is the guardrail—watching unseen validation data to make sure the model actually learned the pattern instead of memorizing the training set.
