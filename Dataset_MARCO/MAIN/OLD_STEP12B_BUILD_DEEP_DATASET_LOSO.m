%% =========================================================================
% STEP12B_BUILD_DEEP_DATASET_LOSO
%
% EXPORT X-SONANCE DATASET
%
% Leave-One-Subject-Out (LOSO)
%
% OUTPUT
%
% Subj1/
%   EEG_train.mat
%   EEG_test.mat
%
% Subj2/
%   EEG_train.mat
%   EEG_test.mat
%
% ...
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

cfgDL.signal_name = 'eeg';

% Best temporal window from Temporal Accuracy Mapping

cfgDL.winT1_ms = 250;
cfgDL.winT2_ms = 500;

cfgDL.outputDir = ...
    fullfile( ...
    projectRoot,...
    'STEP12B_DEEP_DATASET_LOSO_250_500');

if ~exist(cfgDL.outputDir,'dir')
    mkdir(cfgDL.outputDir);
end

%% =========================================================================
% TRIALS
%% =========================================================================

EEG_trials = NSA_Dataset.trials;

%% =========================================================================
% SUBJECT LIST
%% =========================================================================

subjects = unique({EEG_trials.subjectID});
fprintf('\nTrials per subject\n');

for i = 1:numel(subjects)

    nTrials = sum(strcmp({EEG_trials.subjectID},subjects{i}));

    fprintf('%s --> %d trials\n', ...
        subjects{i}, ...
        nTrials);

end
cfgDL.subjects = subjects;
cfgDL.numSubjects = numel(subjects);

fprintf('\n');
fprintf('========================================\n');
fprintf('LOSO DATASET CREATION\n');
fprintf('========================================\n');
fprintf('Subjects : %d\n',cfgDL.numSubjects);
fprintf('Window   : [%d %d] ms\n', ...
    cfgDL.winT1_ms,...
    cfgDL.winT2_ms);
fprintf('========================================\n');

%% =========================================================================
% SPLIT INFO
%% =========================================================================

SplitInfo = repmat(struct( ...
    'Fold', [], ...
    'TestSubject', '', ...
    'TrainSubjects', {{}}, ...
    'nTrain', [], ...
    'nTest', []), ...
    cfgDL.numSubjects,1);

%% =========================================================================
% LOSO LOOP
%% =========================================================================

for iSub = 1:cfgDL.numSubjects

    testSubject = subjects{iSub};

    fprintf('\n');
    fprintf('========================================\n');
    fprintf('FOLD %d / %d\n', ...
        iSub,...
        cfgDL.numSubjects);
    fprintf('TEST SUBJECT : %s\n', ...
        testSubject);
    fprintf('========================================\n');

    %% ---------------------------------------------------------------------
    % TRAIN / TEST INDICES
    %% ---------------------------------------------------------------------

    idxTest = ...
        strcmp({EEG_trials.subjectID}, ...
        testSubject);

    idxTrain = ...
        ~idxTest;

    idxTrainList = find(idxTrain);
    idxTestList = find(idxTest);

    %% ---------------------------------------------------------------------
    % BUILD TRAIN
    %% ---------------------------------------------------------------------

    EEG_train_full = EEG_trials(idxTrain);

    for iTr = 1:numel(EEG_train_full)

        EEG_train_full(iTr).trialId = iTr;

        EEG_train_full(iTr).events = [];

        EEG_train_full(iTr).time_oldeeg = ...
            EEG_train_full(iTr).timeeeg;

        EEG_train_full(iTr).nEpoch = 1;

        EEG_train_full(iTr).OlDtrialId = ...
            idxTrainList(iTr);

        EEG_train_full(iTr).train = true;
        EEG_train_full(iTr).test = false;

        EEG_train_full(iTr).label_full.Cue = ...
            EEG_train_full(iTr).trialType;

        EEG_train_full(iTr).label_full.time = ...
            EEG_train_full(iTr).timeeeg;

        EEG_train_full(iTr).label_full.Condition = ...
            EEG_train_full(iTr).trialName;

    end

    %% ---------------------------------------------------------------------
    % BUILD TEST
    %% ---------------------------------------------------------------------

    EEG_test_full = EEG_trials(idxTest);

    for iTr = 1:numel(EEG_test_full)

        EEG_test_full(iTr).trialId = iTr;

        EEG_test_full(iTr).events = [];

        EEG_test_full(iTr).time_oldeeg = ...
            EEG_test_full(iTr).timeeeg;

        EEG_test_full(iTr).nEpoch = 1;

        EEG_test_full(iTr).OlDtrialId = ...
            idxTestList(iTr);

        EEG_test_full(iTr).train = false;
        EEG_test_full(iTr).test = true;

        EEG_test_full(iTr).label_full.Cue = ...
            EEG_test_full(iTr).trialType;

        EEG_test_full(iTr).label_full.time = ...
            EEG_test_full(iTr).timeeeg;

        EEG_test_full(iTr).label_full.Condition = ...
            EEG_test_full(iTr).trialName;

    end

    %% ---------------------------------------------------------------------
    % TIME WINDOW SELECTION
    %% ---------------------------------------------------------------------

    par = struct();

    par.TimeSelect = TimeSelectParams;

    par.TimeSelect.t1 = cfgDL.winT1_ms / 1000;
    par.TimeSelect.t2 = cfgDL.winT2_ms / 1000;

    par.TimeSelect.InField = cfgDL.signal_name;
    par.TimeSelect.OutField = cfgDL.signal_name;

    par.TimeSelect.dt = 1;

    par.exec.funname = {'TimeSelect'};

    EEG_train = run_trials(EEG_train_full,par);
    EEG_test = run_trials(EEG_test_full,par);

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
    % OUTPUT DIR
    %% ---------------------------------------------------------------------

    foldDir = fullfile( ...
        cfgDL.outputDir,...
        testSubject);

    if ~exist(foldDir,'dir')
        mkdir(foldDir);
    end

    %% ---------------------------------------------------------------------
    % SAVE
    %% ---------------------------------------------------------------------

    save( ...
        fullfile(foldDir,'EEG_train.mat'), ...
        'EEG_train');

    save( ...
        fullfile(foldDir,'EEG_test.mat'), ...
        'EEG_test');

    %% ---------------------------------------------------------------------
    % SPLIT INFO
    %% ---------------------------------------------------------------------

    SplitInfo(iSub).Fold = iSub;

    SplitInfo(iSub).TestSubject = ...
        testSubject;

    SplitInfo(iSub).TrainSubjects = ...
        subjects(~strcmp(subjects,testSubject));

    SplitInfo(iSub).nTrain = ...
        numel(EEG_train);

    SplitInfo(iSub).nTest = ...
        numel(EEG_test);

end

%% =========================================================================
% SAVE SPLIT INFO
%% =========================================================================

save( ...
    fullfile( ...
    cfgDL.outputDir,...
    'STEP12B_LOSO_info.mat'), ...
    'SplitInfo', ...
    'cfgDL');

%% =========================================================================
% FINAL SUMMARY
%% =========================================================================

fprintf('\n');
fprintf('========================================\n');
fprintf('STEP12B COMPLETED\n');
fprintf('========================================\n');
fprintf('Subjects exported : %d\n', ...
    cfgDL.numSubjects);
fprintf('Window            : [%d %d] ms\n', ...
    cfgDL.winT1_ms,...
    cfgDL.winT2_ms);
fprintf('Output directory:\n');
fprintf('%s\n',cfgDL.outputDir);
fprintf('========================================\n');