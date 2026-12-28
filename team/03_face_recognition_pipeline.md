# Door Jarvis — Local, Privacy-First Face Recognition Pipeline

## 1. Design Goals & Privacy-First Architecture
Door Jarvis only needs to answer one binary, open-set question: **"Is the person walking through the bedroom door Jerimiah, or someone else (dad, sister, guest)?"**

To keep the system fast, reliable, and completely private:
- **100% on-device inference:** Run face detection and embedding extraction locally (laptop/desktop GPU, Jetson, or Raspberry Pi 5). Never send frames or embeddings to external APIs.
- **No continuous recording:** Trigger camera capture only when the door sensor (reed switch / PIR / ultrasonic) fires, then process frames **in RAM only** for a short 3–5 second window.
- **Store embeddings, not photos:** After enrollment, save only L2-normalized 512-D float32 embedding vectors (`jerimiah_embeddings.pt`). Delete or move raw enrollment photos to an encrypted offline backup.
- **Open-set rejection by default:** Treat everyone who does not clearly match Jerimiah's embedding bank as `UNKNOWN` and silently ignore them—no logging or storing images of his dad or sister.

---

## 2. Dataset Capture Protocol (30–50 Photos)
A well-varied 30–50 photo set beats 500 identical selfies. Capture frames using the **exact same camera and doorway mounting angle** Door Jarvis will use in production.

### Enrollment Set for Jerimiah (35–50 photos)
Split captures across realistic daily conditions:
1. **Daylight / bright room (10–12 photos):** Straight on, slight left/right turn (~15°–30°), slight chin up/down, neutral and smiling.
2. **Dim / evening bedroom lighting (12–15 photos):** Overhead lamp only, monitor glow only, hallway light behind you (backlit silhouette), and dim dusk lighting.
3. **Motion & distance variation (8–10 photos):** Standing at the threshold (close), stepping into the room (mid), and looking slightly down at your phone.
4. **Appearance variation (5–10 photos):** Messy/morning hair, hoodie/hat if you wear them indoors, glasses on/off (if applicable).

### Optional Calibration Set (for Threshold Testing Only)
- Because close relatives (dad and sister) share facial structure, they are the hardest false-positive cases.
- With their consent, run a live 10-second doorway walk-through test (computing similarity scores in RAM without saving their photos) to record their **maximum similarity score** against Jerimiah's embeddings. This lets you set a threshold safely above family false positives.

---

## 3. PyTorch Embedding Approach (Why Embeddings Beat Training a Classifier)
**Do not train a classification CNN from scratch** on 30–50 photos. A standard softmax classifier overfits immediately and produces overconfident false positives on unseen faces (open-set problem).

Instead, use **pretrained metric-learning face embeddings** in PyTorch:
- **Recommended backbone (CPU/GPU friendly):** `facenet-pytorch` (`MTCNN` for detection/alignment + `InceptionResnetV1(pretrained='vggface2')` outputting 512-D embeddings), or **InsightFace** (`buffalo_sc` / `MobileFaceNet` ArcFace ONNX) if running on a Raspberry Pi 5 without a GPU.
- **Multi-prototype matching (better than a single average):**
  - Instead of averaging all 40 photos into one blurred centroid, keep either:
    - All 35–50 L2-normalized embeddings (fast: a `50 × 512` matrix multiply takes `< 0.1 ms`), or
    - 4–6 cluster centroids (e.g., bright-front, dim-front, backlit, side-angle) via K-Means.
  - At inference time, compute the cosine similarity between the live face embedding $e$ and Jerimiah's bank $B$, and take the **mean of the top-3 similarities** (more robust to a single outlier photo than `max`, and much better across lighting modes than a single centroid).

### Minimal PyTorch Enrollment & Inference Skeleton
```python
import cv2
import torch
import torch.nn.functional as F
from facenet_pytorch import MTCNN, InceptionResnetV1
from PIL import Image

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
mtcnn = MTCNN(image_size=160, margin=20, min_face_size=40, keep_all=False, device=device)
resnet = InceptionResnetV1(pretrained="vggface2").eval().to(device)

def preprocess_low_light(bgr_frame):
    """CLAHE on luminance channel to normalize dim/backlit bedroom frames."""
    lab = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    merged = cv2.merge((l_eq, a, b))
    return cv2.cvtColor(merged, cv2.COLOR_LAB2RGB)

def is_sharp(bgr_frame, min_var=60.0):
    """Reject motion-blurred doorway frames before running inference."""
    gray = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var() >= min_var

@torch.no_grad()
def extract_embedding(bgr_frame):
    if not is_sharp(bgr_frame):
        return None
    rgb = preprocess_low_light(bgr_frame)
    face_tensor = mtcnn(Image.fromarray(rgb))
    if face_tensor is None:
        return None
    emb = resnet(face_tensor.unsqueeze(0).to(device))
    return F.normalize(emb, p=2, dim=1).squeeze(0)  # 512-D unit vector

def score_against_bank(live_emb, bank_embs, top_k=3):
    # bank_embs: [N, 512] L2-normalized tensor loaded from jerimiah_embeddings.pt
    sims = torch.matmul(bank_embs, live_emb)  # cosine similarity in [-1, 1]
    k = min(top_k, sims.numel())
    return sims.topk(k).values.mean().item()
```

