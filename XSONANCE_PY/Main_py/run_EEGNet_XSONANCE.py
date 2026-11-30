# ============================================================================
# STEP12B_RUN_EEGNET_TRIALWISE
#
# X-SONANCE
#
# EEGNET TRIALWISE
# ============================================================================

import os
import sys
import random
import numpy as np
import torch

# ============================================================================
# ROOT PATH
# ============================================================================

ROOT = r"C:\Users\mirco\Desktop\X-SONANCE\XSONANCE_PY"

sys.path.append(ROOT)

# ============================================================================
# IMPORT
# ============================================================================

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
# DATASET
# ============================================================================

project_root = \
    r"C:\Users\mirco\Desktop\X-SONANCE\Dataset_MARCO"

dataset_dir = os.path.join(
    project_root,
    "STEP12A_DEEP_DATASET"
)

train_file = os.path.join(
    dataset_dir,
    "EEG_train.mat"
)

test_file = os.path.join(
    dataset_dir,
    "EEG_test.mat"
)

# ============================================================================
# PARAMETERS
# ============================================================================

NUM_CHANNELS = 64

FSAMPLE = 250

NUM_CLASSES = 2

# ============================================================================
# INFO
# ============================================================================

print()
print("========================================")
print("X-SONANCE EEGNET")
print("========================================")

print("Train file:")
print(train_file)

print()

print("Test file:")
print(test_file)

print()

print("Channels:", NUM_CHANNELS)
print("Fs:", FSAMPLE)
print("Classes:", NUM_CLASSES)

print()

print("Torch:", torch.__version__)

print("CUDA:", torch.cuda.is_available())

print("========================================")

# ============================================================================
# RUN
# ============================================================================

accuracy = EEGnet_process(
    train_file,
    test_file,
    NUM_CHANNELS,
    FSAMPLE,
    NUM_CLASSES
)

# ============================================================================
# RESULTS
# ============================================================================

print()
print("========================================")
print("EEGNET RESULTS")
print("========================================")
print("Accuracy =", accuracy)
print("========================================")

# ============================================================================
# SAVE
# ============================================================================

results_dir = os.path.join(
    project_root,
    "STEP12B_RUN_EEGNET_TRIALWISE"
)

os.makedirs(results_dir, exist_ok=True)

with open(
    os.path.join(
        results_dir,
        "EEGNet_Result.txt"
    ),
    "w"
) as f:

    f.write(
        f"Accuracy = {accuracy}\n"
    )

print()
print("Saved")

