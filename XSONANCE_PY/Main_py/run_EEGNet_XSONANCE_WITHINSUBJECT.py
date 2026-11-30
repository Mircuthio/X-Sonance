# ============================================================================
# STEP13_EEGNET_WITHINSUBJECT
#
# X-SONANCE
#
# EEGNET
#
# WITHIN-SUBJECT VALIDATION
#
# DATASET:
# STEP12B_DEEP_DATASET_LOSO_TIMEWINDOWS
# ============================================================================

import os
import sys
import random
import datetime

import numpy as np
import pandas as pd
import torch
import matplotlib.pyplot as plt

from scipy.io import loadmat
from sklearn.model_selection import StratifiedKFold

ROOT = r"C:\Users\mirco\Desktop\X-SONANCE\XSONANCE_PY"
sys.path.append(ROOT)

from data import TrialEEG
from Main_py.EEGnet_eeg import EEGnet_process_trials

# ============================================================================
# RANDOM
# ============================================================================

SEED = 10

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)

if torch.cuda.is_available():
    torch.cuda.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)

# ============================================================================
# DATASET CONFIGURATION
# ============================================================================

# Must match STEP12B_DEEP_DATASET_LOSO

DATASET_CFG = {
    "useSubEpochs": False,
    "t_epoch": 0.5,
    "overlap_percent": 75,

    "useBootStrapData": False,
    "BootStrap_N": 50,

    "useBootStrapTrialsAugmentation": True,
    "BootStrapData_Factor": 2
}

# ============================================================================
# NETWORK
# ============================================================================

NETWORK_NAME = "EEGNet"

NETCFG = {
    "F1": 8,
    "F2": 16,
    "kernel1": 32,
    "kernel2": 8,
    "pool1": 2,
    "pool2": 4,
    "dropout": 0.5
}

# ============================================================================
# PARAMETERS
# ============================================================================

NUM_CHANNELS = 64
FSAMPLE = 250
NUM_CLASSES = 2

N_FOLDS = 5

# ============================================================================
# TIME WINDOW
# ============================================================================

WIN_T1_MS = -500
WIN_T2_MS = 1000

WINDOW_NAME = f"{WIN_T1_MS}_{WIN_T2_MS}"

# ============================================================================
# PATHS
# ============================================================================

project_root = r"C:\Users\mirco\Desktop\X-SONANCE\Dataset_MARCO"

dataset_root = os.path.join(
    project_root,
    "STEP12B_DEEP_DATASET_LOSO_TIMEWINDOWS"
)

# ---------------------------------------------------------------------------
# Build dataset subfolders exactly as STEP12B
# ---------------------------------------------------------------------------

dataset_subfolders = []

if DATASET_CFG["useSubEpochs"]:
    dataset_subfolders.append("SUBEPOCH")
    dataset_subfolders.append(
        f"{int(DATASET_CFG['t_epoch'] * 1000)}_"
        f"{int(DATASET_CFG['overlap_percent'])}"
    )

if DATASET_CFG["useBootStrapTrialsAugmentation"]:
    dataset_subfolders.append(
        f"BOOTSTRAP_AUGM_FACTOR_{DATASET_CFG['BootStrapData_Factor']}"
    )

if DATASET_CFG["useBootStrapData"]:
    dataset_subfolders.append(
        f"BOOTSTRAP_MEAN_N_{DATASET_CFG['BootStrap_N']}"
    )

for folder in dataset_subfolders:
    dataset_root = os.path.join(dataset_root, folder)

dataset_root = os.path.join(dataset_root, WINDOW_NAME)

# ============================================================================
# RUN LABEL
# ============================================================================

RUN_LABEL = "EEGNET_WITHINSUBJECT"

if DATASET_CFG["useSubEpochs"]:
    RUN_LABEL += "_SUBEPOCH"

if DATASET_CFG["useBootStrapTrialsAugmentation"]:
    RUN_LABEL += f"_AUGMx{DATASET_CFG['BootStrapData_Factor']}"

if DATASET_CFG["useBootStrapData"]:
    RUN_LABEL += f"_BOOTMEAN{DATASET_CFG['BootStrap_N']}"

