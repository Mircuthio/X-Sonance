# ============================================================================
# STEP12C_SHALLOWNET_LOSO_TIMEWINDOWS
#
# X-SONANCE
#
# SHALLOWNET
#
# LOSO VALIDATION ACROSS TIME WINDOWS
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

ROOT = r"C:\Users\mirco\Desktop\X-SONANCE\XSONANCE_PY"
sys.path.append(ROOT)

from Main_py.ShallowNet_eeg import ShallowNet_process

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
# NETWORK CONFIGURATION
# ============================================================================

NETWORK_NAME = "ShallowNet"

NETCFG = {
    "filters": 40,
    "kernel_length": 13,
    "pool_length": 35,
    "pool_stride": 7,
    "dropout": 0.5,
    "epochs": 200,
    "batch_size": 32
}

# ============================================================================
# DATA PARAMETERS
# ============================================================================

NUM_CHANNELS = 64
FSAMPLE = 250
NUM_CLASSES = 2

# ============================================================================
# TIME WINDOWS
# ============================================================================

WIN_T1_MS = np.array([-500])
WIN_T2_MS = np.array([1000])

N_WINDOWS = len(WIN_T1_MS)

window_folders = [
    f"{int(WIN_T1_MS[iWin])}_{int(WIN_T2_MS[iWin])}"
    for iWin in range(N_WINDOWS)
]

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

# ============================================================================
# RUN LABEL
# ============================================================================

RUN_LABEL = "SHALLOWNET"

if DATASET_CFG["useSubEpochs"]:
    RUN_LABEL += "_SUBEPOCH"

if DATASET_CFG["useBootStrapTrialsAugmentation"]:
    RUN_LABEL += f"_AUGMx{DATASET_CFG['BootStrapData_Factor']}"

if DATASET_CFG["useBootStrapData"]:
    RUN_LABEL += f"_BOOTMEAN{DATASET_CFG['BootStrap_N']}"

RUN_TIMESTAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

results_root = os.path.join(
    project_root,
    "STEP12C_SHALLOWNET_LOSO_TIMEWINDOWS"
)

results_dir = os.path.join(
    results_root,
    *dataset_subfolders,
    f"{RUN_LABEL}_{RUN_TIMESTAMP}"
)

os.makedirs(results_dir, exist_ok=True)

# ============================================================================
# CHECK DATASET FOLDERS
# ============================================================================

missing_folders = [
    w
    for w in window_folders
    if not os.path.isdir(os.path.join(dataset_root, w))
]

if missing_folders:
    raise FileNotFoundError(
        "These window folders were not found:\n"
        + "\n".join(missing_folders)
    )

print()
print("========================================")
print("SHALLOWNET LOSO TIME WINDOWS")
print("========================================")
print(f"Dataset root:\n{dataset_root}")
print(f"Results directory:\n{results_dir}")
print("========================================")

for w in window_folders:
    print(w)

print("========================================")

# ============================================================================
# RESULTS
# ============================================================================

RESULTS = []

# ============================================================================
# WINDOW LOOP
# ============================================================================

