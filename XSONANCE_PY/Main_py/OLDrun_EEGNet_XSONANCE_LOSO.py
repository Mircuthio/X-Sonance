# ============================================================================
# STEP12C_EEGNET_LOSO_250_500
#
# X-SONANCE
#
# EEGNET
#
# LOSO VALIDATION
#
# DATASET:
# STEP12B_DEEP_DATASET_LOSO_250_500
#
# ============================================================================

import os
import sys
import random

import numpy as np
import pandas as pd
import torch
import matplotlib.pyplot as plt

# ============================================================================
# ROOT
# ============================================================================

ROOT = r"C:\Users\mirco\Desktop\X-SONANCE\XSONANCE_PY"

sys.path.append(ROOT)

from Main_py.EEGnet_eeg import EEGnet_process

# ============================================================================
# RANDOM SEED
# ============================================================================

SEED = 10

random.seed(SEED)
np.random.seed(SEED)

torch.manual_seed(SEED)

if torch.cuda.is_available():

    torch.cuda.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)

# ============================================================================
# PATHS
# ============================================================================

project_root = \
    r"C:\Users\mirco\Desktop\X-SONANCE\Dataset_MARCO"

dataset_root = os.path.join(
    project_root,
    "STEP12B_DEEP_DATASET_LOSO_250_500"
)

results_dir = os.path.join(
    project_root,
    "STEP12C_EEGNET_LOSO_250_500"
)

os.makedirs(results_dir, exist_ok=True)

# ============================================================================
# NETWORK CONFIGURATION
# ============================================================================

NETWORK_NAME = "EEGNet"

F1 = 8
F2 = 16

KERNEL1 = 24
KERNEL2 = 6

POOL1 = 2
POOL2 = 2

DROPOUT = 0.50

# ============================================================================
# DATA PARAMETERS
# ============================================================================

NUM_CHANNELS = 64
FSAMPLE = 250
NUM_CLASSES = 2

WINDOW_T1_MS = 250
WINDOW_T2_MS = 500

# ============================================================================
# SUBJECTS
# ============================================================================

subjects = sorted([
    d for d in os.listdir(dataset_root)
    if os.path.isdir(
        os.path.join(dataset_root, d)
    )
])

# ============================================================================
# INFO
# ============================================================================

print()
print("========================================")
print("X-SONANCE EEGNET LOSO")
print("========================================")
print(f"Torch      : {torch.__version__}")
print(f"CUDA       : {torch.cuda.is_available()}")
print(f"Subjects   : {len(subjects)}")
print(f"Window     : [{WINDOW_T1_MS},{WINDOW_T2_MS}] ms")
print("========================================")

# ============================================================================
# RESULTS
# ============================================================================

RESULTS = []

# ============================================================================
# LOSO LOOP
# ============================================================================

for iSub, subject_name in enumerate(subjects):

    print()
    print("========================================")
    print(
        f"SUBJECT {iSub+1}/{len(subjects)}"
    )
    print(
        f"TEST SUBJECT : {subject_name}"
    )
    print("========================================")

    subject_dir = os.path.join(
        dataset_root,
        subject_name
    )

    train_file = os.path.join(
        subject_dir,
        "EEG_train.mat"
    )

    test_file = os.path.join(
        subject_dir,
        "EEG_test.mat"
    )

    print(train_file)
    print(test_file)

    results = EEGnet_process(
        train_file,
        test_file,
        NUM_CHANNELS,
        FSAMPLE,
        NUM_CLASSES
    )

    RESULTS.append({

        "Subject": subject_name,

        "ACC":
            results["accuracy"],

        "BalancedACC":
            results["balanced_accuracy"],

        "F1_macro":
            results["f1_macro"],

        "F1_weighted":
            results["f1_weighted"],

        "N_test":
            results["n_test"],

        "Network":
            NETWORK_NAME,

        "F1_filters":
            F1,

        "F2_filters":
            F2,

        "Kernel1":
            KERNEL1,

        "Kernel2":
            KERNEL2,

        "Pool1":
            POOL1,

        "Pool2":
            POOL2,

        "Dropout":
            DROPOUT

    })

    print()
    print(
        f"ACC = {results['accuracy']:.4f}"
    )

    print(
        f"Balanced ACC = "
        f"{results['balanced_accuracy']:.4f}"
    )

    print(
        f"F1 macro = "
        f"{results['f1_macro']:.4f}"
    )

# ============================================================================
# RESULTS TABLE
# ============================================================================

ResultsTable = pd.DataFrame(
    RESULTS
)

print()
print("========================================")
print("RESULTS")
print("========================================")
print(ResultsTable)