RUN_TIMESTAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

results_root = os.path.join(
    project_root,
    "STEP13_EEGNET_WITHINSUBJECT"
)

results_dir = os.path.join(
    results_root,
    *dataset_subfolders,
    f"{RUN_LABEL}_{RUN_TIMESTAMP}"
)

os.makedirs(results_dir, exist_ok=True)

# ============================================================================
# CHECK DATASET
# ============================================================================

if not os.path.isdir(dataset_root):
    raise FileNotFoundError(f"Dataset folder not found:\n{dataset_root}")

# ============================================================================
# INFO
# ============================================================================

print()
print("========================================")
print("EEGNET WITHIN-SUBJECT VALIDATION")
print("========================================")
print(f"Dataset root:\n{dataset_root}")
print(f"Results directory:\n{results_dir}")
print(f"Window: {WINDOW_NAME}")
print(f"Folds: {N_FOLDS}")
print("========================================")

# ============================================================================
# SUBJECTS
# ============================================================================

subjects = sorted([
    d
    for d in os.listdir(dataset_root)
    if os.path.isdir(os.path.join(dataset_root, d))
])

RESULTS = []

# ============================================================================
# SUBJECT LOOP
# ============================================================================

for subject_name in subjects:

    print()
    print("================================")
    print(subject_name)
    print("================================")

    eeg_file = os.path.join(
        dataset_root,
        subject_name,
        "EEG_test.mat"
    )

    mat = loadmat(eeg_file)
    eeg_data = mat["EEG_test"].squeeze()

    trials = []
    labels = []

    for i in range(len(eeg_data)):

        trial_type = int(
            np.asarray(eeg_data[i]["trialType"]).squeeze()
        ) - 1

        trial = TrialEEG(
            eeg_signals=eeg_data[i]["eeg"],
            label=trial_type,
            timepoints=np.asarray(eeg_data[i]["timeeeg"]).squeeze()
        )

        trials.append(trial)
        labels.append(trial_type)

    labels = np.asarray(labels)

    print(f"Trials = {len(labels)}")
    print(f"Class 0 = {(labels == 0).sum()}")
    print(f"Class 1 = {(labels == 1).sum()}")

    cv = StratifiedKFold(
        n_splits=N_FOLDS,
        shuffle=True,
        random_state=SEED
    )

    for fold_id, (train_idx, test_idx) in enumerate(
        cv.split(np.zeros(len(labels)), labels)
    ):

        print()
        print(f"Fold {fold_id + 1}/{N_FOLDS}")
        print(f"Train={len(train_idx)} Test={len(test_idx)}")

        train_trials = [trials[i] for i in train_idx]
        test_trials = [trials[i] for i in test_idx]

        try:
            results = EEGnet_process_trials(
                train_trials,
                test_trials,
                NUM_CHANNELS,
                FSAMPLE,
                NUM_CLASSES,
                **NETCFG
            )

        except Exception as e:
            print()
            print("ERROR")
            print(subject_name)
            print(f"Fold {fold_id + 1}")
            print(e)
            continue

        RESULTS.append({
            "Subject": subject_name,
            "Fold": fold_id + 1,
            "Window": WINDOW_NAME,
            "T1_ms": WIN_T1_MS,
            "T2_ms": WIN_T2_MS,
            "WindowCenter_ms": (WIN_T1_MS + WIN_T2_MS) / 2,
            "Duration_ms": WIN_T2_MS - WIN_T1_MS,

            "ACC": results["accuracy"],
            "BalancedACC": results["balanced_accuracy"],
            "F1_macro": results["f1_macro"],
            "F1_weighted": results["f1_weighted"],
            "MCC": results["mcc"],
            "N_test": results["n_test"],

            "Network": NETWORK_NAME,

            "UseSubEpochs": DATASET_CFG["useSubEpochs"],
            "UseBootStrapData": DATASET_CFG["useBootStrapData"],
            "BootStrap_N": DATASET_CFG["BootStrap_N"],
            "UseBootStrapTrialsAugmentation":
                DATASET_CFG["useBootStrapTrialsAugmentation"],
            "BootStrapData_Factor":
                DATASET_CFG["BootStrapData_Factor"],

            "F1_filters": NETCFG["F1"],
            "F2_filters": NETCFG["F2"],
            "Kernel1": NETCFG["kernel1"],
            "Kernel2": NETCFG["kernel2"],
            "Pool1": NETCFG["pool1"],
            "Pool2": NETCFG["pool2"],
            "Dropout": NETCFG["dropout"]
        })

        print(f"ACC = {results['accuracy']:.4f}")
        print(f"BA  = {results['balanced_accuracy']:.4f}")
        print(f"F1  = {results['f1_macro']:.4f}")

        pd.DataFrame(RESULTS).to_csv(
            os.path.join(
                results_dir,
                "EEGNet_WithinSubject_RUNNING.csv"
            ),
            index=False
        )

