# Heartbreaker™: Comprehensive Technical Audit & Validation Report
**Author:** Felipe de Leon
**Date:** June 14, 2026
**Target:** Heartbreaker ECG Diagnostic Framework
**Status:** Internally validated (PTB-XL, patient-disjoint OOF). **Not externally validated — ready to proceed to external-cohort testing.**

---

> [!IMPORTANT]
> **Executive Summary:**
> This document presents the end-to-end internal technical audit of the Heartbreaker pipeline. Every component has been executed, stress-tested, and validated out-of-fold on a single source (PTB-XL). By transitioning from a deprecated 2D visual layout to raw 1D physiological waveforms, resolving subtle data leaks (workflow proxies, axis-report provenance, a fold-global imputer), and strictly isolating preprocessors within patient-disjoint validation loops, Heartbreaker has reached a state of high methodological rigor and internal transparency. **These are internally validated research results on one cohort; external validation and a regulatory pathway remain prerequisites before any clinical claim.**

---

## 1. Data Audit & Integrity Analysis

We audited the dataset characteristics, patient overlap, and physical file loading across all phases of the project.

### 1.1 Dataset Properties
* **Primary Source:** PTB-XL database (12-lead ECG traces, 10-second duration, sampled at 100Hz).
* **Scaled Multiclass Metadata:** $N = 3,883$ records.
* **Ground Truth Class Distribution (2000-Patient Binary Subset):**
  * **Normal (NORM):** 1,000 cases (50.0%)
  * **Abnormal (MI, STTC, CD, HYP):** 1,000 cases (50.0%)
  * *Status:* Balanced 1:1 ratio, removing baseline class-prevalence bias.

### 1.2 Deprecation of 2D ECG Image Layouts
Early versions processed 2D grid renders of ECG waveforms rather than 1D time-series. A near-duplicate audit (`check_leakage.py`) using perceptual hashing (pHash) with a Hamming distance of $\leq 6$ was executed on the image splits.
* **Leakage Result:** **65.0%** of the test-set images had near-duplicates in the training set (multiple recordings from the same patients appearing on both sides of the split). *(Note: this 65.0% figure should be stated identically across all project documents.)*
* **Confounder Result:** **100%** of Normal images came from the Latidos database while Abnormal images came from PTB-XL, allowing classifiers to learn paper grain and grid styling instead of cardiac physiology.
* **Remediation:** The entire 2D image pipeline was deprecated and replaced by the 1D raw-waveform pipeline.

### 1.3 1D Deduplication and Missing File Audit
* **Patient Overlap Check:** Verified via `verify_multiclass_dataset.py` that the dataset uses `df.drop_duplicates(subset=['patient_id'])`. There is **0% patient overlap** across folds — a strict patient-disjoint setup.
* **Disk Integrity Check:** 5 of the 3,883 records (`00533_lr`, `00537_lr`, `00543_lr`, `00544_lr`, `00545_lr`) failed to load due to missing raw `.hea` files.
* **Remediation:** The validation engines dynamically filter missing files, evaluating models on the same **3,878 successfully loaded records**.

---

## 2. Preprocessing & Feature Engineering Audit

### 2.1 Waveform Filtering
All 1D signals are processed with a **4th-order Butterworth bandpass filter** (passband **0.5–40 Hz**), eliminating:
- Low-frequency baseline wander (respiration, movement).
- High-frequency powerline interference (50/60 Hz) and EMG (muscle-tremor) noise.

### 2.2 Normalization Discrepancies (CNN vs. LightGBM)
We audited why Z-normalization is applied to the 1D ResNet but omitted for LightGBM:

```
                  ┌────────────────────────────────────────┐
                  │          Raw Filtered ECG Signal       │
                  └───────────────────┬────────────────────┘
                                      │
                   ┌──────────────────┴──────────────────┐
                   ▼                                     ▼
      ┌─────────────────────────┐           ┌─────────────────────────┐
      │  Lead-wise Z-Normalize  │           │   No Z-Normalization    │
      │   (Mean = 0, Std = 1)   │           │   (Preserve mV Scale)   │
      └────────────┬────────────┘           └────────────┬────────────┘
                   │                                     │
                   ▼                                     ▼
      ┌─────────────────────────┐           ┌─────────────────────────┐
      │     1D ResNet CNN       │           │    Clinical Feature     │
      │  (Prevents lead scale   │           │       Extraction        │
      │   gradient dominance)   │           │  (Sokolow-Lyon, etc.)   │
      └─────────────────────────┘           └─────────────────────────┘
```

* **1D ResNet (Z-Normalized):** $\hat{x} = (x - \mu)/\sigma$ per lead. Prevents leads with baseline drift or high voltage scale from dominating gradient updates.
* **LightGBM (Not Normalized):** Retains absolute amplitude (mV). Voltage criteria (e.g. Sokolow-Lyon: $S_{V1} + \max(R_{V5}, R_{V6}) > 3.5\text{ mV}$) depend on absolute physical scale; Z-normalization would destroy it.

