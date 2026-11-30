"""
ex16 - First look at REAL bearing vibration (CWRU dataset)
Phase 4, Step 2 / Term project

Files (drive end, 0 hp load, ~1797 rpm), saved in data/cwru/:
  97.mat  = Normal
  105.mat = Inner race fault, 0.007 in
  118.mat = Ball fault, 0.007 in
  130.mat = Outer race fault, 0.007 in (6 o'clock)
"""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat

DATA = Path(__file__).resolve().parent.parent / "data" / "cwru"
FILES = {"Normal": "97.mat", "Inner race": "105.mat", "Ball": "118.mat", "Outer race": "130.mat"}
FS = 12_000  # assumed sampling rate [Hz] - we will CHECK this assumption

fig, axes = plt.subplots(len(FILES), 2, figsize=(12, 9))
for row, (label, fname) in enumerate(FILES.items()):
    mat = loadmat(DATA / fname)
    keys = [k for k in mat if not k.startswith("__")]
    de_key = [k for k in keys if k.endswith("_DE_time")][0]
    x = mat[de_key].ravel()

    print(f"{label:11s} {fname:8s} variables={keys}")
    print(f"{'':11s} DE key={de_key}  samples={len(x):,}  "
          f"duration if 12 kHz = {len(x) / FS:.1f} s  |  RMS={np.sqrt(np.mean(x**2)):.3f} g  peak={np.max(np.abs(x)):.3f} g\n")

    n = int(0.1 * FS)                       # 0.1 s window
    t = np.arange(n) / FS
    axes[row, 0].plot(t, x[:n], lw=0.7)
    axes[row, 0].set_title(f"{label}: time (first 0.1 s)")
    axes[row, 0].set_ylabel("accel [g]")

    seg = x[:FS]                            # 1 s for the FFT
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) / len(seg)
    f = np.fft.rfftfreq(len(seg), 1 / FS)
    axes[row, 1].plot(f, spec, lw=0.7)
    axes[row, 1].set_xlim(0, 6000)
    axes[row, 1].set_title(f"{label}: spectrum")

axes[-1, 0].set_xlabel("time [s]")
axes[-1, 1].set_xlabel("frequency [Hz]")
fig.tight_layout()
out = Path(__file__).resolve().parent / "cwru_first_look.png"
fig.savefig(out, dpi=120)
print("saved", out)
plt.show()