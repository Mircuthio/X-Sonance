# ============================================================================
# STEP12C_SHALLOWNET_TRIALWISE_TIMEWINDOWS
#
# X-SONANCE
#
# SHALLOWNET
#
# 10 HOLDOUT ITERATIONS x CUSTOM TIME WINDOWS
#
# DATASET:
# STEP12A_DEEP_DATASET_ITERATION_TIMEWINDOWS
#
# STRUCTURE:
# <windowFolder>/Iter_XX/EEG_train.mat
# <windowFolder>/Iter_XX/EEG_test.mat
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

# Must match STEP12A_DEEP_DATASET_TRIALWISE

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
    "filters": 80,
    "kernel_length": 13,
    "pool_length": 35,
    "pool_stride": 7,
    "dropout": 0.5,
    "epochs": 50,
    "batch_size": 32
}

# ============================================================================
# DATA PARAMETERS
# ============================================================================

NUM_CHANNELS = 64
FSAMPLE = 250
NUM_CLASSES = 2

N_ITER = 10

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

window_labels = [
    f"W{iWin + 1:02d}_[{WIN_T1_MS[iWin]}_{WIN_T2_MS[iWin]}]ms"
    for iWin in range(N_WINDOWS)
]

window_centers_ms = (WIN_T1_MS + WIN_T2_MS) / 2

# ============================================================================
# PATHS
# ============================================================================

project_root = r"C:\Users\mirco\Desktop\X-SONANCE\Dataset_MARCO"

dataset_root = os.path.join(
    project_root,
    "STEP12A_DEEP_DATASET_ITERATION_TIMEWINDOWS_CUSTOM"
)

# ---------------------------------------------------------------------------
# Build dataset subfolders exactly as STEP12A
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
    "STEP12C_SHALLOWNET_TRIALWISE_TIMEWINDOWS"
)

results_dir = os.path.join(
    results_root,
    *dataset_subfolders,
    f"{RUN_LABEL}_{RUN_TIMESTAMP}"
)

os.makedirs(results_dir, exist_ok=True)

# ============================================================================
# CHECK WINDOW FOLDERS
# ============================================================================

missing_folders = [
    window_name
    for window_name in window_folders
    if not os.path.isdir(os.path.join(dataset_root, window_name))
]

if missing_folders:
    raise FileNotFoundError(
        "These window folders were not found:\n"
        + "\n".join(missing_folders)
    )

# ============================================================================
# INFO
# ============================================================================

print()
print("========================================")
print("X-SONANCE SHALLOWNET TRIALWISE TIME WINDOWS")
print("========================================")
print(f"Torch : {torch.__version__}")
print(f"CUDA  : {torch.cuda.is_available()}")
print(f"Iterations : {N_ITER}")
print(f"Windows    : {N_WINDOWS}")
print(f"Dataset root:\n{dataset_root}")
print(f"Results directory:\n{results_dir}")
print("========================================")

for window_name in window_folders:
    print(window_name)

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

    for iIter in range(1, N_ITER + 1):

        print()
        print("----------------------------------------")
        print(f"ITERATION {iIter:02d}/{N_ITER}")
        print("----------------------------------------")

        iter_dir = os.path.join(
            window_dir,
            f"Iter_{iIter:02d}"
        )

        train_file = os.path.join(iter_dir, "EEG_train.mat")
        test_file = os.path.join(iter_dir, "EEG_test.mat")

        print(train_file)
        print(test_file)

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
            print(f"Window : {window_name}")
            print(f"Iteration : {iIter}")
            print(e)
            continue

        RESULTS.append({
            "Window": window_name,
            "WindowId": iWin + 1,
            "WindowLabel": window_labels[iWin],
            "T1_ms": WIN_T1_MS[iWin],
            "T2_ms": WIN_T2_MS[iWin],
            "WindowCenter_ms": window_centers_ms[iWin],
            "Duration_ms": WIN_T2_MS[iWin] - WIN_T1_MS[iWin],
            "Iteration": iIter,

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

        print()
        print(f"ACC = {results['accuracy']:.4f}")
        print(f"Balanced ACC = {results['balanced_accuracy']:.4f}")
        print(f"F1 macro = {results['f1_macro']:.4f}")
        print(f"F1 weighted = {results['f1_weighted']:.4f}")

        pd.DataFrame(RESULTS).to_csv(
            os.path.join(results_dir, "ShallowNet_TrialWise_RUNNING.csv"),
            index=False
        )

# ============================================================================
# RESULTS TABLE
# ============================================================================

if len(RESULTS) == 0:
    raise RuntimeError("No valid ShallowNet results were generated.")

ResultsTable = pd.DataFrame(RESULTS)

print()
print("========================================")
print("SHALLOWNET TRIALWISE TIME-WINDOW RESULTS")
print("========================================")
print(ResultsTable)

# ============================================================================
# WINDOW SUMMARY
# ============================================================================

WindowSummary = (
    ResultsTable
    .groupby(
        [
            "WindowId",
            "WindowLabel",
            "T1_ms",
            "T2_ms",
            "WindowCenter_ms",
            "Duration_ms"
        ],
        as_index=False
    )
    .agg(
        MeanACC=("ACC", "mean"),
        StdACC=("ACC", "std"),
        SemACC=(
            "ACC",
            lambda x: np.std(x, ddof=1) / np.sqrt(len(x))
        ),
        MeanBalancedACC=("BalancedACC", "mean"),
        StdBalancedACC=("BalancedACC", "std"),
        MeanF1_macro=("F1_macro", "mean"),
        StdF1_macro=("F1_macro", "std"),
        MeanF1_weighted=("F1_weighted", "mean"),
        StdF1_weighted=("F1_weighted", "std"),
        MeanMCC=("MCC", "mean"),
        StdMCC=("MCC", "std"),
        NIterations=("ACC", "count")
    )
)

WindowSummary["StdACC"] = WindowSummary["StdACC"].fillna(0)
WindowSummary["SemACC"] = WindowSummary["SemACC"].fillna(0)
WindowSummary["StdBalancedACC"] = WindowSummary["StdBalancedACC"].fillna(0)
WindowSummary["StdF1_macro"] = WindowSummary["StdF1_macro"].fillna(0)
WindowSummary["StdF1_weighted"] = WindowSummary["StdF1_weighted"].fillna(0)
WindowSummary["StdMCC"] = WindowSummary["StdMCC"].fillna(0)

WindowSummary = WindowSummary.sort_values("WindowId").reset_index(drop=True)

WindowSummary["Network"] = NETWORK_NAME
WindowSummary["Filters"] = NETCFG["filters"]
WindowSummary["KernelLength"] = NETCFG["kernel_length"]
WindowSummary["PoolLength"] = NETCFG["pool_length"]
WindowSummary["PoolStride"] = NETCFG["pool_stride"]
WindowSummary["Dropout"] = NETCFG["dropout"]
WindowSummary["Epochs"] = NETCFG["epochs"]
WindowSummary["BatchSize"] = NETCFG["batch_size"]

print()
print(WindowSummary)

# ============================================================================
# SAVE TABLES
# ============================================================================

results_csv = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_TimeWindows.csv"
)

results_xlsx = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_TimeWindows.xlsx"
)

