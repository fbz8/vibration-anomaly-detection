"""
ex19 - The honest test: train on one load, test on OTHER recordings
Train on 0 hp (1797 rpm). Test on 1, 2 and 3 hp (1772, 1750, 1730 rpm).
"""
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.stats import kurtosis, skew
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix

DATA = Path(__file__).resolve().parent.parent / "data" / "cwru"
CLASSES = ["Normal", "Inner", "Ball", "Outer"]
# file number for each class at load 0, 1, 2, 3 hp
FILES = {
    "Normal": [97, 98, 99, 100],
    "Inner":  [105, 106, 107, 108],
    "Ball":   [118, 119, 120, 121],
    "Outer":  [130, 131, 132, 133],
}
FS, WIN, SECONDS = 12_000, 2048, 10
BANDS = [(0, 1000), (1000, 2000), (2000, 3000), (3000, 4000), (4000, 6000)]


def features(w: np.ndarray) -> list:
    w = w - w.mean()
    rms = np.sqrt(np.mean(w**2))
    peak = np.max(np.abs(w))
    spec = np.abs(np.fft.rfft(w * np.hanning(len(w)))) ** 2
    f = np.fft.rfftfreq(len(w), 1 / FS)
    total = spec.sum()
    band_share = [spec[(f >= lo) & (f < hi)].sum() / total for lo, hi in BANDS]
    return [rms, peak, peak / rms, kurtosis(w), skew(w)] + band_share


def load_set(load: int):
    """All windows of the 4 classes recorded at one motor load."""
    X, y = [], []
    for label, cls in enumerate(CLASSES):
        mat = loadmat(DATA / f"{FILES[cls][load]}.mat")
        sig = mat[[k for k in mat if k.endswith("_DE_time")][0]].ravel()[: SECONDS * FS]
        for i in range(len(sig) // WIN):
            X.append(features(sig[i * WIN:(i + 1) * WIN]))
            y.append(label)
    return np.array(X), np.array(y)


X_train, y_train = load_set(0)
print("Train: load 0 hp,", X_train.shape[0], "windows\n")

models = {
    "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=0),
}
for name, model in models.items():
    model.fit(X_train, y_train)
    print(f"=== {name} (trained on 0 hp) ===")
    for load in (1, 2, 3):
        X_test, y_test = load_set(load)
        pred = model.predict(X_test)
        print(f"  test on {load} hp: accuracy = {accuracy_score(y_test, pred):.3f}")
        print("  confusion matrix (rows = true, cols = predicted):", CLASSES)
        print("  " + str(confusion_matrix(y_test, pred, labels=range(4))).replace("\n", "\n  "))
    print()