for iWin, window_name in enumerate(window_folders):

    print()
    print("========================================")
    print(f"WINDOW : {window_name}")
    print("========================================")

    window_dir = os.path.join(dataset_root, window_name)

    subjects = sorted([
        d
        for d in os.listdir(window_dir)
        if os.path.isdir(os.path.join(window_dir, d))
    ])

    for iSub, subject_name in enumerate(subjects):

        print()
        print("----------------------------------------")
        print(f"SUBJECT {iSub + 1}/{len(subjects)}")
        print(f"TEST SUBJECT : {subject_name}")
        print("----------------------------------------")

        subject_dir = os.path.join(window_dir, subject_name)

        train_file = os.path.join(subject_dir, "EEG_train.mat")
        test_file = os.path.join(subject_dir, "EEG_test.mat")

        try:
            results = ShallowNet_process(
                train_file,
                test_file,
                NUM_CHANNELS,
                FSAMPLE,
                NUM_CLASSES,
                **NETCFG
            )

        except Exception as e:
            print()
            print("ERROR")
            print(window_name)
            print(subject_name)
            print(e)
            continue

        RESULTS.append({
            "Window": window_name,
            "T1_ms": int(WIN_T1_MS[iWin]),
            "T2_ms": int(WIN_T2_MS[iWin]),
            "WindowCenter_ms": (WIN_T1_MS[iWin] + WIN_T2_MS[iWin]) / 2,
            "Duration_ms": WIN_T2_MS[iWin] - WIN_T1_MS[iWin],
            "Subject": subject_name,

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

            "Filters": NETCFG["filters"],
            "KernelLength": NETCFG["kernel_length"],
            "PoolLength": NETCFG["pool_length"],
            "PoolStride": NETCFG["pool_stride"],
            "Dropout": NETCFG["dropout"],
            "Epochs": NETCFG["epochs"],
            "BatchSize": NETCFG["batch_size"]
        })

        print(f"ACC = {results['accuracy']:.4f}")
        print(f"BA  = {results['balanced_accuracy']:.4f}")
        print(f"F1  = {results['f1_macro']:.4f}")

        pd.DataFrame(RESULTS).to_csv(
            os.path.join(results_dir, "ShallowNet_LOSO_RUNNING.csv"),
            index=False
        )

    # ======================================================================
    # RESULTS TABLE FOR CURRENT WINDOW
    # ======================================================================

    WindowResults = pd.DataFrame(RESULTS)
    WindowResults = WindowResults[
        WindowResults["Window"] == window_name
    ]

    if WindowResults.empty:
        print()
        print("========================================")
        print(f"NO VALID RESULTS FOR WINDOW : {window_name}")
        print("========================================")
        continue

    print()
    print("========================================")
    print(f"RESULTS TABLE : {window_name}")
    print("========================================")
    print(WindowResults)

    # ======================================================================
    # WINDOW SUMMARY
    # ======================================================================

    WindowSummary = (
        WindowResults
        .groupby("Window", as_index=False)
        .agg(
            MeanACC=("ACC", "mean"),
            StdACC=("ACC", "std"),
            MeanBA=("BalancedACC", "mean"),
            StdBA=("BalancedACC", "std"),
            MeanF1=("F1_macro", "mean"),
            StdF1=("F1_macro", "std"),
            MeanMCC=("MCC", "mean"),
            StdMCC=("MCC", "std"),
            NSubjects=("ACC", "count")
        )
    )

    WindowSummary["Network"] = NETWORK_NAME
    WindowSummary["Filters"] = NETCFG["filters"]
    WindowSummary["KernelLength"] = NETCFG["kernel_length"]
    WindowSummary["PoolLength"] = NETCFG["pool_length"]
    WindowSummary["PoolStride"] = NETCFG["pool_stride"]
    WindowSummary["Dropout"] = NETCFG["dropout"]
    WindowSummary["Epochs"] = NETCFG["epochs"]
    WindowSummary["BatchSize"] = NETCFG["batch_size"]

    # ======================================================================
    # SAVE CURRENT WINDOW RESULTS
    # ======================================================================

    window_results_csv = os.path.join(
        results_dir,
        f"ShallowNet_LOSO_{window_name}_AllSubjects.csv"
    )

    window_results_xlsx = os.path.join(
        results_dir,
        f"ShallowNet_LOSO_{window_name}_AllSubjects.xlsx"
    )

    window_summary_csv = os.path.join(
        results_dir,
        f"ShallowNet_LOSO_{window_name}_WindowSummary.csv"
    )

    window_summary_xlsx = os.path.join(
        results_dir,
        f"ShallowNet_LOSO_{window_name}_WindowSummary.xlsx"
    )

    WindowResults.to_csv(window_results_csv, index=False)
    WindowResults.to_excel(window_results_xlsx, index=False)

    WindowSummary.to_csv(window_summary_csv, index=False)
    WindowSummary.to_excel(window_summary_xlsx, index=False)

    print()
    print("========================================")
    print(f"SAVED RESULTS FOR WINDOW : {window_name}")
    print("========================================")

