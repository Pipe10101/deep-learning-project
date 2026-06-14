import os
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Data from stress tests
models = [
    "Metadata Only (Leak-Free)",
    "ECG Only (LR wrapper)",
    "M1_Safe (ECG + Demographics)",
    "M2_Noise (M1 + Noise Flags)",
    "M3_Missing (M2 + Missing Flags)",
    "M4_Validated (M3 + Validated)",
    "Report Text Only",
    "M5_Report (M4 + Report Text)"
]

aucs = [
    0.7558,
    0.9225,
    0.9244,
    0.9243,
    0.9240,
    0.9238,
    0.9121,
    0.9584
]

perm_features = [
    "Demographics",
    "Workflow Flags",
    "Noise Flags",
    "Validated Flag",
    "Missingness Flags"
]

perm_drops = [
    0.0129,
    0.0016,
    0.0011,
    -0.0002,
    -0.0004
]

os.makedirs("reports/figures", exist_ok=True)

# 1. Ablation Ladder Bar Chart
plt.figure(figsize=(10, 6))
# Select a nice color palette for 8 bars
colors_list = ['#cccccc', '#888888', '#66c2a5', '#fc8d62', '#8da0cb', '#e78ac3', '#a6d854', '#ffd92f']
bars = plt.barh(models, aucs, color=colors_list)
plt.xlim(0.7, 1.0)
plt.xlabel("ROC-AUC")
plt.title("Incremental Ablation Ladder: Modality & Feature Contributions")

for bar in bars:
    width = bar.get_width()
    plt.text(width + 0.005, bar.get_y() + bar.get_height()/2, f'{width:.4f}', va='center', fontsize=10, fontweight='bold')

plt.tight_layout()
plt.savefig("reports/figures/ablation_ladder_chart.png", dpi=300)
plt.close()

# 2. Permutation Stress Test Bar Chart
plt.figure(figsize=(8, 5))
colors_perm = ['#d7191c', '#fdae61', '#ffffbf', '#abdda4', '#2b83ba']
bars = plt.barh(perm_features, perm_drops, color=colors_perm)
plt.xlabel("Drop in ROC-AUC when Shuffled")
plt.title("Permutation Stress Test: Feature Importance in Primary Model")
plt.xlim(-0.002, 0.016)

for bar in bars:
    width = bar.get_width()
    if width >= 0:
        plt.text(width + 0.0002, bar.get_y() + bar.get_height()/2, f'+{width:.4f}', va='center', fontsize=10, fontweight='bold')
    else:
        plt.text(width - 0.0018, bar.get_y() + bar.get_height()/2, f'{width:.4f}', va='center', fontsize=10, fontweight='bold')

plt.tight_layout()
plt.savefig("reports/figures/permutation_test_chart.png", dpi=300)
plt.close()

print("Figures generated successfully in reports/figures/")
