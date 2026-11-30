# ============================================================================
# SHALLOW-NET FOR EEG SIGNALS
# ============================================================================


import os
import sys
import random


import numpy as np
import torch


from scipy.io import loadmat


from torch.utils.data import DataLoader


from data import (
    DatasetEEG,
    DatasetEEGTorch,
    TrialEEG
)


from models import ShallowNet


from helpers.model_utils import (
    count_model_parameters,
    train_model
)


from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    confusion_matrix,
    matthews_corrcoef
)


# ============================================================================
# ROOT
# ============================================================================


ROOT = r"C:\Users\mirco\Desktop\X-SONANCE\XSONANCE_PY"


sys.path.append(ROOT)


# ============================================================================
# SHALLOWNET PROCESS
# ============================================================================


def ShallowNet_process(
        train_mat_path,
        test_mat_path,
        num_channels,
        fs,
        num_classes,
        filters=40,
        kernel_length=13,
        pool_length=35,
        pool_stride=7,
        dropout=0.5,
        epochs=200,
        batch_size=32):


    # ------------------------------------------------------------------
    # RANDOM SEED
    # ------------------------------------------------------------------


    torch.manual_seed(10)


    if torch.cuda.is_available():
        torch.cuda.manual_seed(10)
        torch.cuda.manual_seed_all(10)


    np.random.seed(10)
    random.seed(10)


    # ------------------------------------------------------------------
    # TRAIN DATA
    # ------------------------------------------------------------------


    mat_data = loadmat(train_mat_path)


    train_data = mat_data["EEG_train"]
    train_data = train_data.squeeze()


    trials_list = []


    for i in range(len(train_data)):


        eeg_data = train_data[i]["eeg"]


        trial_type = int(
            np.asarray(
                train_data[i]["trialType"]
            ).squeeze()
        ) - 1


        time_eeg = np.asarray(
            train_data[i]["timeeeg"]
        ).squeeze()


        trial = TrialEEG(
            eeg_signals=eeg_data,
            label=trial_type,
            timepoints=time_eeg
        )


        trials_list.append(trial)


    info = {
        "sampling_frequency": int(fs),
        "subject": 1,
        "session": "A"
    }


    dataset_bci_train = DatasetEEG(
        trials_list,
        info=info
    )


    # ------------------------------------------------------------------
    # TEST DATA
    # ------------------------------------------------------------------


    mat_data = loadmat(test_mat_path)


    test_data = mat_data["EEG_test"]
    test_data = test_data.squeeze()


    trials_list = []


    for i in range(len(test_data)):


        eeg_data = test_data[i]["eeg"]


        trial_type = int(
            np.asarray(
                test_data[i]["trialType"]
            ).squeeze()
        ) - 1


        time_eeg = np.asarray(
            test_data[i]["timeeeg"]
        ).squeeze()


        trial = TrialEEG(
            eeg_signals=eeg_data,
            label=trial_type,
            timepoints=time_eeg
        )


        trials_list.append(trial)


    dataset_bci_test = DatasetEEG(
        trials_list,
        info=info
    )


    # ------------------------------------------------------------------
    # TRAIN / VALIDATION SPLIT
    # ------------------------------------------------------------------


    channels = int(num_channels)


    dataset_training, dataset_validation = \
        dataset_bci_train.split_dataset(
            validation_size=0.2
        )


    print(dataset_training)
    print(dataset_validation)


    # ------------------------------------------------------------------
    # TORCH DATASETS
    # ------------------------------------------------------------------


    dataset_training_pytorch = \
        DatasetEEGTorch(dataset_training)


    dataset_validation_pytorch = \
        DatasetEEGTorch(dataset_validation)


    dataset_test_pytorch = \
        DatasetEEGTorch(dataset_bci_test)


    # ------------------------------------------------------------------
    # DEVICE
    # ------------------------------------------------------------------


    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )


    print(device)


    dataset_training_pytorch.to_device(device)
    dataset_validation_pytorch.to_device(device)
    dataset_test_pytorch.to_device(device)


    # ------------------------------------------------------------------
    # DATALOADER
    # ------------------------------------------------------------------


    dataloader_training = DataLoader(
        dataset_training_pytorch,
        batch_size=batch_size,
        shuffle=True
    )


    dataloader_validation = DataLoader(
        dataset_validation_pytorch,
        batch_size=batch_size,
        shuffle=False
    )


    dataloader_test = DataLoader(
        dataset_test_pytorch,
        batch_size=batch_size,
        shuffle=False
    )


    # ------------------------------------------------------------------
    # MODEL
    # ------------------------------------------------------------------


    model = ShallowNet(
        num_classes=int(num_classes),
        channels=channels,
        filters=filters,
        kernel_length=kernel_length,
        pool_length=pool_length,
        pool_stride=pool_stride, 
        dropout=dropout
    )


    model.to(device)


    print(
        f"Model parameters = "
        f"{count_model_parameters(model)}"
    )


    # ------------------------------------------------------------------
    # OPTIMIZER
    # ------------------------------------------------------------------


    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001
    )


    # ------------------------------------------------------------------
    # TRAIN
    # ------------------------------------------------------------------


    metrics = train_model(
        model,
        optimizer,
        dataloader_training,
        dataloader_validation,
        epochs=epochs
    )


    # ------------------------------------------------------------------
    # TEST
    # ------------------------------------------------------------------


    model.eval()


    y_true_all = []
    y_pred_all = []


    with torch.no_grad():


        for batch in dataloader_test:


            x, y = batch


            y_pred = model.predict(x)


            y_true_all.append(
                y.detach().cpu().numpy()
            )


            y_pred_all.append(
                y_pred.detach().cpu().numpy()
            )


    y_true = np.concatenate(y_true_all)
    y_pred = np.concatenate(y_pred_all)


    # ------------------------------------------------------------------
    # METRICS
    # ------------------------------------------------------------------


    accuracy = accuracy_score(
        y_true,
        y_pred
    )


    balanced_accuracy = balanced_accuracy_score(
        y_true,
        y_pred
    )


    f1_macro = f1_score(
        y_true,
        y_pred,
        average="macro"
    )


    f1_weighted = f1_score(
        y_true,
        y_pred,
        average="weighted"
    )


    mcc = matthews_corrcoef(
        y_true,
        y_pred
    )


    conf_mat = confusion_matrix(
        y_true,
        y_pred,
        labels=list(range(num_classes))
    )


    # ------------------------------------------------------------------
    # RESULTS
    # ------------------------------------------------------------------


    results = {


        "accuracy":
            accuracy,


        "balanced_accuracy":
            balanced_accuracy,


        "f1_macro":
            f1_macro,


        "f1_weighted":
            f1_weighted,


        "mcc":
            mcc,


        "confusion_matrix":
            conf_mat,


        "y_true":
            y_true,


        "y_pred":
            y_pred,


        "n_test":
            len(y_true)
    }


    return results