# ============================================================================
# GLOBAL RESULTS
# ============================================================================

if len(RESULTS) == 0:
    raise RuntimeError("No valid ShallowNet results were generated.")

ResultsTable = pd.DataFrame(RESULTS)

print()
print("========================================")
print("RESULTS TABLE")
print("========================================")
print(ResultsTable)

WindowSummary = (
    ResultsTable
    .groupby("Window", as_index=False)
    .agg(
        MeanACC=("ACC", "mean"),
        StdACC=("ACC", "std"),
        MeanBA=("BalancedACC", "mean"),
        StdBA=("BalancedACC", "std"),
        MeanF1=("F1_macro", "mean"),
        StdF1=("F1_macro", "std"),
        MeanMCC=("MCC", "mean"),
        StdMCC=("MCC", "std"),
        NSubjects=("ACC", "count")
    )
)

WindowSummary["Window"] = pd.Categorical(
    WindowSummary["Window"],
    categories=window_folders,
    ordered=True
)

WindowSummary = (
    WindowSummary
    .sort_values("Window")
    .reset_index(drop=True)
)

WindowSummary["Network"] = NETWORK_NAME
WindowSummary["Filters"] = NETCFG["filters"]
WindowSummary["KernelLength"] = NETCFG["kernel_length"]
WindowSummary["PoolLength"] = NETCFG["pool_length"]
WindowSummary["PoolStride"] = NETCFG["pool_stride"]
WindowSummary["Dropout"] = NETCFG["dropout"]
WindowSummary["Epochs"] = NETCFG["epochs"]
WindowSummary["BatchSize"] = NETCFG["batch_size"]

print()
print("========================================")
print("WINDOW SUMMARY")
print("========================================")
print(WindowSummary)

# ============================================================================
# SAVE GLOBAL TABLES
# ============================================================================

ResultsTable.to_csv(
    os.path.join(results_dir, "ShallowNet_LOSO_AllSubjects.csv"),
    index=False
)

ResultsTable.to_excel(
    os.path.join(results_dir, "ShallowNet_LOSO_AllSubjects.xlsx"),
    index=False
)

WindowSummary.to_csv(
    os.path.join(results_dir, "ShallowNet_LOSO_WindowSummary.csv"),
    index=False
)

WindowSummary.to_excel(
    os.path.join(results_dir, "ShallowNet_LOSO_WindowSummary.xlsx"),
    index=False
)

# ============================================================================
# PLOT 1: ACCURACY BY TIME WINDOW
# ============================================================================

window_centers_ms = (WIN_T1_MS + WIN_T2_MS) / 2

WindowSummary["WindowCenter_ms"] = window_centers_ms

WindowSummary["SemACC"] = np.where(
    WindowSummary["NSubjects"] > 1,
    WindowSummary["StdACC"] / np.sqrt(WindowSummary["NSubjects"]),
    0
)

fig, ax = plt.subplots(figsize=(10, 6))

for iWin, window_name in enumerate(window_folders):

    window_data = ResultsTable[
        ResultsTable["Window"] == window_name
    ]

    ax.scatter(
        np.full(len(window_data), window_centers_ms[iWin]),
        window_data["ACC"],
        s=35,
        alpha=0.45,
        color="gray",
        edgecolor="none",
        zorder=1
    )

ax.errorbar(
    WindowSummary["WindowCenter_ms"],
    WindowSummary["MeanACC"],
    yerr=WindowSummary["SemACC"],
    fmt="o-",
    linewidth=2,
    markersize=7,
    capsize=4,
    color="tab:blue",
    zorder=3
)

