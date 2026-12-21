# EduPredict — Dataset Documentation

## 1. Dataset Source & Attribution

- **Dataset Name:** Student Performance Dataset
- **Source:** UCI Machine Learning Repository
- **Official URL:** https://archive.ics.uci.edu/dataset/320/student+performance
- **Subject File Used (v1):** `student-mat.csv` (Mathematics course)
- **Delimiter:** Semicolon (`;`)
- **Attribution:** P. Cortez and A. Silva. *Using Data Mining to Predict Secondary School Student Performance.* In A. Brito and J. Teixeira (Eds.), Proceedings of 5th FUture BUsiness TEChnology Conference (FUBUTEC 2008), pp. 5–12, Porto, Portugal, April 2008, EUROSIS.

For the initial version of EduPredict, only the Mathematics dataset (`student-mat.csv`) is used to keep the scope controlled and avoid cross-subject duplication (the UCI documentation notes 382 students appear in both Math and Portuguese datasets).

---

## 2. Initial Inspection Summary

| Property | Observed Value |
|---|---|
| Raw file path | `ml/data/raw/student-mat.csv` (preserved untouched) |
| Shape | 395 rows × 33 columns |
| Missing values | 0 |
| Duplicate rows | 0 |
| Data types | 16 `int64`, 17 `object` |

### Target Variable (`G3`) Distribution
- **Range:** `[0, 20]` (Portuguese secondary school 0–20 grading scale)
- **Mean:** `10.42` (`std = 4.58`)
- **Quartiles:** `25% = 8.0`, `50% (Median) = 11.0`, `75% = 14.0`
- **Zero scores (`G3 == 0`):** `38` students (`9.62%`)

---

## 3. Feature Reference (33 Columns)

| Feature | Type | Values / Range | Description |
|---|---|---|---|
| `school` | binary | `"GP"`, `"MS"` | Student's school |
| `sex` | binary | `"F"`, `"M"` | Student's gender code |
| `age` | numeric | 15–22 | Student age |
| `address` | binary | `"U"`, `"R"` | Home address type (Urban / Rural) |
| `famsize` | binary | `"LE3"`, `"GT3"` | Family size (≤3 or >3) |
| `Pstatus` | binary | `"T"`, `"A"` | Parent cohabitation status (Together / Apart) |
| `Medu` | numeric (ordinal) | 0–4 | Mother's education (0=none to 4=higher) |
| `Fedu` | numeric (ordinal) | 0–4 | Father's education (0=none to 4=higher) |
| `Mjob` | nominal | `"teacher"`, `"health"`, `"services"`, `"at_home"`, `"other"` | Mother's job |
| `Fjob` | nominal | `"teacher"`, `"health"`, `"services"`, `"at_home"`, `"other"` | Father's job |
| `reason` | nominal | `"home"`, `"reputation"`, `"course"`, `"other"` | Reason to choose this school |
| `guardian` | nominal | `"mother"`, `"father"`, `"other"` | Student's guardian |
| `traveltime` | numeric (ordinal) | 1–4 | Home to school travel time |
| `studytime` | numeric (ordinal) | 1–4 | Weekly study time category |
| `failures` | numeric | 0–3 (or 4) | Number of past class failures |
| `schoolsup` | binary | `"yes"`, `"no"` | Extra educational support |
| `famsup` | binary | `"yes"`, `"no"` | Family educational support |
| `paid` | binary | `"yes"`, `"no"` | Extra paid classes in Math |
| `activities` | binary | `"yes"`, `"no"` | Extra-curricular activities |
| `nursery` | binary | `"yes"`, `"no"` | Attended nursery school |
| `higher` | binary | `"yes"`, `"no"` | Wants to pursue higher education |
| `internet` | binary | `"yes"`, `"no"` | Internet access at home |
| `romantic` | binary | `"yes"`, `"no"` | In a romantic relationship |
| `famrel` | numeric (ordinal) | 1–5 | Quality of family relationships |
| `freetime` | numeric (ordinal) | 1–5 | Free time after school |
| `goout` | numeric (ordinal) | 1–5 | Going out with friends |
| `Dalc` | numeric (ordinal) | 1–5 | Workday alcohol consumption |
| `Walc` | numeric (ordinal) | 1–5 | Weekend alcohol consumption |
| `health` | numeric (ordinal) | 1–5 | Current health status |
| `absences` | numeric | 0–93 | Number of school absences |
| `G1` | numeric | 0–20 | First-period grade (**excluded from primary model**) |
| `G2` | numeric | 0–20 | Second-period grade (**excluded from primary model**) |
| `G3` | numeric | 0–20 | **Target:** Final academic grade |

---

## 4. Exclusion of `G1` and `G2` (Primary Model Scope)

For the primary EduPredict model, **`G1` and `G2` are intentionally excluded** from the input features:
- **Rationale:** Evaluating prediction using demographic, family, and behavioral attributes available *independently* of earlier period grades tests whether early-intervention signals can estimate `G3` before mid-term grades exist.
- **Note:** This is a specific early-prediction scenario. Because prior period grades (`G1`, `G2`) are strongly correlated with `G3` in practice, excluding them makes the regression task substantially harder and limits achievable $R^2$ compared to models that include `G1`/`G2`.

---

## 5. Data Preparation Rules & Limitations

### Preparation Rules
1. **Preserve raw data:** `ml/data/raw/student-mat.csv` is treated as read-only and never overwritten.
2. **Prevent data leakage:** Any learned preprocessing (imputers, encoders, scalers) is fitted strictly on the training split.
3. **Git hygiene:** Raw `.csv` and `.zip` files remain local and are ignored by `.gitignore`.

### Dataset Limitations & Potential Bias
- **Small sample size:** 395 records limits model complexity and increases variance on unseen data.
- **Geographic & temporal scope:** Data comes from two Portuguese secondary schools (`GP` and `MS`, 2005–2006) and may not generalize directly to other countries, curricula, or modern educational contexts.
- **Self-reported & demographic attributes:** Features like `studytime`, `goout`, `Dalc`, `Walc`, and `health` are self-reported; sensitive demographic/socioeconomic attributes (`sex`, `Medu`, `Fedu`, `address`) can reflect historical disparities rather than causal ability.
- **Zero-grade spike:** 38 students (`9.62%`) have `G3 = 0` (likely dropouts or ungraded exams), which creates a bimodal/skewed tail that regression models may struggle to predict precisely.
- **Advisory use only:** Predictions are statistical estimates, not guaranteed academic outcomes.