summary_csv = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_Window_Summary.csv"
)

summary_xlsx = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_Window_Summary.xlsx"
)

ResultsTable.to_csv(results_csv, index=False)
ResultsTable.to_excel(results_xlsx, index=False)

WindowSummary.to_csv(summary_csv, index=False)
WindowSummary.to_excel(summary_xlsx, index=False)

# ============================================================================
# PLOT 1: ACCURACY BY TIME WINDOW
# ============================================================================

fig, ax = plt.subplots(figsize=(10, 6))

for iWin in range(N_WINDOWS):

    window_data = ResultsTable[
        ResultsTable["WindowId"] == iWin + 1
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
ax.set_title("ShallowNet accuracy across custom time windows")

ax.set_xticks(window_centers_ms)
ax.set_xticklabels(
    [
        f"{int(t1)}–{int(t2)}"
        for t1, t2 in zip(WIN_T1_MS, WIN_T2_MS)
    ],
    rotation=30,
    ha="right"
)

ax.set_ylim(0.35, 1.00)
ax.grid(True, alpha=0.25)

plt.tight_layout()

plot_accuracy = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_Accuracy_TimeWindows.png"
)

plt.savefig(plot_accuracy, dpi=300)
plt.close(fig)

# ============================================================================
# PLOT 2: ACCURACY ACROSS ITERATIONS
# ============================================================================

fig, ax = plt.subplots(figsize=(10, 6))

for iWin in range(N_WINDOWS):

    window_data = ResultsTable[
        ResultsTable["WindowId"] == iWin + 1
    ]

    ax.plot(
        window_data["Iteration"],
        window_data["ACC"],
        marker="o",
        linewidth=1.5,
        label=window_labels[iWin]
    )

ax.axhline(
    1 / NUM_CLASSES,
    color="black",
    linestyle="--",
    linewidth=1
)

ax.set_xlabel("Holdout iteration")
ax.set_ylabel("Test accuracy")
ax.set_title("ShallowNet accuracy across holdout iterations")

ax.set_xticks(np.arange(1, N_ITER + 1))
ax.set_ylim(0.35, 1.00)
ax.grid(True, alpha=0.25)
ax.legend(title="Time window", fontsize=8, loc="best")

plt.tight_layout()

plot_iterations = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_Accuracy_Iterations.png"
)

plt.savefig(plot_iterations, dpi=300)
plt.close(fig)

# ============================================================================
# SUMMARY TXT
# ============================================================================

summary_txt = os.path.join(
    results_dir,
    "ShallowNet_TrialWise_Summary.txt"
)

with open(summary_txt, "w", encoding="utf-8") as f:

    f.write("SHALLOWNET TRIALWISE TIME-WINDOW RESULTS\n")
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

    f.write(f"Iterations: {N_ITER}\n")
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
            f"{row['WindowLabel']}: "
            f"mean ACC = {row['MeanACC']:.4f}, "
            f"SD = {row['StdACC']:.4f}, "
            f"SEM = {row['SemACC']:.4f}, "
            f"mean balanced ACC = {row['MeanBalancedACC']:.4f}, "
            f"mean F1 macro = {row['MeanF1_macro']:.4f}, "
            f"mean F1 weighted = {row['MeanF1_weighted']:.4f}, "
            f"mean MCC = {row['MeanMCC']:.4f}, "
            f"N = {int(row['NIterations'])}\n"
        )

# ============================================================================
# FINAL MESSAGE
# ============================================================================

print()
print("========================================")
print("STEP12C SHALLOWNET TRIALWISE COMPLETED")
print("========================================")
print("Results directory:")
print(results_dir)
print("========================================")