ax.axhline(
    1 / NUM_CLASSES,
    color="black",
    linestyle="--",
    linewidth=1,
    zorder=2
)

ax.set_xlabel("Time-window center [ms]")
ax.set_ylabel("Test accuracy")
ax.set_title("ShallowNet LOSO accuracy across time windows")

ax.set_xticks(window_centers_ms)
ax.set_xticklabels(window_folders, rotation=30, ha="right")
ax.set_ylim(0.35, 1.00)
ax.grid(True, alpha=0.25)

plt.tight_layout()

plot_accuracy = os.path.join(
    results_dir,
    "ShallowNet_LOSO_Accuracy_TimeWindows.png"
)

plt.savefig(plot_accuracy, dpi=300)
plt.close(fig)

# ============================================================================
# PLOT 2: ACCURACY ACROSS SUBJECTS
# ============================================================================

fig, ax = plt.subplots(figsize=(12, 6))

for iWin, window_name in enumerate(window_folders):

    window_data = ResultsTable[
        ResultsTable["Window"] == window_name
    ]

    ax.plot(
        window_data["Subject"],
        window_data["ACC"],
        marker="o",
        linewidth=1.5,
        label=window_name
    )

ax.axhline(
    1 / NUM_CLASSES,
    color="black",
    linestyle="--",
    linewidth=1
)

ax.set_xlabel("Test subject")
ax.set_ylabel("Test accuracy")
ax.set_title("ShallowNet LOSO accuracy across subjects")

ax.set_ylim(0.35, 1.00)
ax.grid(True, alpha=0.25)
ax.legend(title="Time window", fontsize=8, loc="best")

plt.tight_layout()

plot_subjects = os.path.join(
    results_dir,
    "ShallowNet_LOSO_Accuracy_Subjects.png"
)

plt.savefig(plot_subjects, dpi=300)
plt.close(fig)

# ============================================================================
# SUMMARY TXT
# ============================================================================

summary_txt = os.path.join(
    results_dir,
    "ShallowNet_LOSO_Summary.txt"
)

with open(summary_txt, "w", encoding="utf-8") as f:

    f.write("SHALLOWNET LOSO TIME-WINDOW RESULTS\n")
    f.write("===================================\n\n")

    f.write(f"Dataset root: {dataset_root}\n")
    f.write(f"Network: {NETWORK_NAME}\n")
    f.write(f"Filters: {NETCFG['filters']}\n")
    f.write(f"Kernel length: {NETCFG['kernel_length']}\n")
    f.write(f"Pool length: {NETCFG['pool_length']}\n")
    f.write(f"Pool stride: {NETCFG['pool_stride']}\n")
    f.write(f"Dropout: {NETCFG['dropout']}\n")
    f.write(f"Epochs: {NETCFG['epochs']}\n")
    f.write(f"Batch size: {NETCFG['batch_size']}\n\n")

    f.write(f"Subjects: {ResultsTable['Subject'].nunique()}\n")
    f.write(f"Time windows: {N_WINDOWS}\n\n")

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

    f.write("Window summary\n")
    f.write("--------------\n")

    for _, row in WindowSummary.iterrows():
        f.write(
            f"{row['Window']}: "
            f"mean ACC = {row['MeanACC']:.4f}, "
            f"SD = {row['StdACC']:.4f}, "
            f"SEM = {row['SemACC']:.4f}, "
            f"mean balanced ACC = {row['MeanBA']:.4f}, "
            f"mean F1 macro = {row['MeanF1']:.4f}, "
            f"mean MCC = {row['MeanMCC']:.4f}, "
            f"N subjects = {int(row['NSubjects'])}\n"
        )

# ============================================================================
# FINAL MESSAGE
# ============================================================================

print()
print("========================================")
print("STEP12C SHALLOWNET COMPLETED")
print("========================================")
print("Results directory:")
print(results_dir)
print("========================================")