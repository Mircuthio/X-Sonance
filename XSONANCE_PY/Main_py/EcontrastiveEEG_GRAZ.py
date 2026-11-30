
# EcontrastiveEEG for EEG signals

import os
import sys

# Add the parent directory to the system path
sys.path.append(os.path.abspath(os.path.join('..')))

import torch
import numpy as np

from torch import nn
from matplotlib import pyplot as plt

from data import DatasetEEG, DatasetEEGTorch, TrialEEG
from helpers.model_utils import plot_training_metrics, count_model_parameters, train_model
from helpers.visualization import plot_latent_trajectories_3d, plot_latents_3d
# from data.preprocessing import normalize_signals, crop_signals

from torch.utils.data import DataLoader
from data.preprocessing import normalize_signals

from data import DataLoaderContrastive, SamplerDiscrete, SamplerContinuousGaussian
from models import EncoderInfoNCE
# from helpers.model_utils import model_summary
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.neighbors import KNeighborsClassifier as KNN
from sklearn.model_selection import RandomizedSearchCV
from sklearn.metrics import accuracy_score as accuracy, confusion_matrix
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score

# Comandi inseriti da me
import random
from scipy.io import loadmat

def Econtrastive_processGRAZ(train_mat_path, test_mat_path,num_channels,fs,num_classes):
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
    trials_train_list = []

    for i in range(len(train_data)):
        # Estrai i dati EEG
        eeg_data = train_data['eeg'][i, 0]
        time_eeg = train_data['timeeeg'][i, 0].squeeze()
        # Controlla se 'label_full' esiste e processa i dati di conseguenza
        if 'label_full' in train_data.dtype.names:  # Verifica se il campo 'label_full' esiste
            label_full_struct = train_data['label_full'][i, 0]
            cue = int(label_full_struct['Cue'][0, 0]) - 1
            timefull = label_full_struct['time'][0,0].squeeze() # Estrarre il vettore time
            time = int(timefull[-1])
            condition = label_full_struct['Condition'][0][0].item()
            # Crea un dizionario per 'label_full'
            label_full = {'Cue': cue, 'Time': time, 'Condition': condition}
        else:
            # Se 'label_full' non esiste, utilizza 'trialType' come etichetta
            label_full = int(train_data['trialType'][i, 0]) - 1
    
        # Crea un oggetto TrialEEG
        train_list = TrialEEG(eeg_signals=eeg_data, label=label_full, timepoints=time_eeg)
        trials_train_list.append(train_list)

    dataset_bci_train = DatasetEEG(trials_train_list)

    # Carica il file Test .mat
    mat_data = loadmat(test_mat_path)
    test_data = mat_data['EEG_test']
    trials_test_list = []

    for i in range(len(test_data)):
        eeg_data = test_data['eeg'][i, 0]
        time_eeg = test_data['timeeeg'][i, 0].squeeze()
        if 'label_full' in test_data.dtype.names:  # Verifica se il campo 'label_full' esiste
            label_full_struct = test_data['label_full'][i, 0]
            cue = int(label_full_struct['Cue'][0, 0]) - 1
            timefull = label_full_struct['time'][0,0].squeeze() # Estrarre il vettore time
            time = int(timefull[-1])
            condition = label_full_struct['Condition'][0][0].item()
            # Crea un dizionario per 'label_full'
            label_full = {'Cue': cue, 'Time': time, 'Condition': condition}
        else:
            # Se 'label_full' non esiste, utilizza 'trialType' come etichetta
            label_full = int(test_data['trialType'][i, 0]) - 1

        test_list = TrialEEG(eeg_signals=eeg_data, label=label_full, timepoints=time_eeg)
        trials_test_list.append(test_list)

    dataset_bci_test = DatasetEEG(trials_test_list)

    # Altre caratteristiche dei dati che serviranno successivamente
    fs = int(fs)
    num_channels = int(num_channels)
    num_timepoints = dataset_bci_train.num_timepoints

    # dataset_training, dataset_validation = dataset_bci_train.split_dataset(validation_size=0)
    
    print(dataset_bci_train)
    # print(dataset_validation)
    
    dataset_training_pytorch = DatasetEEGTorch(dataset_bci_train)
    # dataset_validation_pytorch = DatasetEEGTorch(dataset_validation)
    dataset_test_pytorch = DatasetEEGTorch(dataset_bci_test)

    # Se è presente la GPU sfrutto quella e sposto i dataset
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device)

    dataset_training_pytorch.to_device(device)
    # dataset_validation_pytorch.to_device(device)
    dataset_test_pytorch.to_device(device)

    sampler_1 = SamplerDiscrete(dataset_training_pytorch.labels['Cue'])
    sampler_2 = SamplerContinuousGaussian(dataset_training_pytorch.labels['Time'], std=0.3)
    sampler_3 = SamplerDiscrete(dataset_training_pytorch.labels['Condition'])
    
    samplers = {'Cue': sampler_1, 'Time': sampler_2, 'Condition': sampler_3}
    dataloader = DataLoaderContrastive(dataset_training_pytorch, samplers=samplers, batch_size=256, batches_per_epoch=10)

    latent_dim = 3
    data_dim  = int(num_channels*dataset_training_pytorch.num_timepoints)
    F1, F2 = 16, 32
    
    # L'input è di tipo (batch_size, 1, num_channels, num_timepoints)
    # Lo processo in maniera molto semplice facendo una convoluzione temporale
    # e poi unendo i vari canali tra loro
    layers =  nn.Sequential(
                nn.Conv2d(1, F1, kernel_size=(1, 64), padding=(0,31), bias=False), # First temporal convolution
                # nn.Conv2d(1, F1, kernel_size=(1, 16), padding=(0,8), bias=False), # First temporal convolution
                nn.BatchNorm2d(F1),
                nn.Conv2d(F1, F2, kernel_size=(num_channels, 1), bias=False, groups=F1), # Depthwise convolution
                nn.BatchNorm2d(F2),
                nn.ELU(),
                nn.AvgPool2d(kernel_size=(1,4)),
                # nn.AvgPool2d(kernel_size=(1,2)),
                nn.Dropout(0.5),
                nn.Conv2d(F2, F2, kernel_size=(1, 16), bias=False, groups=F2),  # Separable = Depthwise + Pointwise
                # nn.Conv2d(F2, F2, kernel_size=(1, 4), bias=False, groups=F2),        
                nn.Conv2d(F2, F2, kernel_size=(1, 1), bias=False),              # Separable = Depthwise + Pointwise
                nn.BatchNorm2d(F2),
                nn.ELU(),
                nn.AvgPool2d(kernel_size=(1, 8)),
                # nn.AvgPool2d(kernel_size=(1,4)),
                nn.Dropout(0.5),
                nn.Flatten(),
                nn.LazyLinear(latent_dim)
            )
    model = EncoderInfoNCE(layers=layers, temperature=1, train_temperature=True)
    model.to(device)
    print(f'Il modello ha {count_model_parameters(model)} parametri')
    # Ottimizzatore
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-4)
    
    # Faccio il training e zottengo la storia di tutte le metriche
    metrics = train_model(model, optimizer, dataloader, epochs=200)
    
    model.eval()

    with torch.no_grad():
        # Passa tutti i dati di test nel modello per ottenere le feature
        features_test = model(dataset_test_pytorch.eeg_signals.to(device))
        features_test = features_test.cpu().numpy()  # Converti in NumPy per l'SVC

    # sampler_1Test = SamplerDiscrete(dataset_test_pytorch.labels['Cue'])
    # sampler_2Test = SamplerContinuousGaussian(dataset_test_pytorch.labels['Time'], std=0.3)
    # sampler_3Test = SamplerDiscrete(dataset_test_pytorch.labels['Condition'])
    # 
    # samplers = {'Cue': sampler_1Test, 'Time': sampler_2Test, 'Condition': sampler_3Test}
    # dataloader_test = DataLoaderContrastive(dataset_test_pytorch, samplers=samplers, batch_size=512, batches_per_epoch=10)
    # 



    labels = dataset_test_pytorch.labels['Cue'].cpu().detach().numpy()

    # Dividi le feature e le label del test set
    X_train_svc, X_test_svc, y_train_svc, y_test_svc = train_test_split(
        features_test, labels, test_size=0.5, random_state=10
    )


    # Estraggo segnali e labels dal dataset di test
    # features = dataset_test_pytorch.eeg_signals.squeeze().detach().cpu().numpy()
    # features = np.reshape(features, (dataset_test_pytorch.num_trials, -1))
    # labels_test = dataloader_test.labels['Cue']
    
    # Imposto una randomsearch per la scelta dei parametri del modello
    cv = StratifiedKFold(5, shuffle=True, random_state=10)
    n_iter_search = 100

    # # SVC
    param_dist = {'C': [1.0, 10.0, 100.0],
          'kernel': ['linear', 'rbf', 'poly', 'sigmoid'],
          'degree': [2,3,4],
          'gamma':['scale', 'auto']}

    svc = SVC()
    random_searchSVC = RandomizedSearchCV(svc, param_distributions=param_dist,
                                      n_iter=n_iter_search, cv=cv, n_jobs=1, 
                                      return_train_score=True, random_state=10)

    # model_svc = SVC(random_state=10)
    # model_svc.fit(X_train_svc, y_train_svc)
    # accuracySVC = model_svc.score(X_test_svc, y_test_svc)
    trained_modelSVC = random_searchSVC.fit(X_train_svc,y_train_svc)
    y_predSVC = random_searchSVC.predict(X_test_svc)
    accuracySVC = accuracy_score(y_test_svc, y_predSVC)
    precisionSVC, recallSVC, fscoreSVC = precision_recall_fscore_support(
        y_test_svc, y_predSVC, average='macro'
    )[:3]


    # # LDA
    param_dist = {'solver': ['svd', 'lsqr', 'eigen']}
    lda = LDA()
    random_searchLDA = RandomizedSearchCV(lda, param_distributions=param_dist,
                                      n_iter=n_iter_search, cv=cv, n_jobs=1, 
                                      return_train_score=True, random_state=10)
        
    trained_modelLDA = random_searchLDA.fit(X_train_svc,y_train_svc)
    y_predLDA = random_searchLDA.predict(X_test_svc)
    accuracyLDA = accuracy_score(y_test_svc, y_predLDA)
    precisionLDA, recallLDA, fscoreLDA= precision_recall_fscore_support(
        y_test_svc, y_predLDA, average='macro'
    )[:3]

    # # KNN
    param_dist = {
        'n_neighbors': list(range(1, 21)),
        'weights': ['uniform', 'distance'],
        'algorithm': ['ball_tree', 'kd_tree', 'brute', 'auto']
    }

    knn = KNN()
    random_searchKNN = RandomizedSearchCV(knn, param_distributions=param_dist,
                                      n_iter=n_iter_search, cv=cv, n_jobs=1, 
                                      return_train_score=True, random_state=10)
        
    trained_modelKNN = random_searchKNN.fit(X_train_svc,y_train_svc)
    y_predKNN = random_searchKNN.predict(X_test_svc)
    accuracyKNN = accuracy_score(y_test_svc, y_predKNN)
    precisionKNN, recallKNN, fscoreKNN = precision_recall_fscore_support(
        y_test_svc, y_predKNN, average='macro'
    )[:3]

    results = {
        "SVC": {
            "accuracy": accuracySVC,
            "precision": precisionSVC,
            "recall": recallSVC,
            "fscore": fscoreSVC
        },
        "LDA": {
            "accuracy": accuracyLDA,
            "precision": precisionLDA,
            "recall": recallLDA,
            "fscore": fscoreLDA
        },
        "KNN": {
            "accuracy": accuracyKNN,
            "precision": precisionKNN,
            "recall": recallKNN,
            "fscore": fscoreKNN
        }
    }
    
    # Restituisci i risultati
    return results
