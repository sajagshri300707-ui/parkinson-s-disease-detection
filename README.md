# 🧬 NeuroScan AI — Parkinson's Disease Detection System

A multi-modal AI system for early Parkinson's disease detection using voice biomarkers and spiral drawing analysis.

---

## Overview

NeuroScan AI combines two independent detection modalities:

| Modality | Method | Accuracy |
|---|---|---|
| 🎙️ Voice | Praat-exact feature extraction (752 biomarkers) + XGBoost ensemble | 91.4% |
| ✍️ Drawing | HOG features on spiral/wave drawings + kinematic pen analysis | ~87% / 95% LOO |

Results are fused using weighted late fusion (Voice 60%, Drawing 40%) into a unified risk score.

---

## Project Structure

```
├── app.py                          # Main Streamlit web application
├── audio_features.py               # Praat/parselmouth voice feature extraction
├── prior_correction.py             # Bayesian prior + LOO calibration wrappers
├── train_model.py                  # Original speech model training (Praat features)
├── retrain_librosa.py              # Retrain on librosa-compatible feature subset
├── train_drawing_model.py          # Drawing model training (HOG + kinematics)
├── parkinson-s-disease-detection.ipynb   # Original HOG drawing notebook
├── Parkinsons_Detection.ipynb      # Speech model exploration notebook
├── requirements.txt
└── Improved Spiral Test.../        # Tablet dataset (kinematic .txt files + rendered images)
```

---

## Setup

```bash
pip install -r requirements.txt
```

### Download datasets

1. **Speech dataset** — `pd_speech_features (1).csv`
   - [UCI Parkinson Speech Dataset](https://archive.ics.uci.edu/ml/datasets/Parkinson+Dataset+with+replicated+acoustic+features)

2. **Drawing dataset (hand-drawn)** — for HOG image model
   - [Kaggle: Parkinson's Drawings](https://www.kaggle.com/datasets/kmader/parkinson-drawings)
   - Extract to `kaggle_drawings/` folder

3. **Drawing dataset (tablet)** — already included in repo
   - `Improved Spiral Test Using Digitized Graphics Tablet.../`

---

## Training the models

```bash
# 1. Train speech model
python retrain_librosa.py

# 2. Train drawing model (tablet kinematics + HOG)
python train_drawing_model.py
```

Both scripts save `best_model.pkl` and `drawing_model.pkl` respectively.

---

## Running the app

```bash
python -m streamlit run app.py
```

---

## How it works

### Voice Analysis
1. User uploads a WAV recording of sustained "Ahhh" phonation
2. **parselmouth** (Python Praat wrapper) extracts the exact same features as the original training dataset
3. Features include: Jitter, Shimmer, HNR, Formants, PPE, DFA, RPDE, MFCC
4. XGBoost classifier with Bayesian prior correction predicts Parkinson's risk
5. Results shown as gauge chart + waveform + mel spectrogram

### Drawing Analysis
- **Tablet `.txt` file** → 30 kinematic features (velocity, jerk, pressure, smoothness) → Random Forest with LOO isotonic calibration
- **Spiral/Wave photo** → HOG feature extraction → Random Forest (trained on real hand-drawn patient drawings)

### Fusion
Weighted late fusion: `Risk = 0.6 × Voice + 0.4 × Drawing`

---

## Key Technical Decisions

- **parselmouth instead of librosa** for voice features — the training dataset was extracted using Praat, so we use the identical algorithm at inference to avoid feature distribution mismatch
- **Bayesian prior correction** — training set has 74.6% Parkinson's (selection bias in clinical studies). We correct to 50% prior for general screening
- **LOO isotonic calibration** for drawing model — 40 samples is too small for held-out calibration sets, so Leave-One-Out OOF probabilities are used for isotonic regression

---

## ⚠️ Disclaimer

This system is for **research and educational purposes only**. It is not a substitute for professional medical diagnosis. Always consult a qualified neurologist for clinical assessment.

---

## Tech Stack

- **Frontend**: Streamlit + Plotly (interactive charts)
- **ML**: scikit-learn, XGBoost, imbalanced-learn
- **Audio**: parselmouth (Praat), librosa
- **Vision**: OpenCV, scikit-image (HOG)
- **Fonts**: Syne + Inter (Google Fonts)