# ============================================================================
# SAVE
# ============================================================================

if len(RESULTS) == 0:
    raise RuntimeError("No valid EEGNet results were generated.")

ResultsTable = pd.DataFrame(RESULTS)

ResultsTable.to_csv(
    os.path.join(results_dir, "EEGNet_WithinSubject_AllFolds.csv"),
    index=False
)

ResultsTable.to_excel(
    os.path.join(results_dir, "EEGNet_WithinSubject_AllFolds.xlsx"),
    index=False
)

SubjectSummary = (
    ResultsTable
    .groupby("Subject", as_index=False)
    .agg(
        MeanACC=("ACC", "mean"),
        StdACC=("ACC", "std"),
        MeanBA=("BalancedACC", "mean"),
        MeanF1=("F1_macro", "mean"),
        MeanMCC=("MCC", "mean"),
        NFolds=("ACC", "count")
    )
)

SubjectSummary["Window"] = WINDOW_NAME
SubjectSummary["Network"] = NETWORK_NAME

SubjectSummary["UseSubEpochs"] = DATASET_CFG["useSubEpochs"]
SubjectSummary["UseBootStrapData"] = DATASET_CFG["useBootStrapData"]
SubjectSummary["BootStrap_N"] = DATASET_CFG["BootStrap_N"]
SubjectSummary["UseBootStrapTrialsAugmentation"] = (
    DATASET_CFG["useBootStrapTrialsAugmentation"]
)
SubjectSummary["BootStrapData_Factor"] = (
    DATASET_CFG["BootStrapData_Factor"]
)

SubjectSummary["F1_filters"] = NETCFG["F1"]
SubjectSummary["F2_filters"] = NETCFG["F2"]
SubjectSummary["Kernel1"] = NETCFG["kernel1"]
SubjectSummary["Kernel2"] = NETCFG["kernel2"]
SubjectSummary["Pool1"] = NETCFG["pool1"]
SubjectSummary["Pool2"] = NETCFG["pool2"]
SubjectSummary["Dropout"] = NETCFG["dropout"]

SubjectSummary = SubjectSummary[
    [
        "Subject",
        "Window",
        "Network",
        "UseSubEpochs",
        "UseBootStrapData",
        "BootStrap_N",
        "UseBootStrapTrialsAugmentation",
        "BootStrapData_Factor",
        "F1_filters",
        "F2_filters",
        "Kernel1",
        "Kernel2",
        "Pool1",
        "Pool2",
        "Dropout",
        "NFolds",
        "MeanACC",
        "StdACC",
        "MeanBA",
        "MeanF1",
        "MeanMCC"
    ]
]

SubjectSummary.to_csv(
    os.path.join(results_dir, "EEGNet_WithinSubject_Summary.csv"),
    index=False
)

SubjectSummary.to_excel(
    os.path.join(results_dir, "EEGNet_WithinSubject_Summary.xlsx"),
    index=False
)

# ============================================================================
# SUMMARY TXT
# ============================================================================

summary_txt = os.path.join(
    results_dir,
    "EEGNet_WithinSubject_Summary.txt"
)

