# FloraCure v2.1 — Production Model Documentation

## 1. Model Overview & Checkpoint Identification
- **Architecture:** MobileNetV3-Small (Howard et al., 2019)
- **Task:** 40-Class Indian Medicinal Herb Identification
- **Input Modality:** 3-channel RGB digital images ($224 \times 224$ pixels)
- **Primary Checkpoint File:** `best_model.pt`
- **SHA-256 Checksum:** `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`
- **Trained Parameters Size:** 6,379,191 bytes (~6.08 MB)
- **Source Training Dataset:** Mendeley DIMPSAR (Whole Plant Dataset, 5,945 original images)
- **License:** CC BY 4.0

---

## 2. Neural Network Architecture Specification

The base model is a MobileNetV3-Small convolutional network configured with depthwise separable convolutions, squeeze-and-excitation attention blocks, and hard-swish activation functions.

### Detailed Layer Topology
```
(features): Sequential(
  (0): Conv2dNormActivation(3 -> 16, kernel_size=3, stride=2, padding=1, Hardswish)
  (1): InvertedResidual(16 -> 16, kernel_size=3, stride=2, expansion=16, ReLU, SE-block)
  (2): InvertedResidual(16 -> 24, kernel_size=3, stride=2, expansion=72, ReLU)
  (3): InvertedResidual(24 -> 24, kernel_size=3, stride=1, expansion=88, ReLU)
  (4): InvertedResidual(24 -> 40, kernel_size=5, stride=2, expansion=96, Hardswish, SE-block)
  (5): InvertedResidual(40 -> 40, kernel_size=5, stride=1, expansion=240, Hardswish, SE-block)
  (6): InvertedResidual(40 -> 40, kernel_size=5, stride=1, expansion=240, Hardswish, SE-block)
  (7): InvertedResidual(40 -> 48, kernel_size=5, stride=1, expansion=120, Hardswish, SE-block)
  (8): InvertedResidual(48 -> 48, kernel_size=5, stride=1, expansion=144, Hardswish, SE-block)
  (9): InvertedResidual(48 -> 96, kernel_size=5, stride=2, expansion=288, Hardswish, SE-block)
  (10): InvertedResidual(96 -> 96, kernel_size=5, stride=1, expansion=576, Hardswish, SE-block)
  (11): InvertedResidual(96 -> 96, kernel_size=5, stride=1, expansion=576, Hardswish, SE-block)
  (12): Conv2dNormActivation(96 -> 576, kernel_size=1, Hardswish)
)
(avgpool): AdaptiveAvgPool2d(output_size=1)
(classifier): Sequential(
  (0): Linear(in_features=576, out_features=1024, bias=True)
  (1): Hardswish()
  (2): Dropout(p=0.2, inplace=True)
  (3): Linear(in_features=1024, out_features=40, bias=True)
)
```

---

## 3. Preprocessing & Tensor Pipeline

To ensure that inference outputs match evaluation behavior, image preprocessing must strictly adhere to the training configuration:

```python
class LetterboxResize:
    """Aspect-preserving resize with centered neutral padding."""
    def __call__(self, image: Image.Image) -> Image.Image:
        if image.mode != "RGB":
            image = image.convert("RGB")
        return ImageOps.pad(
            image,
            (224, 224),
            method=Image.Resampling.BILINEAR,
            color=(124, 116, 104), # Neutral boundary fill
            centering=(0.5, 0.5),
        )

transform = transforms.Compose([
    LetterboxResize(),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
    ),
])
```

---

## 4. Empirical Evaluation Metrics (Epoch 20)

Recorded from the preserved validation audit on the 886-image validation split:
- **Macro F1 Score:** $76.70\%$
- **Top-1 Validation Accuracy:** $76.98\%$
- **Macro Precision:** $79.39\%$
- **Macro Recall:** $76.96\%$
- **Cross-Entropy Loss:** $0.8255$

### Representative Class Performance
| Class Index | Botanical Common Name | Support (N) | Precision | Recall | F1-Score |
|:-----------:|:----------------------|:-----------:|:---------:|:------:|:--------:|
| 5 | Ashwagandha | 21 | 1.000 | 1.000 | 1.000 |
| 4 | Ashoka | 22 | 0.957 | 1.000 | 0.978 |
| 27 | Mint | 23 | 0.885 | 1.000 | 0.939 |
| 18 | Geranium | 22 | 0.875 | 0.955 | 0.913 |
| 22 | Insulin Plant | 21 | 0.905 | 0.905 | 0.905 |
| 33 | Pepper | 21 | 0.947 | 0.857 | 0.900 |
| 35 | Raktachandini | 22 | 0.808 | 0.955 | 0.875 |
| 30 | Nithyapushpa | 22 | 0.900 | 0.818 | 0.857 |
| 21 | Honge | 22 | 1.000 | 0.727 | 0.842 |
| 37 | Sapota | 22 | 0.850 | 0.773 | 0.810 |
| 20 | Hibiscus | 25 | 0.778 | 0.840 | 0.808 |
| 28 | Nagadali | 22 | 0.677 | 0.955 | 0.792 |
| 39 | Wood Sorrel | 22 | 0.690 | 0.909 | 0.784 |
| 14 | Doddapatre | 22 | 0.786 | 0.733 | 0.759 |
| 23 | Jasmine | 28 | 0.944 | 0.607 | 0.739 |
| 25 | Lemongrass | 21 | 1.000 | 0.571 | 0.727 |
| 24 | Lemon | 22 | 0.923 | 0.545 | 0.686 |
| 38 | Tulsi | 22 | 0.581 | 0.818 | 0.679 |
| 29 | Neem | 22 | 0.857 | 0.545 | 0.667 |
| 36 | Rose | 25 | 0.867 | 0.520 | 0.650 |
| 32 | Papaya | 22 | 0.514 | 0.864 | 0.644 |
| 31 | Nooni | 20 | 0.833 | 0.500 | 0.625 |
| 34 | Pomegranate | 21 | 0.560 | 0.667 | 0.609 |
| 26 | Mango | 22 | 0.688 | 0.500 | 0.579 |
| 19 | Henna | 22 | 0.480 | 0.545 | 0.511 |

---

## 5. Inference Service Constraints & Contract
- **Service Pattern:** Loaded as an in-memory singleton service (`PlantInferenceService`) on FastAPI application boot.
- **Device Support:** Auto-detection prioritizing Apple Silicon `mps` if available, gracefully falling back to standard `cpu`.
- **Top-K Ranking:** Configurable ranking (default `top_k=3`), returning class ID, human-readable common name, dataset key, and softmax probability score.
- **Fail-Safe Integrity:** Cryptographic check verifying checkpoint SHA-256 before inference activation.