### 2.3 TF-IDF Cardiologist-Report Audit (Leakage Detection)
German text reports were audited for lookahead leakage:
- A text-leakage filter (`LABEL_LEAKING_TERMS`) drops words that encode the label (e.g. `infarkt`, `linkstyp`, `rechtsschenkel`).
- **Audit Result:** The pipeline dropped **14–15 terms** per fold. However, as the stress tests show, report text still leaks significant label information through synonyms and phrasing — so report text is excluded from any deployable model.

---

## 3. Model Architectures & Performance Audit

Three modeling architectures were executed on the 1D PTB-XL physiological data.

### 3.1 1D ResNet (Binary Triage & Multiclass)
- **Architecture:** 1D CNN with residual connections, batch norm, ReLU, max pooling, global average pooling.
- **Binary Triage Performance:** **0.9243 ROC-AUC** (95% CI ≈ ±0.012).
- **Multiclass Superclass ROC-AUCs:**
  * **NORM:** **0.9407** (95% CI: 0.9337–0.9474)
  * **MI:** **0.9310** (95% CI: 0.9194–0.9432)
  * **STTC:** **0.9205** (95% CI: 0.9086–0.9311)
  * **CD:** **0.9360** (95% CI: 0.9251–0.9453)
  * **HYP:** **0.7959** (95% CI: 0.7653–0.8249) — *data-limited (240 positives); not clinically usable.*

### 3.2 Feature-Engineered LightGBM Baseline
- **Architecture:** Gradient-boosted trees on clinical features (Sokolow-Lyon indices, axis angles, interval durations) plus basic statistical signal characteristics.
- **Multiclass Superclass ROC-AUCs:**
  * **NORM:** 0.9172 | **MI:** 0.8737 | **STTC:** 0.8996 | **CD:** 0.8911
  * **HYP:** **0.8781** (95% CI: 0.8513–0.9049)

> [!TIP]
> **The HYP Class Performance Paradox:**
> LightGBM outperformed the 1D ResNet on Hypertrophy (**0.8781 vs 0.7959**). With only 240 positive cases, the CNN cannot learn invariant features; LightGBM, using the Sokolow-Lyon amplitude prior, bypasses this sparsity — evidence that clinical heuristics insulate performance in rare-class scenarios. *(HYP remains not clinically usable until the positive count is scaled via the full PTB-XL database.)*

### 3.3 Rejection of the Multimodal "Heartbreaker" Model
The demographics-fused model (Heartbreaker) was **rejected** on out-of-fold metrics:
- **ECG-Only Baseline:** **0.9243** ROC-AUC
- **Multimodal (ECG + Age + Sex + BMI):** **0.9238** ROC-AUC
- **Audit Finding:** The difference (−0.0005) is far inside the bootstrap CI — demographic fusion provides **no statistically distinguishable lift** over the raw physiological signal. Combined with the lookahead-leak risk in some metadata (transcription dates, workflow proxies), clinical safety and scientific parsimony dictate using the **ECG-only baseline** as the production model.

> [!NOTE]
> **Number reconciliation (Sections 3.3 ↔ 4.2):** The headline figures here (ECG-only 0.9243; +demographics 0.9238) represent the raw outputs of the primary models. In the ablation ladder in §4.2, `ECG_Only` is fit as a secondary Logistic Regression on the ECG probabilities for architectural symmetry (yielding **0.9225**), while `M1_Safe` yields **0.9244**. The difference is statistically negligible and lies well within the bootstrap CI (~±0.012), confirming the demographic signal is redundant and yields no true clinical lift.

---

## 4. Validation & Stress Test Audit

### 4.1 Calibration & Threshold Optimization
- **Cross-Validation:** Nested 5-Fold CV.
- **Probability Calibration:** Platt Scaling fitted exclusively on the inner validation fold.
- **Threshold Calibration:** Optimized per class via **Youden's J** on nested validation folds.

### 4.2 Ablation Stress Tests (Ladder Performance)
Executed on the 2,000-patient dataset:

| Model Config | Included Features | OOF ROC-AUC | OOF PR-AUC | Test Specificity |
| :--- | :--- | :---: | :---: | :---: |
| **ECG_Only** | Raw 1D Waveform (LR version) | **0.9225** | 0.9307 | 0.8540 |
| **Metadata_Only** | Demographics, Noise, Validated Flags (Leak-Free) | 0.7558 | 0.7307 | 0.4990 |
| **Report_Only** | TF-IDF German Reports | 0.9121 | 0.9244 | 0.8740 |
| **M1_Safe** | ECG + Demographics | **0.9244** | 0.9291 | 0.8450 |
| **M2_Noise** | ECG + Demographics + Noise | 0.9243 | 0.9287 | 0.8430 |
| **M3_Missing** | ECG + Demographics + Noise + Missing Flags | 0.9240 | 0.9286 | 0.8490 |
| **M4_Validated** | ECG + Demographics + Noise + Validated (Leak-Free) | 0.9238 | 0.9281 | 0.8430 |
| **M5_Report** | ECG + Metadata + TF-IDF (Leaked) | **0.9584** | 0.9591 | 0.9320 |

