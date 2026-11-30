"""
ex18 - First 4-class classifier on REAL bearing data (CWRU)
Pipeline: 4 recordings -> windows -> 10 features per window -> 5-fold CV
Models: Logistic Regression (with scaling) and Random Forest
"""
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.stats import kurtosis, skew
from sklearn.model_selection import StratifiedKFold, cross_val_score, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix

DATA = Path(__file__).resolve().parent.parent / "data" / "cwru"
FILES = {"Normal": "97.mat", "Inner": "105.mat", "Ball": "118.mat", "Outer": "130.mat"}
FS = 12_000            # verified in ex17
WIN = 2048             # samples per window = 0.17 s (about 18 outer-race impacts)
SECONDS = 10           # use the first 10 s of every file -> equal class sizes
BANDS = [(0, 1000), (1000, 2000), (2000, 3000), (3000, 4000), (4000, 6000)]  # Hz


def features(w: np.ndarray) -> list:
    w = w - w.mean()
    rms = np.sqrt(np.mean(w**2))
    peak = np.max(np.abs(w))
    spec = np.abs(np.fft.rfft(w * np.hanning(len(w)))) ** 2
    f = np.fft.rfftfreq(len(w), 1 / FS)
    total = spec.sum()
    band_share = [spec[(f >= lo) & (f < hi)].sum() / total for lo, hi in BANDS]
    return [rms, peak, peak / rms, kurtosis(w), skew(w)] + band_share


NAMES = ["rms", "peak", "crest", "kurtosis", "skew"] + [f"band_{lo//1000}-{hi//1000}k" for lo, hi in BANDS]

X, y = [], []
for label, (cls, fname) in enumerate(FILES.items()):
    mat = loadmat(DATA / fname)
    sig = mat[[k for k in mat if k.endswith("_DE_time")][0]].ravel()[: SECONDS * FS]
    n_win = len(sig) // WIN                      # non-overlapping windows
    for i in range(n_win):
        X.append(features(sig[i * WIN:(i + 1) * WIN]))
        y.append(label)
    print(f"{cls:7s} {n_win} windows")
X, y = np.array(X), np.array(y)
print("Dataset:", X.shape, "\n")

# Average feature value per class: a first look before any model
print(f"{'feature':12s}" + "".join(f"{c:>10s}" for c in FILES))
for j, name in enumerate(NAMES):
    print(f"{name:12s}" + "".join(f"{X[y == k, j].mean():10.3f}" for k in range(len(FILES))))
print()

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
models = {
    "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=0),
}
for name, model in models.items():
    scores = cross_val_score(model, X, y, cv=cv)
    pred = cross_val_predict(model, X, y, cv=cv)
    print(f"{name}: {scores.mean():.3f} +/- {scores.std():.3f}")
    print("confusion matrix (rows = true, cols = predicted):", list(FILES))
    print(confusion_matrix(y, pred), "\n")