# ============================================================================
# SUMMARY
# ============================================================================

MeanACC = ResultsTable["ACC"].mean()
StdACC = ResultsTable["ACC"].std()

MeanBA = ResultsTable["BalancedACC"].mean()
StdBA = ResultsTable["BalancedACC"].std()

MeanF1 = ResultsTable["F1_macro"].mean()
StdF1 = ResultsTable["F1_macro"].std()

SummaryTable = pd.DataFrame({

    "Network":
        [NETWORK_NAME],

    "MeanACC":
        [MeanACC],

    "StdACC":
        [StdACC],

    "MeanBalancedACC":
        [MeanBA],

    "StdBalancedACC":
        [StdBA],

    "MeanF1":
        [MeanF1],

    "StdF1":
        [StdF1],

    "F1_filters":
        [F1],

    "F2_filters":
        [F2],

    "Kernel1":
        [KERNEL1],

    "Kernel2":
        [KERNEL2],

    "Pool1":
        [POOL1],

    "Pool2":
        [POOL2],

    "Dropout":
        [DROPOUT]

})

print()
print("========================================")
print("SUMMARY")
print("========================================")
print(SummaryTable)

# ============================================================================
# SAVE TABLES
# ============================================================================

results_csv = os.path.join(
    results_dir,
    "EEGNet_LOSO_Results.csv"
)

results_xlsx = os.path.join(
    results_dir,
    "EEGNet_LOSO_Results.xlsx"
)

summary_csv = os.path.join(
    results_dir,
    "EEGNet_LOSO_Summary.csv"
)

summary_xlsx = os.path.join(
    results_dir,
    "EEGNet_LOSO_Summary.xlsx"
)

ResultsTable.to_csv(
    results_csv,
    index=False
)

ResultsTable.to_excel(
    results_xlsx,
    index=False
)

SummaryTable.to_csv(
    summary_csv,
    index=False
)

SummaryTable.to_excel(
    summary_xlsx,
    index=False
)

# ============================================================================
# PLOT
# ============================================================================

fig, ax = plt.subplots(
    figsize=(8,5)
)

ax.bar(
    ResultsTable["Subject"],
    ResultsTable["ACC"],
    color="tab:blue"
)

ax.axhline(
    MeanACC,
    color="red",
    linestyle="--",
    linewidth=2,
    label=f"Mean = {MeanACC:.3f}"
)

ax.axhline(
    0.50,
    color="black",
    linestyle=":"
)

ax.set_ylabel(
    "Accuracy"
)

ax.set_title(
    "EEGNet LOSO Accuracy"
)

ax.set_ylim(
    0.40,
    1.00
)

ax.legend()

ax.grid(
    axis="y",
    alpha=0.25
)

plt.tight_layout()

plot_file = os.path.join(
    results_dir,
    "EEGNet_LOSO_ACC.png"
)

plt.savefig(
    plot_file,
    dpi=300
)

plt.close()

# ============================================================================
# TXT SUMMARY
# ============================================================================

summary_txt = os.path.join(
    results_dir,
    "EEGNet_LOSO_Summary.txt"
)

with open(
    summary_txt,
    "w",
    encoding="utf-8"
) as f:

    f.write(
        "EEGNET LOSO RESULTS\n"
    )

    f.write(
        "===================\n\n"
    )

    f.write(
        f"Window : "
        f"[{WINDOW_T1_MS},{WINDOW_T2_MS}] ms\n\n"
    )

    f.write(
        f"Mean ACC : {MeanACC:.4f}\n"
    )

    f.write(
        f"Std ACC : {StdACC:.4f}\n\n"
    )

    f.write(
        f"Mean BA : {MeanBA:.4f}\n"
    )

    f.write(
        f"Std BA : {StdBA:.4f}\n\n"
    )

    f.write(
        f"Mean F1 : {MeanF1:.4f}\n"
    )

    f.write(
        f"Std F1 : {StdF1:.4f}\n\n"
    )

    f.write(
        "Network parameters\n"
    )

    f.write(
        "------------------\n"
    )

    f.write(f"F1 = {F1}\n")
    f.write(f"F2 = {F2}\n")
    f.write(f"Kernel1 = {KERNEL1}\n")
    f.write(f"Kernel2 = {KERNEL2}\n")
    f.write(f"Pool1 = {POOL1}\n")
    f.write(f"Pool2 = {POOL2}\n")
    f.write(f"Dropout = {DROPOUT}\n")

print()
print("========================================")
print("STEP12C COMPLETED")
print("========================================")
print(results_dir)
print("========================================")