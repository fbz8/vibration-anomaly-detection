# Machine Learning Exercises (scikit-learn)

Supervised fault classification on simulated motor vibration, built step by step before moving to real bearing data. All three scripts use the same dataset, so results are directly comparable.

**Dataset (simulated):** 200 one-second signals at 1 kHz, 100 healthy and 100 faulty.
- Healthy: 50 Hz rotation (amplitude 1.0) + Gaussian noise (std 0.5)
- Faulty: the same, plus a weak 120 Hz fault tone (amplitude 0.3)

**Features per signal:** RMS, peak, kurtosis and FFT band energy at 100–150 Hz (Hann window).

## Exercises

| File | Topic | What I found |
|---|---|---|
| `ex13_first_classifier.py` | First supervised classifier: 70/30 train/test split, logistic regression, confusion matrix | Test accuracy 95% (57/60), with 2 false alarms and 1 missed fault. The fault tone (0.3) is weaker than the noise (0.5) overall, but the FFT band holds all of the fault's energy and only about 10% of the noise, so inside the band the fault dominates. Detection limit: fault amplitude 0.5 → 100%, 0.05 → 57% (chance level). |
| `ex14_cross_validation.py` | How reliable is one accuracy number? 10 random splits vs 5-fold cross-validation | The same model on the same data scored anywhere from 90.0% to 98.3% depending only on the split (1 to 6 mistakes in 60). 5-fold CV gives **93.5% ± 2.5%**, so the 95% from ex13 was a lucky split. |
| `ex15_overfitting.py` | Train vs test score for four models (5-fold CV) | See table below. The unlimited decision tree memorized the training data (100%) but scored 90.5% on test. The simplest model won because the fault rule is simple (one threshold on band energy). |

### ex15 results (5-fold cross-validation)

| Model | Train | Test | Gap |
|---|---|---|---|
| Logistic Regression | 0.932 | **0.935 ± 0.025** | −0.003 |
| Decision Tree (no limit) | 1.000 | 0.905 ± 0.056 | 0.095 |
| Decision Tree (max_depth = 2) | 0.953 | 0.905 ± 0.040 | 0.047 |
| Random Forest (100 trees) | 1.000 | 0.925 ± 0.035 | 0.075 |

## Key takeaways

1. **Good features matter more than a clever model.** The FFT band feature (from the `dsp/` exercises) is what makes a weak fault detectable.
2. **Never trust a single train/test split on small data.** Report cross-validated results as mean ± std.
3. **A perfect training score is a warning sign.** A large train–test gap means the model memorized noise. Limiting depth (regularization) or averaging many trees (Random Forest) reduces it.
4. **Start with the simplest model** and add complexity only when cross-validation shows it helps.

## Run it

```
pip install numpy scipy scikit-learn
python ml/ex13_first_classifier.py
python ml/ex14_cross_validation.py
python ml/ex15_overfitting.py
```

---

# Part 2: Real bearing data (CWRU)

Same workflow on real accelerometer data from the [Case Western Reserve University Bearing Data Center](https://engineering.case.edu/bearingdatacenter): a 2 hp motor with bearings that have a 0.007 in (0.18 mm) fault on the inner race, a ball or the outer race, plus a healthy (normal) bearing. Drive-end accelerometer, 12 kHz.

| Class | 0 hp (1797 rpm) | 1 hp | 2 hp | 3 hp (1730 rpm) |
|---|---|---|---|---|
| Normal | 97 | 98 | 99 | 100 |
| Inner race | 105 | 106 | 107 | 108 |
| Ball | 118 | 119 | 120 | 121 |
| Outer race (6 o'clock) | 130 | 131 | 132 | 133 |

Download the `.mat` files from the official site into `data/cwru/` (they are not stored in this repository).

## Exercises

| File | Topic | What I found |
|---|---|---|
| `ex16_cwru_first_look.py` | Time signals and spectra of the four conditions (0 hp) | The outer-race fault gives the strongest, most regular impacts (RMS 0.670 g, peak 3.63 g, about 11 bursts per 0.1 s). Inner race is next (RMS 0.292 g), ball is the weakest fault (0.139 g), normal is quietest (0.074 g). Every fault excites a 2.5–4 kHz band (housing resonance) that the normal bearing does not. |
| `ex17_check_sampling_rate.py` | Is 12 kHz correct for every file? Check the shaft-speed peak (1x = RPM/60 ≈ 30 Hz) | A peak sits at 30 Hz in all four files and nothing appears at 7.5 Hz, so 12 kHz is correct; the normal file is simply a longer recording (20 s). The "strongest peak" shortcut failed (it picked 40 Hz and 60 Hz), so the plot was the real evidence. The outer-race file shows a peak at ≈107 Hz, the outer-race defect frequency (BPFO), matching the burst rate seen in ex16. |
| `ex18_cwru_classifier.py` | 4-class classifier: 2048-sample windows, 10 features (RMS, peak, crest factor, kurtosis, skew, energy share in five frequency bands), 5-fold CV | Logistic regression and random forest both reach 100%. The classes barely overlap (normal's energy sits at 1–2 kHz, faults at 3–4 kHz). Because each class comes from a single recording, this score alone is not trustworthy. |
| `ex19_cross_load.py` | Honest test: train on 0 hp, test on unseen recordings at 1, 2 and 3 hp | See table below. |

### ex19 results: trained on 0 hp, tested on other loads

| Model | 1 hp | 2 hp | 3 hp |
|---|---|---|---|
| Logistic Regression (scaled) | 1.000 | 1.000 | **0.780** |
| Random Forest (200 trees) | 1.000 | 1.000 | **1.000** |

At 3 hp, logistic regression labelled 49 of 58 inner-race windows as ball faults: under heavier load the inner-race energy shifts toward the 3–4 kHz band where ball faults sit, and a single linear boundary no longer separates them. Random forest, which combines many feature thresholds, stayed at 100%.

**Limitation:** each fault class uses the same damaged bearing at all four loads, so this shows generalization across load and speed, not across different bearings.

## Key takeaways (Part 2)

1. **Look at the raw signals before any model.** The plots showed which faults are easy (outer race) and which are hard (ball).
2. **Verify the data with physics.** The shaft-speed peak confirmed the sampling rate, and the 107 Hz peak matched the outer-race defect frequency.
3. **100% on windows from one recording proves little.** Test on recordings the model has never seen.
4. **On real data the more flexible model won**, the opposite of the simulated case in ex15, because the real class boundaries are not a single line.

## Run it (Part 2)

```
python ml/ex16_cwru_first_look.py
python ml/ex17_check_sampling_rate.py
python ml/ex18_cwru_classifier.py
python ml/ex19_cross_load.py
```