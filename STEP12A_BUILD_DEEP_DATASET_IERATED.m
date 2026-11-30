%% =========================================================================
% STEP12A_BUILD_DEEP_DATASET_ITERATION
%
% EXPORT X-SONANCE DATASET
%
% OUTPUT
%
% Iter_01/EEG_train.mat
% Iter_01/EEG_test.mat
%
% ...
%
% Iter_10/EEG_train.mat
% Iter_10/EEG_test.mat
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

cfgDL.numIterations = 10;

cfgDL.testRatio = 0.20;

rng(cfgDL.randomSeed);

cfgDL.outputDir = ...
    fullfile( ...
    projectRoot,...
    'STEP12A_DEEP_DATASET_ITERATION');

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
% ITERATIVE HOLDOUT SPLITS
%% =========================================================================

SplitInfo = struct( ...
    'Iteration', {}, ...
    'idxTrain', {}, ...
    'idxTest', {}, ...
    'nTrain', {}, ...
    'nTest', {});

for iIter = 1:cfgDL.numIterations

    fprintf('\n');
    fprintf('========================================\n');
    fprintf('ITERATION %d / %d\n', ...
        iIter,...
        cfgDL.numIterations);
    fprintf('========================================\n');

    rng(cfgDL.randomSeed + iIter - 1);

    %% ---------------------------------------------------------------------
    % HOLDOUT
    %% ---------------------------------------------------------------------

    cv = cvpartition( ...
        Y,...
        'HoldOut',...
        cfgDL.testRatio);

    idxTrain = training(cv);

    idxTest = test(cv);

    idxTrainList = find(idxTrain);

    idxTestList = find(idxTest);

    %% ---------------------------------------------------------------------
    % ITERATION DIRECTORY
    %% ---------------------------------------------------------------------

    iterDir = fullfile( ...
        cfgDL.outputDir,...
        sprintf('Iter_%02d',iIter));

    if ~exist(iterDir,'dir')
        mkdir(iterDir);
    end

    %% ---------------------------------------------------------------------
    % BUILD TRAIN
    %% ---------------------------------------------------------------------

    EEG_train = EEG_trials(idxTrain);

    for iTr = 1:numel(EEG_train)

        EEG_train(iTr).trialId = iTr;

        EEG_train(iTr).events = [];

        EEG_train(iTr).time_oldeeg = ...
            EEG_train(iTr).timeeeg;

        EEG_train(iTr).nEpoch = 1;

        EEG_train(iTr).OlDtrialId = ...
            idxTrainList(iTr);

        EEG_train(iTr).train = true;

        EEG_train(iTr).test = false;

        EEG_train(iTr).label_full.Cue = ...
            EEG_train(iTr).trialType;

        EEG_train(iTr).label_full.time = ...
            EEG_train(iTr).timeeeg;

        EEG_train(iTr).label_full.Condition = ...
            EEG_train(iTr).trialName;

    end

    %% ---------------------------------------------------------------------
    % BUILD TEST
    %% ---------------------------------------------------------------------

    EEG_test = EEG_trials(idxTest);

    for iTr = 1:numel(EEG_test)

        EEG_test(iTr).trialId = iTr;

        EEG_test(iTr).events = [];

        EEG_test(iTr).time_oldeeg = ...
            EEG_test(iTr).timeeeg;

        EEG_test(iTr).nEpoch = 1;

        EEG_test(iTr).OlDtrialId = ...
            idxTestList(iTr);

        EEG_test(iTr).train = false;

        EEG_test(iTr).test = true;

        EEG_test(iTr).label_full.Cue = ...
            EEG_test(iTr).trialType;

        EEG_test(iTr).label_full.time = ...
            EEG_test(iTr).timeeeg;

        EEG_test(iTr).label_full.Condition = ...
            EEG_test(iTr).trialName;

    end

    %% ---------------------------------------------------------------------
    % SUMMARY
    %% ---------------------------------------------------------------------

    fprintf('Train trials : %d\n', ...
        numel(EEG_train));

    fprintf('Test trials  : %d\n', ...
        numel(EEG_test));

    fprintf('Channels     : %d\n', ...
        size(EEG_train(1).eeg,1));

    fprintf('Samples      : %d\n', ...
        size(EEG_train(1).eeg,2));

    %% ---------------------------------------------------------------------
    % SAVE DATASET
    %% ---------------------------------------------------------------------

    save( ...
        fullfile(iterDir,...
        'EEG_train.mat'),...
        'EEG_train');

    save( ...
        fullfile(iterDir,...
        'EEG_test.mat'),...
        'EEG_test');

    %% ---------------------------------------------------------------------
    % STORE SPLIT INFO
    %% ---------------------------------------------------------------------

    SplitInfo(iIter).Iteration = ...
        iIter;

    SplitInfo(iIter).idxTrain = ...
        idxTrain;

    SplitInfo(iIter).idxTest = ...
        idxTest;

    SplitInfo(iIter).nTrain = ...
        sum(idxTrain);

    SplitInfo(iIter).nTest = ...
        sum(idxTest);

end

%% =========================================================================
% SAVE SPLIT INFO
%% =========================================================================

save( ...
    fullfile( ...
    cfgDL.outputDir,...
    'STEP12A_split_info.mat'),...
    'SplitInfo',...
    'cfgDL');

%% =========================================================================
% FINAL SUMMARY
%% =========================================================================

fprintf('\n');
fprintf('========================================\n');
fprintf('STEP12A COMPLETED\n');
fprintf('========================================\n');

fprintf('Created %d iterations\n', ...
    cfgDL.numIterations);

fprintf('Output directory:\n');
fprintf('%s\n', ...
    cfgDL.outputDir);

fprintf('========================================\n');