with open(summary_txt, "w", encoding="utf-8") as f:

    f.write("EEGNET WITHIN-SUBJECT RESULTS\n")
    f.write("===================================\n\n")

    f.write(f"Dataset root: {dataset_root}\n")
    f.write(f"Window: {WINDOW_NAME}\n")
    f.write(f"Subjects: {ResultsTable['Subject'].nunique()}\n")
    f.write(f"Folds per subject: {N_FOLDS}\n\n")

    f.write("Dataset configuration\n")
    f.write("---------------------\n")
    f.write(f"UseSubEpochs: {DATASET_CFG['useSubEpochs']}\n")
    f.write(f"UseBootStrapData: {DATASET_CFG['useBootStrapData']}\n")
    f.write(f"BootStrap_N: {DATASET_CFG['BootStrap_N']}\n")
    f.write(
        "UseBootStrapTrialsAugmentation: "
        f"{DATASET_CFG['useBootStrapTrialsAugmentation']}\n"
    )
    f.write(
        "BootStrapData_Factor: "
        f"{DATASET_CFG['BootStrapData_Factor']}\n\n"
    )

    f.write("Subject summary\n")
    f.write("--------------\n")

    for _, row in SubjectSummary.iterrows():
        f.write(
            f"{row['Subject']}: "
            f"mean ACC = {row['MeanACC']:.4f}, "
            f"SD = {row['StdACC']:.4f}, "
            f"mean balanced ACC = {row['MeanBA']:.4f}, "
            f"mean F1 macro = {row['MeanF1']:.4f}, "
            f"mean MCC = {row['MeanMCC']:.4f}, "
            f"N folds = {int(row['NFolds'])}\n"
        )

# ============================================================================
# PLOT 1: ACCURACY ACROSS FOLDS
# ============================================================================

fig, ax = plt.subplots(figsize=(12, 6))

for subject_name in ResultsTable["Subject"].unique():

    subject_data = ResultsTable[
        ResultsTable["Subject"] == subject_name
    ]

    ax.plot(
        subject_data["Fold"],
        subject_data["ACC"],
        marker="o",
        linewidth=1.5,
        label=subject_name
    )

ax.axhline(
    1 / NUM_CLASSES,
    color="black",
    linestyle="--",
    linewidth=1
)

ax.set_xlabel("Within-subject fold")
ax.set_ylabel("Test accuracy")
ax.set_title("EEGNet within-subject accuracy across folds")

ax.set_xticks(np.arange(1, N_FOLDS + 1))
ax.set_ylim(0.35, 1.00)
ax.grid(True, alpha=0.25)
ax.legend(title="Subject", fontsize=8, loc="best")

plt.tight_layout()

plot_folds = os.path.join(
    results_dir,
    "EEGNet_WithinSubject_Accuracy_Folds.png"
)

plt.savefig(plot_folds, dpi=300)
plt.close(fig)

# ============================================================================
# PLOT 2: ACCURACY BY SUBJECT
# ============================================================================

fig, ax = plt.subplots(figsize=(12, 6))

SubjectSummary = SubjectSummary.sort_values("Subject").reset_index(drop=True)

ax.bar(
    SubjectSummary["Subject"],
    SubjectSummary["MeanACC"],
    yerr=SubjectSummary["StdACC"],
    capsize=4,
    color="tab:blue",
    alpha=0.75
)

ax.axhline(
    1 / NUM_CLASSES,
    color="black",
    linestyle="--",
    linewidth=1
)

ax.set_xlabel("Subject")
ax.set_ylabel("Mean test accuracy")
ax.set_title("EEGNet within-subject accuracy by subject")

ax.set_ylim(0.35, 1.00)
ax.grid(True, axis="y", alpha=0.25)
plt.xticks(rotation=45, ha="right")
plt.tight_layout()

plot_subjects = os.path.join(
    results_dir,
    "EEGNet_WithinSubject_Accuracy_Subjects.png"
)

plt.savefig(plot_subjects, dpi=300)
plt.close(fig)

# ============================================================================
# FINAL MESSAGE
# ============================================================================

print()
print("================================")
print("WITHINSUBJECT COMPLETED")
print("================================")
print("Results directory:")
print(results_dir)
print("================================")
print(SubjectSummary)