"""
ex17 - Verify the sampling rate with physics (shaft speed)
The shaft turns at RPM/60 per second; every rotating machine vibrates at that
frequency ("1x"). With the correct sampling rate the peak appears at RPM/60.
If the assumed rate is wrong by a factor k, it appears at (RPM/60)/k.
"""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.io import loadmat

DATA = Path(__file__).resolve().parent.parent / "data" / "cwru"
FILES = {"Normal": "97.mat", "Inner race": "105.mat", "Ball": "118.mat", "Outer race": "130.mat"}
FS_ASSUMED = 12_000

fig, axes = plt.subplots(len(FILES), 1, figsize=(10, 9), sharex=True)
for ax, (label, fname) in zip(axes, FILES.items()):
    mat = loadmat(DATA / fname)
    x = mat[[k for k in mat if k.endswith("_DE_time")][0]].ravel()
    rpm = float(np.ravel(mat[[k for k in mat if k.endswith("RPM")][0]])[0])
    shaft_hz = rpm / 60

    seg = x[: 10 * FS_ASSUMED]                     # first 10 s (if 12 kHz)
    seg = seg - seg.mean()
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) / len(seg)
    f = np.fft.rfftfreq(len(seg), 1 / FS_ASSUMED)

    band = (f >= 3) & (f <= 60)                    # search 3-60 Hz for the 1x peak
    f_peak = f[band][np.argmax(spec[band])]

    print(f"{label:11s} RPM={rpm:.0f} -> expected 1x = {shaft_hz:.2f} Hz | "
          f"strongest peak 3-60 Hz (assuming 12 kHz) = {f_peak:.2f} Hz | ratio = {shaft_hz / f_peak:.2f}")

    ax.plot(f, spec, lw=0.8)
    ax.axvline(shaft_hz, color="r", ls="--", lw=1, label=f"expected 1x = {shaft_hz:.1f} Hz")
    ax.set_xlim(0, 200)
    ax.set_ylim(0, spec[(f > 3) & (f < 200)].max() * 1.2)
    ax.set_title(f"{label}: low-frequency spectrum (assuming 12 kHz)")
    ax.legend(loc="upper right")

axes[-1].set_xlabel("frequency [Hz]")
fig.tight_layout()
out = Path(__file__).resolve().parent / "cwru_sampling_check.png"
fig.savefig(out, dpi=120)
print("saved", out)
plt.show()
