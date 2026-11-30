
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

def EEGnet_process(train_mat_path, test_mat_path,num_channels,fs,num_classes):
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

    print(type(train_data))
    print(train_data.shape)
    print(train_data.dtype)

    train_data = train_data.squeeze()
    print(train_data.shape)
    print(type(train_data[0]))
    print(train_data.dtype)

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
    print("TEST")
    print(test_data.shape)
    print(type(test_data[0]))
    print(test_data.dtype)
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

    model = EEGNet(num_classes=int(num_classes), channels=channels)
    model.to(device)
    print(f'Il modello ha {count_model_parameters(model)} parametri')

    # Ottimizzatore
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    
    # Faccio il training e ottengo la storia di tutte le metriche
    metrics = train_model(model, optimizer, dataloader_training, dataloader_validation, epochs=50)
    
    # Plot risultati del training
    # plot_training_metrics(metrics)
    
    # Setto il modello in modalità eval (non training)
    model.eval()
    
    # Inizializzo per accumulare poi in ogni batch
    accuracy = 0
    
    # Ciclo sul test set
    for i, batch in enumerate(dataloader_test):
    
        x, y = batch
        y_pred = model.predict(x)
    
        # Calcolo l'accuratezza
        accuracy += torch.sum(y_pred == y).item()
    
    accuracy /= len(dataloader_test.dataset)
    
    return accuracy