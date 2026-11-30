# ============================================================================
# STEP12C_EEGNET_TRIALWISE_ITERATED
#
# X-SONANCE
#
# EEGNET
#
# 10 HOLDOUT ITERATIONS
#
# ============================================================================

import os
import sys
import random
import numpy as np
import pandas as pd
import torch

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
    "STEP12A_DEEP_DATASET_ITERATION"
)

results_dir = os.path.join(
    project_root,
    "STEP12C_EEGNET_TRIALWISE_ITERATED"
)

os.makedirs(results_dir, exist_ok=True)

# ============================================================================
# PARAMETERS
# ============================================================================

NUM_CHANNELS = 64
FSAMPLE = 250
NUM_CLASSES = 2

N_ITER = 10

# ============================================================================
# INFO
# ============================================================================

print()
print("========================================")
print("X-SONANCE EEGNET ITERATED")
print("========================================")
print("Torch :", torch.__version__)
print("CUDA  :", torch.cuda.is_available())
print("========================================")

# ============================================================================
# RESULTS
# ============================================================================

ACC = []

for iIter in range(1, N_ITER + 1):

    print()
    print("========================================")
    print(f"ITERATION {iIter:02d}/{N_ITER}")
    print("========================================")

    iter_dir = os.path.join(
        dataset_root,
        f"Iter_{iIter:02d}"
    )

    train_file = os.path.join(
        iter_dir,
        "EEG_train.mat"
    )

    test_file = os.path.join(
        iter_dir,
        "EEG_test.mat"
    )

    print(train_file)
    print(test_file)

    acc = EEGnet_process(
        train_file,
        test_file,
        NUM_CHANNELS,
        FSAMPLE,
        NUM_CLASSES
    )

    ACC.append(acc)

    print()
    print(f"ACC = {acc:.4f}")

# ============================================================================
# SUMMARY
# ============================================================================

ACC = np.array(ACC)

mean_acc = np.mean(ACC)
std_acc = np.std(ACC)

print()
print("========================================")
print("EEGNET ITERATED RESULTS")
print("========================================")
print(f"Mean ACC = {mean_acc:.4f}")
print(f"Std  ACC = {std_acc:.4f}")
print("========================================")

# ============================================================================
# TABLE
# ============================================================================

ResultsTable = pd.DataFrame({
    "Iteration": np.arange(1, N_ITER + 1),
    "ACC": ACC
})

print()
print(ResultsTable)

# ============================================================================
# SAVE
# ============================================================================

ResultsTable.to_excel(
    os.path.join(
        results_dir,
        "EEGNet_Iterated.xlsx"
    ),
    index=False
)

ResultsTable.to_csv(
    os.path.join(
        results_dir,
        "EEGNet_Iterated.csv"
    ),
    index=False
)

with open(
    os.path.join(
        results_dir,
        "EEGNet_Summary.txt"
    ),
    "w"
) as f:

    f.write(
        f"Mean ACC = {mean_acc:.6f}\n"
    )

    f.write(
        f"Std ACC = {std_acc:.6f}\n"
    )

print()
print("Saved.")