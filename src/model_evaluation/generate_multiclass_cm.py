import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import confusion_matrix
import tensorflow as tf
from tensorflow.keras import layers, models
from matplotlib.patches import FancyBboxPatch

# ─── Colour palette (matches project dark-professional theme) ───────────────
C = {
    "navy":    "#1a2744",
    "teal":    "#00bcd4",
    "coral":   "#e05c5c",
    "amber":   "#f4a261",
    "sky":     "#4fc3f7",
    "lavender":"#b39ddb",
    "green":   "#66bb6a",
    "bg":      "#111827",
    "card":    "#1e2a3b",
    "text":    "#e2e8f0",
    "grid":    "#2a3a55",
    "white":   "#ffffff",
}

def fig_multiclass_architecture():
    fig, ax = plt.subplots(figsize=(12.5, 4.5))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(-0.5, 3.5)
    ax.axis("off")
    ax.set_title("CardioAI™ 1D ResNet Multiclass Classifier Architecture", pad=14, fontweight="bold", color=C["white"])
    fig.patch.set_facecolor(C["bg"])
    ax.set_facecolor(C["card"])

    def box(x, y, w, h, label, sublabel="", color=C["teal"], fontsize=9):
        # 3D Drop Shadow
        shadow = FancyBboxPatch((x + 0.05, y - 0.05), w, h,
                               boxstyle="round,pad=0.08",
                               linewidth=0, facecolor="#090d16", alpha=0.5, zorder=1)
        ax.add_patch(shadow)
        
        # Main Box
        rect = FancyBboxPatch((x, y), w, h,
                               boxstyle="round,pad=0.08",
                               linewidth=2.0, edgecolor=color,
                               facecolor=C["card"], zorder=2)
        ax.add_patch(rect)
        
        # Labels
        ax.text(x + w / 2, y + h / 2 + (0.12 if sublabel else 0),
                label, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=C["white"], zorder=3)
        if sublabel:
            ax.text(x + w / 2, y + h / 2 - 0.22,
                    sublabel, ha="center", va="center",
                    fontsize=7.5, color=C["text"], zorder=3)

    def arrow(x1, x2, y1=1.75, y2=1.75, color=C["teal"]):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=2.0, mutation_scale=14),
                    zorder=2)

    def skip_arrow(x1, x2, y_base=3.0, rad=-0.25, color=C["lavender"]):
        from matplotlib.patches import FancyArrowPatch
        arrow_patch = FancyArrowPatch(
            (x1 + 0.4, y_base), (x2 - 0.2, y_base),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>", mutation_scale=12,
            color=color, lw=1.8, ls="--", zorder=3
        )
        ax.add_patch(arrow_patch)

    # Input
    box(0.1,  1.0, 1.5, 1.5, "Input\n(1000, 12)", "12-Lead ECG", color=C["sky"])
    arrow(1.6, 2.2)

    # Initial Conv
    box(2.2,  0.8, 1.6, 1.9, "Conv1D\n32 × k15", "BN → ReLU", color=C["teal"])
    arrow(3.8, 4.5)

    # Residual Block 1
    box(4.5,  0.5, 2.5, 2.5, "Residual Block 1",
        "Conv1D 64×k11 → BN → ReLU → Drop(0.2)\nConv1D 64×k11 → BN → Add → ReLU\nMaxPool × 2",
        color=C["lavender"], fontsize=8)
    skip_arrow(4.5, 7.0, y_base=3.0, rad=-0.3, color=C["lavender"])
    ax.text(5.75, 3.25, "Skip (Conv1D 64×1)", fontsize=7.5, color=C["lavender"], ha="center")
    arrow(7.0, 7.8)

    # Residual Block 2
    box(7.8,  0.5, 2.5, 2.5, "Residual Block 2",
        "Conv1D 128×k7 → BN → ReLU → Drop(0.2)\nConv1D 128×k7 → BN → Add → ReLU\nECG_128d_Embedding",
        color=C["lavender"], fontsize=8)
    skip_arrow(7.8, 10.3, y_base=3.0, rad=-0.3, color=C["lavender"])
    ax.text(9.05, 3.25, "Skip (Conv1D 128×1)", fontsize=7.5, color=C["lavender"], ha="center")
    arrow(10.3, 11.0)

    # Classifier head
    box(11.0, 0.9, 1.6, 1.7, "Dense 64\nDrop(0.5)", "ReLU activation", color=C["amber"])

    # 5 output sigmoid nodes representing classes stacked vertically
    classes = ["NORM", "MI", "STTC", "CD", "HYP"]
    y_coords = [2.6, 2.15, 1.7, 1.25, 0.8]
    
    for label, y_c in zip(classes, y_coords):
        box(13.1, y_c - 0.15, 1.0, 0.35, label, "", color=C["green"])
        arrow(12.6, 13.1, 1.75, y_c, color=C["green"])

    fig.tight_layout()
    os.makedirs('reports/figures', exist_ok=True)
    plt.savefig('reports/figures/multiclass_architecture.png', dpi=300, facecolor=C["bg"])
    plt.close()
    print("Saved reports/figures/multiclass_architecture.png (Custom Native Diagram)")

