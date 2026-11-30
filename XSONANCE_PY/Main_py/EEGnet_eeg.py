# EEG-Net for EEG signals
# Deep-Net for EEG signals


import os
import sys


# Add the parent directory to the system path
sys.path.append(os.path.abspath(os.path.join('..')))


import torch
import numpy as np


from data import DatasetEEG, DatasetEEGTorch, TrialEEG
from helpers.model_utils import plot_training_metrics, count_model_parameters, train_model
# from data.preprocessing import normalize_signals, crop_signals


from torch.utils.data import DataLoader


from models import EEGNet


# Comandi inseriti da me
import random
from scipy.io import loadmat

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    confusion_matrix,
    matthews_corrcoef
)



def EEGnet_process(train_mat_path,test_mat_path,num_channels,fs,num_classes,F1=8,F2=16,kernel1=64,kernel2=16,pool1=4,pool2=8,dropout=0.5):
    # Fissare RNG di PyTorch
    torch.manual_seed(10)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(10)
        torch.cuda.manual_seed_all(10)


    # Fissare RNG di NumPy
    np.random.seed(10)


    # Fissare RNG di Python (random)
    random.seed(10)
  
    # Carica il file Train .mat
    mat_data = loadmat(train_mat_path)
    train_data = mat_data['EEG_train']

    train_data = train_data.squeeze()

    trials_list = []


    for i in range(len(train_data)):
        eeg_data = train_data[i]['eeg']
        trial_type = int(np.asarray(train_data[i]['trialType']).squeeze()) - 1
        time_eeg = np.asarray(train_data[i]['timeeeg']).squeeze()
        trial = TrialEEG(eeg_signals=eeg_data, label=trial_type, timepoints=time_eeg)
        trials_list.append(trial)


    info = {'sampling_frequency': 250, 'subject': 1, 'session': 'A'}
    dataset_bci_train = DatasetEEG(trials_list, info=info)


    # Carica il file Test .mat
    mat_data = loadmat(test_mat_path)
    test_data = mat_data['EEG_test'].squeeze()

    trials_list = []


    for i in range(len(test_data)):
        eeg_data = test_data[i]['eeg']
        trial_type = int(np.asarray(test_data[i]['trialType']).squeeze()) - 1
        time_eeg = np.asarray(test_data[i]['timeeeg']).squeeze()        
        trial = TrialEEG(eeg_signals=eeg_data, label=trial_type, timepoints=time_eeg)
        trials_list.append(trial)


    dataset_bci_test = DatasetEEG(trials_list, info=info)


    # Altre caratteristiche dei dati che serviranno successivamente
    fs = int(fs)
    channels = int(num_channels)
    num_timepoints = dataset_bci_train.num_timepoints


    dataset_training, dataset_validation = dataset_bci_train.split_dataset(validation_size=0.2)


    print(dataset_training)
    print(dataset_validation)
    

    dataset_training_pytorch = DatasetEEGTorch(dataset_training)
    dataset_validation_pytorch = DatasetEEGTorch(dataset_validation)
    dataset_test_pytorch = DatasetEEGTorch(dataset_bci_test)


    # Se è presente la GPU sfrutto quella e sposto i dataset
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device)


    dataset_training_pytorch.to_device(device)
    dataset_validation_pytorch.to_device(device)
    dataset_test_pytorch.to_device(device)


    # Creo i dataloader
    batch_size = 32
    dataloader_training = DataLoader(dataset_training_pytorch, batch_size=batch_size, shuffle=True)
    dataloader_validation = DataLoader(dataset_validation_pytorch, batch_size=batch_size, shuffle=False)
    dataloader_test = DataLoader(dataset_test_pytorch, batch_size=batch_size, shuffle=False)


    model = EEGNet(num_classes=int(num_classes),channels=channels,
                   F1=F1,
                   F2=F2,
                   kernel1=kernel1,
                   kernel2=kernel2,
                   pool1=pool1,
                   pool2=pool2,
                   dropout=dropout)
    model.to(device)
    
    # Ottimizzatore
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    
    # Faccio il training e ottengo la storia di tutte le metriche
    metrics = train_model(model, optimizer, dataloader_training, dataloader_validation, epochs=50)
    
    # Plot risultati del training
    # plot_training_metrics(metrics)
    
    # Setto il modello in modalità eval (non training)
    model.eval()
    
    # Inizializzo liste per predizioni e label reali
    y_true_all = []
    y_pred_all = []
    
    # Ciclo sul test set
    with torch.no_grad():

        for i, batch in enumerate(dataloader_test):

            x, y = batch

            y_pred = model.predict(x)

            y_true_all.append(y.detach().cpu().numpy())
            y_pred_all.append(y_pred.detach().cpu().numpy())

    y_true = np.concatenate(y_true_all)
    y_pred = np.concatenate(y_pred_all)

    # Calcolo le metriche
    accuracy = accuracy_score(y_true, y_pred)
    balanced_accuracy = balanced_accuracy_score(y_true, y_pred)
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

    # Results dictionary
    results = {
        "accuracy": accuracy,
        "balanced_accuracy": balanced_accuracy,
        "f1_macro": f1_macro,
        "f1_weighted": f1_weighted,
        "mcc": mcc,
        "confusion_matrix": conf_mat,
        "y_true": y_true,
        "y_pred": y_pred,
        "n_test": len(y_true)
    }

    return results

# ==========================================================
# WITHIN SUBJECT VERSION
# ==========================================================
def EEGnet_process_trials(
        trials_train,
        trials_test,
        num_channels,
        fs,
        num_classes,
        F1=8,
        F2=16,
        kernel1=64,
        kernel2=16,
        pool1=4,
        pool2=8,
        dropout=0.5):

    torch.manual_seed(10)

    if torch.cuda.is_available():
        torch.cuda.manual_seed(10)
        torch.cuda.manual_seed_all(10)

    np.random.seed(10)
    random.seed(10)

    info = {
        'sampling_frequency': int(fs),
        'subject': 1,
        'session': 'A'
    }

    dataset_bci_train = DatasetEEG(
        trials_train,
        info=info
    )

    dataset_bci_test = DatasetEEG(
        trials_test,
        info=info
    )

    channels = int(num_channels)

    dataset_training, dataset_validation = \
        dataset_bci_train.split_dataset(
            validation_size=0.2
        )

    dataset_training_pytorch = \
        DatasetEEGTorch(dataset_training)

    dataset_validation_pytorch = \
        DatasetEEGTorch(dataset_validation)

    dataset_test_pytorch = \
        DatasetEEGTorch(dataset_bci_test)

    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )

    dataset_training_pytorch.to_device(device)
    dataset_validation_pytorch.to_device(device)
    dataset_test_pytorch.to_device(device)

    batch_size = 32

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

    model = EEGNet(

        num_classes=int(num_classes),
        channels=channels,

        F1=F1,
        F2=F2,

        kernel1=kernel1,
        kernel2=kernel2,

        pool1=pool1,
        pool2=pool2,

        dropout=dropout
    )

    model.to(device)

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001
    )

    metrics = train_model(
        model,
        optimizer,
        dataloader_training,
        dataloader_validation,
        epochs=50
    )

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

    results = {

        "accuracy": accuracy,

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
