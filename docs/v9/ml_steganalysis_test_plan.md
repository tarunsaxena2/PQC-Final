# F-01 ML steganalysis test plan (Yatharth, Week 6 D1) - fixed BEFORE any result

## Question
Can a classifier tell cover audio from stego audio made by the tool layer (audio_v2.py)?
Pass mark, fixed now: AUC <= 0.60 on held-out clips (0.50 = guessing, 1.00 = perfect).
If AUC > 0.60 the report says "detectable" and gives the number.

## Data
- At least 20 different source clips (target 24), 60 s, mono 16-bit 44.1 kHz, licence recorded.
- Cover = original clip. Stego = same clip embedded with the tool layer (random payload, fresh keys per file).
- Several payloads per clip so the classifier cannot memorise one message.

## Split
By CLIP, never by segment: GroupKFold, 5 folds, groups = clip id. 5 s segments allowed, but only inside one split.

## Payload sizes (fraction of total capacity)
0% (control), 1%, 2.5%, 5%, 10% (policy maximum).

## Control
"Stego" with no payload, processed through the same dither and rounding path. Expected AUC about 0.50.
If the control is clearly above 0.50 the classifier detects processing, not data, and results are invalid.

## Features
1. Lattice features (from E9): 16-bin histogram of |c/step - round(c/step)| over mid-band coefficients with
   |c|/step >= 5, plus mean distance, bin-0 excess, chi-square.
2. Optional: mean, std, kurtosis and a 16-bin histogram of the mid-band coefficients.

## Classifiers
- Logistic regression (standardised).
- One stronger classifier (gradient boosting or random forest) if scikit-learn has a Python 3.14 wheel:
  pip install --only-binary=:all: scikit-learn. If not, numpy-only logistic regression plus decision stumps, and say so.
- No CNN unless a 3.14 wheel exists.

## Report
Table: payload % x classifier -> AUC (mean and sd over folds) plus the control row.
Wording: "confidential and authenticated, but detectable" unless every AUC at the policy payload is <= 0.60.
Never write undetectable, unhackable or unbreakable.

## Limits
- Lattice features suit QIM; a deep-learning detector may do better.
- 20 clips is small: report the spread, not only the mean.
- Results hold for this tool layer and these clips only.