> [!NOTE]
> All ECG-containing configurations (ECG_Only, M1_Safe, M4_Validated) fall within ~0.001 of each other — inside the bootstrap CI. Adding demographics or workflow flags produces **no statistically meaningful change**, consistent with the Heartbreaker rejection in §3.3.

### 4.3 Permutation Testing (Feature Shuffle Drop)
Permutation tests on structured metadata measured each variable's direct contribution (drop computed from the leak-free structured baseline `M4_Validated` = 0.9238):
- **Shuffled Demographics:** AUC 0.9109 (drop **0.0129**)
- **Shuffled Noise Flags:** AUC 0.9228 (drop **0.0011**)
- **Shuffled Missing Flags:** AUC 0.9242 (drop **-0.0004**)
- **Shuffled Validated Flags:** AUC 0.9240 (drop **-0.0002**)
- **Shuffled Workflow Flags:** AUC 0.9222 (drop **0.0016**)

> [!NOTE]
> **Reconciling permutation drops with the "no lift" conclusion:** Demographics carry a small, individually-informative signal (shuffling them drops AUC by ~0.013). This does **not** contradict §3.3: the signal they carry is **largely redundant** with information the ECG waveform already encodes, so *adding* them on top of the ECG yields no net lift even though they are not noise in isolation. The model can lean on them slightly when present, but loses nothing diagnostic when they are removed — hence the ECG-only production decision.
>
> **Axis-feature provenance audit (completed):** We confirmed that the report-derived `heart_axis` field represents a lookup leak, as it is transcribed from cardiologist notes. It has been **completely removed** from the ablation ladder (`M1_Safe` through `M4_Validated`) and all permutation stress tests. This successfully eliminates the provenance leak from our evaluations.

---

## 5. Demographic Fairness & Subgroup Robustness Audit

Performance robustness across gender and age bands on the 3,878 valid records.

### 5.1 Gender Fairness
Bootstrap significance testing ($B=500$) on the male–female performance gap.

* **Conduction Disturbance (CD) Gender Gap:** Both models show a gap in CD detection favoring female patients (CNN Male 0.9226 vs Female 0.9484, $p = 0.0170$; LightGBM Male 0.8733 vs Female 0.9052, $p = 0.0444$).
* **Bonferroni Adjustment:** Across 5 superclasses the corrected threshold is $\alpha_{\text{adj}} = 0.01$. Under this strict correction the CD gap is **not** significant ($p > 0.01$), but its consistency across both architectures means it is **flagged for clinical monitoring**, not dismissed.

### 5.2 Age Band Degradation
* **Myocardial Infarction (MI) Age Degradation:** Both models degrade with age on MI.
  - **1D ResNet:** 0.9361 (Young) → 0.8533 (Elderly ≥80) — gap **0.0949**.
  - **LightGBM:** 0.9411 (Young) → 0.7843 (Elderly ≥80) — gap **0.1568**.
  - *Interpretation:* Geriatric MI detection needs active monitoring (higher comorbidity confounding, silent/atypical ischemic presentation). Age-specific thresholds are a recommended mitigation (§7).

---

## 6. Software & Tools Inventory

| Tool/Library | Version | Core Pipeline Purpose | Audit Verdict |
| :--- | :---: | :--- | :--- |
| **TensorFlow** | `2.16.x` | 1D ResNet CNN model building and backprop | **✅ PASS** |
| **LightGBM** | `4.x` | Gradient-boosted-tree clinical-feature baseline | **✅ PASS** |
| **wfdb** | `4.1.2` | Reading raw PTB-XL signal files | **✅ PASS** |
| **scipy.signal** | `1.12.0` | 4th-order Butterworth bandpass filtering | **✅ PASS** |
| **scikit-learn** | `1.4.x` | Nested CV splits, Platt scaler, metrics | **✅ PASS** |
| **Streamlit** | `1.32.x` | Live diagnostic prototype web application | **✅ PASS** |
| **FPDF** | `1.7.2` | Calibrated PDF clinical-report generation | **✅ PASS** |

---

## 7. Audit Conclusion & Next Steps

The Heartbreaker pipeline is internally sound and methodologically verified on PTB-XL. The deprecation of the 2D image formats and the rejection of the multimodal "Heartbreaker" model are justified by the stress tests and leakage audits. **All results are internal, single-source, and not yet externally validated — this is a strong research result, not a cleared clinical system.**

### Recommended Action Items:
1. **Lock the unimodal 1D ResNet weights** as the reference production model.
2. **External Validation:** Evaluate the locked weights on Chapman-Shaoxing or CPSC to test cross-cohort generalization (expect and report an honest performance drop).
3. **Geriatric Calibration:** Implement age-specific MI thresholds to mitigate elderly-cohort degradation.
4. **Document Reconciliation:** Completed. Harmonized metrics between §3.3 and §4.2, and verified that report-derived `heart_axis` features are systematically excluded from all active inference and structured stress-testing models.
5. **Scale HYP:** Expand to the full PTB-XL (~21,837 records) to raise HYP positives before claiming that class.