SUPERCLASSES = ['NORM', 'MI', 'STTC', 'CD', 'HYP']

def build_multiclass_resnet_1d():
    inputs = layers.Input(shape=(1000, 12), name='12_Lead_ECG_Input')
    
    x = layers.Conv1D(32, kernel_size=15, padding='same')(inputs)
    x = layers.BatchNormalization()(x)
    x = layers.ReLU()(x)
    
    # Block 1
    shortcut = layers.Conv1D(64, kernel_size=1, padding='same')(x)
    x = layers.Conv1D(64, kernel_size=11, padding='same')(x)
    x = layers.BatchNormalization()(x)
    x = layers.ReLU()(x)
    x = layers.Dropout(0.2)(x)
    x = layers.Conv1D(64, kernel_size=11, padding='same')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Add()([shortcut, x])
    x = layers.ReLU()(x)
    x = layers.MaxPooling1D(pool_size=2)(x)
    
    # Block 2
    shortcut = layers.Conv1D(128, kernel_size=1, padding='same')(x)
    x = layers.Conv1D(128, kernel_size=7, padding='same')(x)
    x = layers.BatchNormalization()(x)
    x = layers.ReLU()(x)
    x = layers.Dropout(0.2)(x)
    x = layers.Conv1D(128, kernel_size=7, padding='same')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Add()([shortcut, x])
    x = layers.ReLU()(x)
    x = layers.GlobalAveragePooling1D(name='ECG_128d_Embedding')(x)
    
    # Multi-label classifier
    x = layers.Dense(64, activation='relu')(x)
    x = layers.Dropout(0.5)(x)
    outputs = layers.Dense(5, activation='sigmoid', name='MultiLabel_5_Classes')(x)
    
    model = models.Model(inputs, outputs, name="Multiclass_1D_ResNet")
    return model

def main():
    metadata_path = 'data/subset_multiclass_metadata.csv'
    probs_path = 'models/clean_oof_multiclass_probs.npy'
    
    # 1. Generate Confusion Matrices
    if os.path.exists(probs_path) and os.path.exists(metadata_path):
        df = pd.read_csv(metadata_path)
        probs = np.load(probs_path)
        
        # Filter to indices where record physically exists on disk
        base_dir = 'data/raw'
        valid_indices = []
        for i, row in df.iterrows():
            record_path = os.path.join(base_dir, row['filename_lr'])
            if os.path.exists(record_path + '.hea'):
                valid_indices.append(i)
                
        df_valid = df.iloc[valid_indices].reset_index(drop=True)
        
        y_true = []
        for i, row in df_valid.iterrows():
            y_true.append([row[f'label_{sc}'] for sc in SUPERCLASSES])
        y_true = np.array(y_true)
        
        y_pred = (probs >= 0.5).astype(int)
        
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        axes = axes.flatten()
        
        for i, sc in enumerate(SUPERCLASSES):
            cm = confusion_matrix(y_true[:, i], y_pred[:, i])
            sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=axes[i],
                        xticklabels=['Negative', 'Positive'],
                        yticklabels=['Negative', 'Positive'],
                        annot_kws={"size": 14})
            axes[i].set_title(f'{sc} Confusion Matrix', fontsize=14, fontweight='bold')
            axes[i].set_ylabel('True Label', fontsize=12)
            axes[i].set_xlabel('Predicted Label', fontsize=12)
            
        fig.delaxes(axes[-1]) # Remove the 6th empty subplot
        plt.tight_layout()
        cm_path = 'reports/figures/multiclass_confusion_matrix.png'
        plt.savefig(cm_path, dpi=300)
        print(f"Saved {cm_path}")
        
    # 2. Generate Architecture Diagram
    fig_multiclass_architecture()
        
if __name__ == '__main__':
    main()
