# Industrial Automation & Predictive Maintenance Portfolio

Learning-by-building repository: signal processing, control, PLC programming and machine learning, all aimed at one goal, **detecting machine faults early and acting on them in an industrial control system.**

```
 sensor ──► DSP features ──► ML fault detection ──► PLC / HMI alarm
 (dsp/)      (detect_v2.py)    (ml/, detect.py)       (plc/)
                     control loops: control/
```

## Repository structure

| Folder | What it contains | Tools |
|---|---|---|
| [root](#vibration-anomaly-detection-simulated-sensor-data) | Vibration anomaly detection: FFT features, One-Class SVM, 3-of-5 alarm rule | Python, scikit-learn |
| [`dsp/`](dsp/README.md) | 6 signal-processing exercises: FFT windows, aliasing, FIR filters, spectrogram | MATLAB |
| [`control/`](control/README.md) | 6 control exercises: first/second-order systems, P, PI, PID with disturbance and sensor noise | MATLAB, Simulink |
| [`plc/conveyor_station/`](plc/conveyor_station/README.md) | Conveyor station in ladder logic: start warning, box counter, jam alarm, HMI | CODESYS (IEC 61131-3) |
| [`plc/opcua/`](plc/opcua/README.md) | Encrypted OPC UA client that reads the running PLC, logs to CSV and plots a machine cycle | Python (asyncua), OPC UA |
| `ml/` | Supervised fault classification (in progress) | Python, scikit-learn |
| [`hardware/`](hardware/mpu6050_board/) | MPU6050 + Arduino Nano sensor board (designed, not built yet) | KiCad |

---

## Vibration Anomaly Detection (Simulated Sensor Data)

A small predictive-maintenance prototype: simulate accelerometer-style vibration data, extract signal features, and train a model on **healthy data only** to flag abnormal vibration.

> **Important:** all data in this project is **simulated** (sine wave + Gaussian noise). No physical sensor data was used yet. Planned hardware: MPU6050 + Arduino Nano, with the circuit designed in KiCad.

### Pipeline

1. `sensor_data.py` creates `normal.csv` and `abnormal.csv` (100 Hz sampling, 50,000 rows each).
   - Normal: 5 Hz sine, amplitude 1.0, noise sigma 0.3
   - Abnormal: 12 Hz sine, amplitude 3.0, noise sigma 0.8
2. `detect.py` cuts the signal into 1-second windows (50% overlap) and extracts 4 features per window: RMS, variance, peak, dominant frequency (FFT).
3. A One-Class SVM is trained on the first half of the normal windows only, then tested on unseen normal windows and on abnormal windows.

### Results

| Setting | False alarms (normal flagged) | Detection (abnormal flagged) |
|---|---|---|
| Isolation Forest, 2,000 rows | 0% | **0%** |
| One-Class SVM (scaled), 10,000 rows, gamma="scale" | ~17% | 100% |
| One-Class SVM, gamma=0.03, nu=0.02, 10,000 rows | ~8% | 100% |
| One-Class SVM, gamma=0.03, nu=0.02, 50,000 rows | ~2-4% | 100% |

#### What I learned
- **Isolation Forest failed completely (0% detection).** My best explanation: the abnormal windows lie far outside the range of the training data on every feature, so random cuts do not separate them from the extreme training points. Isolation Forest is better at finding outliers inside the data cloud than far outside it.
- **A scaled One-Class SVM fixed detection.** It measures distance from the learned "normal" region.
- **Lowering `gamma` and adding data reduced false alarms** from about 17% to about 2-4%. More data helped more than parameter tuning.

#### Detection limit (subtler faults)

Amplitude change only (frequency fixed at 5 Hz):

| Amplitude vs. normal | Detected |
|---|---|
| +5% | 6% |
| +10% | 31% |
| +15% | 76% |
| +20% | 96% |
| +30% | 100% |

Frequency change only (amplitude fixed at 1.0):

| Frequency | Detected |
|---|---|
| 5.1 Hz | 2% |
| 5.2 Hz | 1% |
| 5.5 Hz | 2% |
| 6 Hz | 3% |
| 7 Hz | 32% |

With a false alarm rate of about 2%, detection of 1-3% is indistinguishable from noise.

### Limitations
- The model reliably detects amplitude increases of roughly 20% or more, but v1 **barely detects frequency shifts** below about 2 Hz (improved in v2, see below).
- Results are on simulated data with one fault type. Real machine vibration is messier.
- Detection is per window. A real system would likely require several consecutive anomalous windows before raising an alarm.

### Hardware (planned)

Sensor board designed in KiCad: Arduino Nano + MPU6050 (GY-521) over I2C (A4 = SDA, A5 = SCL, AD0 tied to GND). The schematic passes KiCad's ERC with 0 errors. The board has not been built yet, so all results above are still from simulated data.

![Schematic](hardware/mpu6050_board/schematic.png)

### v2: Hann window + zero-padded FFT

The README's earlier hypothesis was that 1 Hz FFT resolution limited frequency sensitivity. I tested it by applying a Hann window and zero-padding each window to 1024 points (`detect_v2.py`).

| Frequency | v1 | v2 |
|---|---|---|
| 5.1 Hz | 2% | 25% |
| 5.2 Hz | 1% | 97% |
| 5.5 Hz | 2% | 100% |
| 6 Hz | 3% | 100% |
| 7 Hz | 32% | 100% |

False alarms stayed at about 3% and amplitude detection was unchanged. Frequency shifts of 0.2 Hz are now caught on simulated data. Single run, one noise level, simulated data only.

### Alarm rule: 3 of the last 5 windows

A single flagged window is not an alarm. An alarm is raised when at least 3 of the last 5 windows are flagged (windows are 1 s long with 0.5 s step, so the earliest possible alarm is at 2.0 s).

| Case | Per-window | 3-of-5 | First alarm |
|---|---|---|---|
| Healthy (false alarms) | 3% | 0% | none |
| Amplitude +30% | 100% | 100% | 2.0 s |
| Amplitude +20% | 94% | 99% | 2.0 s |
| Amplitude +15% | 70% | 78% | 2.5 s |
| Amplitude +10% | 32% | 22% | 10.0 s |
| Amplitude +5% | 5% | 1% | not detected |
| Frequency 5.2 Hz | 98% | 100% | 2.0 s |
| Frequency 5.1 Hz | 26% | 9% | 4.5 s |

The rule removed all false alarms in the healthy test stream (about 250 s) and sped up confirmation of strong faults, but it makes weak faults (per-window rate below about 60%) harder to detect. Single run on simulated data.


### Run it
```
pip install numpy pandas scikit-learn
python sensor_data.py
python detect.py
```
## Roadmap

**Done**
- [x] DSP exercises: FFT windows, aliasing, FIR filters, spectrogram (`dsp/`)
- [x] Control exercises: P, PI, PID with disturbance and sensor noise (`control/`)
- [x] Unsupervised anomaly detection on simulated vibration: One-Class SVM, Hann + zero-padded FFT, 3-of-5 alarm rule
- [x] Sensor board schematic in KiCad (MPU6050 + Arduino Nano, ERC clean)
- [x] PLC conveyor station in ladder logic with HMI, interlocks and jam alarm (`plc/conveyor_station/`)
- [x] Encrypted OPC UA client: Python reads the running PLC, logs to CSV and plots a machine cycle (`plc/opcua/`)

**In progress**
- [ ] Supervised fault classification with scikit-learn: features, cross-validation, model comparison (`ml/`)

**Planned**
-[x] Validate on a public bearing-fault dataset (CWRU): 100% across unseen motor loads with Random Forest (ml/)
- [ ] ML meets the PLC: live OPC UA data → model → fault alarm written back to the PLC/HMI
- [ ] 1D CNN on raw vibration signals (PyTorch), compared with the feature-based models
- [ ] TinyML: run the fault detector on a microcontroller (ESP32 + MPU6050)
- [ ] Siemens TIA Portal version of the conveyor station