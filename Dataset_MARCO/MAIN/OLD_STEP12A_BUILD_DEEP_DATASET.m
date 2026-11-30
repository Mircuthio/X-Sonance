%% =========================================================================
% STEP12A_BUILD_DEEP_DATASET
%
% EXPORT X-SONANCE DATASET
%
% OUTPUT
%
% EEG_train.mat
% EEG_test.mat
%
% Compatible with:
%
% EEGNet
% DeepNet
% DeepNetCONV
% EEGNetImproved
% EEGNetMultiscale
%
% Contrastive
% InfoNCE
%
% LSTM
% LSTM Attention
%
% VAE
%
%% =========================================================================

clear
close all
clc

%% =========================================================================
% LOAD
%% =========================================================================

projectRoot = ...
    'C:\Users\mirco\Desktop\X-SONANCE\Dataset_MARCO';

load(fullfile( ...
    projectRoot,...
    'STEP11A_NSA_DATASET',...
    'NSA_Dataset.mat'));

%% =========================================================================
% CONFIG
%% =========================================================================

cfgDL = struct();

cfgDL.randomSeed = 10;

rng(cfgDL.randomSeed);

cfgDL.testRatio = 0.20;

cfgDL.outputDir = ...
    fullfile( ...
    projectRoot,...
    'STEP12A_DEEP_DATASET');

if ~exist(cfgDL.outputDir,'dir')
    mkdir(cfgDL.outputDir);
end

%% =========================================================================
% TRIALS
%% =========================================================================

EEG_trials = ...
    NSA_Dataset.trials;

Y = ...
    [EEG_trials.trialType]';

%% =========================================================================
% HOLDOUT
%% =========================================================================

cv = cvpartition( ...
    Y,...
    'HoldOut',...
    cfgDL.testRatio);

idxTrain = ...
    training(cv);

idxTest = ...
    test(cv);

%% =========================================================================
% BUILD TRAIN
%% =========================================================================

EEG_train = EEG_trials(idxTrain);

for iTr = 1:length(EEG_train)

    EEG_train(iTr).trialId = iTr;

    EEG_train(iTr).events = [];

    EEG_train(iTr).time_oldeeg = ...
        EEG_train(iTr).timeeeg;

    EEG_train(iTr).nEpoch = 1;

    EEG_train(iTr).OlDtrialId = iTr;

    EEG_train(iTr).train = true;
    EEG_train(iTr).test = false;

    EEG_train(iTr).label_full.Cue = ...
        EEG_train(iTr).trialType;

    EEG_train(iTr).label_full.time = ...
        EEG_train(iTr).timeeeg;

    EEG_train(iTr).label_full.Condition = ...
        EEG_train(iTr).trialName;

end

%% =========================================================================
% BUILD TEST
%% =========================================================================

EEG_test = EEG_trials(idxTest);

for iTr = 1:length(EEG_test)

    EEG_test(iTr).trialId = iTr;

    EEG_test(iTr).events = [];

    EEG_test(iTr).time_oldeeg = ...
        EEG_test(iTr).timeeeg;

    EEG_test(iTr).nEpoch = 1;

    EEG_test(iTr).OlDtrialId = iTr;

    EEG_test(iTr).train = false;
    EEG_test(iTr).test = true;

    EEG_test(iTr).label_full.Cue = ...
        EEG_test(iTr).trialType;

    EEG_test(iTr).label_full.time = ...
        EEG_test(iTr).timeeeg;

    EEG_test(iTr).label_full.Condition = ...
        EEG_test(iTr).trialName;

end

%% =========================================================================
% SUMMARY
%% =========================================================================

fprintf('\n');

fprintf('========================================\n');
fprintf('DEEP DATASET EXPORT\n');
fprintf('========================================\n');

fprintf('Train trials : %d\n', ...
    numel(EEG_train));

fprintf('Test trials  : %d\n', ...
    numel(EEG_test));

fprintf('Channels     : %d\n', ...
    size(EEG_train(1).eeg,1));

fprintf('Samples      : %d\n', ...
    size(EEG_train(1).eeg,2));

fprintf('========================================\n');

%% =========================================================================
% SAVE
%% =========================================================================

save( ...
    fullfile( ...
    cfgDL.outputDir,...
    'EEG_train.mat'),...
    'EEG_train');

save( ...
    fullfile( ...
    cfgDL.outputDir,...
    'EEG_test.mat'),...
    'EEG_test');

fprintf('\n');
fprintf('STEP12A COMPLETED\n');
fprintf('\n');