### When (and Only When) to Fine-Tune
- If pretrained `InceptionResnetV1` already separates Jerimiah's holdout photos from dad/sister by a margin of `>= 0.15` cosine similarity, **do not fine-tune**—freezing the backbone preserves generalization.
- Only add a lightweight **calibrated linear/cosine adapter** (or triplet-loss fine-tuning of the final linear projection layer with a tiny learning rate `1e-4`) if dim-light scores overlap with family scores after lighting improvements.

---

## 4. Handling Dim Bedroom Lighting & Doorway Conditions
Bedroom doorways are notorious for **backlighting** (bright hallway behind a dark face) and **motion blur** (walking past the frame in 1–2 seconds).

### Hardware Fixes (Highest ROI)
1. **Low-light camera sensor:** Prefer a Sony STARVIS USB webcam or Raspberry Pi Camera Module 3 (wide/standard, good HDR) over a cheap 720p webcam.
2. **Subtle fill light:** A small warm LED strip or nightlight near the camera side of the doorway eliminates silhouette backlighting without blinding anyone at night.
3. **Camera placement:** Mount slightly below eye level or at chest-to-eye height angled toward the door gap (~1–1.5 m away) so overhead hallway lights don't cast deep brow shadows.
4. **Optional IR mode:** If running in near-total darkness, use a NoIR camera + 850nm/940nm IR illuminator and include **10–15 IR photos** in Jerimiah's enrollment bank (IR faces look slightly different from RGB).

### Software Fixes
1. **Luminance CLAHE + adaptive gamma:** Apply CLAHE on the LAB `L` channel (shown above). If mean frame brightness `< 55/255`, apply gentle gamma brightening ($\gamma \approx 0.65$) before detection.
2. **Blur & face-size gating:** Skip frames where Laplacian variance `< 60` or detected face bounding box `< 50×50 px` (too far/blurry to distinguish relatives reliably).
3. **Face alignment:** Always use `MTCNN` (or `RetinaFace`) 5-point alignment rather than raw Haar-cascade crops—alignment alone boosts low-light cosine similarity substantially.
4. **Multi-frame temporal voting:** On a door-open event, sample at ~5–8 FPS for up to 3 seconds and require **at least 2 of 3 consecutive valid face frames** to exceed the match threshold before triggering Jarvis.

---

## 5. Confidence Thresholds & Calibration

Use **cosine similarity** (range `-1.0` to `1.0`) with the `top_k=3` mean score against Jerimiah's embedding bank.

### Starting Threshold Bands (`facenet-pytorch` VGGFace2)
| Top-3 Mean Cosine Score | Decision | Action |
| :--- | :--- | :--- |
| **`>= 0.78`** | **Confirmed Jerimiah** | Count as positive vote (trigger Jarvis once 2/3 frames pass) |
| **`0.68 – 0.77`** | **Uncertain (dim/angle)** | Do not trigger yet; wait for next sharper/closer frame in window |
| **`< 0.68`** | **Unknown / Family** | Silently ignore (zero greeting, zero saved frame) |

*(Note: If using InsightFace `ArcFace` / `MobileFaceNet` instead of `facenet-pytorch`, raw cosine distributions sit lower—start with **`>= 0.55` confirm**, `0.42 – 0.54` uncertain, `< 0.42` ignore.)*

### How to Calibrate Specifically Against Dad & Sister
1. Hold out **10 of Jerimiah's dim/normal photos** (not in the bank) and log their `top_k=3` scores → record the lowest valid score ($S_{\text{min, Jerimiah}}$).
2. During a live doorway test with dad and sister (no photos saved), log their highest `top_k=3` scores → record ($S_{\text{max, family}}$).
3. Set your production threshold at:
   $$\tau = \max\left(S_{\text{max, family}} + 0.08,\; \frac{S_{\text{min, Jerimiah}} + S_{\text{max, family}}}{2}\right)$$
   - Always bias toward **0% False Accept Rate (FAR)** so Door Jarvis never mistakenly greets dad or sister. Missing an occasional sleepy/hoodie entry (false reject) is harmless; false greetings get annoying fast.
4. **Cooldown & state hygiene:** Add a 15–30 second cooldown after a confirmed greeting (or gate on door-closed → door-opened transitions) so Jarvis doesn't double-trigger if Jerimiah lingers in the doorway.
