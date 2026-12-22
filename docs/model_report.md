# EduPredict — Model Evaluation Report

## 1. Modeling Objective & Scope

- **Task:** Supervised Regression — predict final Mathematics grade `G3` (`0–20` scale).
- **Dataset:** UCI Student Performance (`student-mat.csv`, `395` rows × `33` columns).
- **Split:** `80/20` train-test split (`316` training rows, `79` untouched test rows, `random_state=42`).
- **Early-Prediction Constraint:** `G1` and `G2` are **strictly excluded** from all training and inference inputs (`30` features used). All `38` records with `G3 == 0` are retained.
- **Leakage Prevention:** All preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder(handle_unknown="ignore")`) is wrapped inside a Scikit-learn `ColumnTransformer` + `Pipeline` and fitted strictly inside training folds / training data.

---

## 2. Baseline & 5-Model Cross-Validation Comparison (Training Data Only)

All five models were evaluated using **5-fold cross-validation** (`KFold(n_splits=5, shuffle=True, random_state=42)`) on the `316` training samples:

| Algorithm | CV MAE (mean ± std) | CV MSE (mean) | CV RMSE (mean ± std) | CV R² (mean ± std) |
|---|---:|---:|---:|---:|
| **RandomForestRegressor** | `2.9626 ± 0.3095` | `15.8024` | `3.9628 ± 0.3139` | `0.1989 ± 0.1372` |
| **GradientBoostingRegressor** | `3.1652 ± 0.2560` | `16.3635` | `4.0397 ± 0.2103` | `0.1596 ± 0.1653` |
| **DummyRegressor (mean baseline)** | `3.4029 ± 0.6293` | `21.2269` | `4.5635 ± 0.6338` | `-0.0350 ± 0.0471` |
| **LinearRegression** | `3.5227 ± 0.3819` | `21.3317` | `4.6070 ± 0.3271` | `-0.0924 ± 0.2233` |
| **DecisionTreeRegressor** | `4.1016 ± 0.3703` | `30.8485` | `5.5275 ± 0.5434` | `-0.5696 ± 0.3345` |

### Observations
- Untuned `LinearRegression` and untuned `DecisionTreeRegressor` underperform the `DummyRegressor` baseline in CV due to multicollinearity across 56 one-hot/numeric features and high tree variance on a small (`n=316`) dataset.
- Ensemble methods (`RandomForestRegressor` and `GradientBoostingRegressor`) clearly outperform the baseline.

---

## 3. Hyperparameter Tuning & Model-Selection CV Metrics (Training Set Only)

`GridSearchCV` (5-fold CV, `neg_root_mean_squared_error`) was run strictly on the training set (`n=316`):

| Algorithm | Selected Hyperparameters | Model-Selection CV MAE | Model-Selection CV RMSE | Model-Selection CV R² |
|---|---|---:|---:|---:|
| **GradientBoostingRegressor** | `learning_rate=0.03`, `max_depth=2`, `min_samples_leaf=5`, `n_estimators=150` | `3.0259 ± 0.3810` | `3.9264 ± 0.3387` | `0.2168 ± 0.1134` |
| **RandomForestRegressor** | `max_depth=4`, `min_samples_leaf=10`, `n_estimators=200` | `2.9956 ± 0.3524` | `3.9404 ± 0.3261` | `0.2106 ± 0.1165` |
| **DecisionTreeRegressor** | `max_depth=4`, `min_samples_leaf=15` | `3.0203 ± 0.2317` | `3.9940 ± 0.2050` | `0.1778 ± 0.1651` |

### Methodological Note on Cross-Validation Reporting
- The tuned CV scores above are **model-selection CV metrics**, not unbiased generalization estimates: `GridSearchCV` hyperparameter selection and the subsequent CV metric calculation use the same 5 training folds, so these scores may be slightly optimistic.
- The untouched held-out test set (`n=79`) is used as the final, unbiased generalization evaluation.

### Model Selection Rationale
- Tuned `GradientBoostingRegressor` (`CV RMSE = 3.9264 ± 0.3387`) and tuned `RandomForestRegressor` (`CV RMSE = 3.9404 ± 0.3261`) differ by only `0.0140` RMSE points, which is small relative to the `~0.33` fold-to-fold standard deviation. We therefore do **not** claim statistically significant superiority over `RandomForestRegressor`.
- `GradientBoostingRegressor` (`v1.0.0`) is selected as the primary deployment model because it achieved the lowest mean model-selection CV RMSE (`3.9264`) and highest mean CV R² (`0.2168`) with shallow regularized trees (`max_depth=2`, `min_samples_leaf=5`) and a compact serialized artifact.

---

## 4. Final Evaluation on Untouched Test Set (`n=79`) & Prediction Range Strategy

After model selection was finalized, the complete fitted pipeline was evaluated once on the held-out test set:

| Split / Reference | MAE | MSE | RMSE | R² |
|---|---:|---:|---:|---:|
| **Final Model — Train Set (`n=316`)** | `2.5364` | `11.1608` | `3.3408` | `0.4686` |
| **Final Model — Test Set (`n=79`)** | **`3.3199`** | **`16.4484`** | **`4.0557`** | **`0.1978`** |
| **DummyRegressor Baseline — Test Set (`n=79`)** | `3.6459` | `20.7041` | `4.5502` | `-0.0097` |

### Bounded-Output Strategy (`[0.0, 20.0]`) — Raw vs. Clipped Comparison
- **Why bounded output is used:** The target `G3` is defined on the Portuguese `0–20` grading scale, and unconstrained regression models can theoretically extrapolate outside `[0, 20]` on unseen or out-of-distribution inputs. Both `ml/src/train.py` evaluation and `ml/src/predict.py` inference (`clip=True` by default) apply `np.clip(..., 0.0, 20.0)` so training evaluation and API/UI inference follow the exact same contract.
- **Observed Raw vs. Clipped Comparison on Existing Splits:**
  - **Train (`n=316`):** Raw predictions ranged `[1.7610, 15.0339]` (`0` records clipped).
    - Raw metrics: `MAE = 2.5364`, `MSE = 11.1608`, `RMSE = 3.3408`, `R² = 0.4686`
    - Clipped metrics: `MAE = 2.5364`, `MSE = 11.1608`, `RMSE = 3.3408`, `R² = 0.4686` (**unchanged**)
  - **Test (`n=79`):** Raw predictions ranged `[5.0865, 14.5826]` (`0` records clipped).
    - Raw metrics: `MAE = 3.3199`, `MSE = 16.4484`, `RMSE = 4.0557`, `R² = 0.1978`
    - Clipped metrics: `MAE = 3.3199`, `MSE = 16.4484`, `RMSE = 4.0557`, `R² = 0.1978` (**unchanged**)
  - Clipping did **not** alter MAE, MSE, RMSE, or R² on either split, while remaining in place as a defensive output-contract guard for out-of-distribution inputs.

### Actual vs Predicted & Residual Analysis
Diagnostic plots are saved at `ml/artifacts/evaluation_plots/actual_vs_predicted_and_residuals.png`.
- **Residual Mean:** `-0.0231` (near zero, minimal systematic bias)
- **Residual Std Dev:** `4.0556`
- **Residual Range:** `[-10.2350, 7.6659]`
- The largest negative residuals correspond to `G3 == 0` cases, where early demographic/behavioral features alone do not capture sudden exam absence or dropout events.

---

## 5. Saved Artifacts

- `ml/artifacts/student_performance_pipeline.pkl` — complete fitted `ColumnTransformer` + `GradientBoostingRegressor` pipeline
- `ml/artifacts/model_metadata.json` — portable metadata (project-relative paths, model version, hyperparameters, model-selection CV metrics, raw vs. clipped test metrics, and feature schema)
- `ml/artifacts/feature_schema.json` — exact 30-feature input contract
- `ml/artifacts/evaluation_plots/actual_vs_predicted_and_residuals.png` — test set diagnostic plots

---

## 6. Limitations, Potential Bias & Responsible Use

1. **Modest Explained Variance (`Test R² = 0.1978`):** Excluding `G1` and `G2` removes the strongest direct academic indicators. Early demographic and behavioral attributes explain roughly 20% of `G3` variance on unseen students.
2. **Small Sample Size (`395` rows):** Increases sensitivity to split composition and limits how much signal any model can generalize.
3. **Zero-Grade Spike (`9.62%` `G3 == 0`):** Tree/boosting regression predicts conditional expectations and tends to over-predict students who ultimately receive `0`.
4. **Demographic & Socioeconomic Bias:** Attributes such as `sex`, `Medu`, `Fedu`, and `address` reflect historical patterns in two Portuguese schools (`2005–2006`) and must not be treated as deterministic or causal.
5. **Advisory Output Only:** Predictions are statistical estimates intended for exploratory analysis and early support awareness, **not** guaranteed academic outcomes or automated grading decisions.
