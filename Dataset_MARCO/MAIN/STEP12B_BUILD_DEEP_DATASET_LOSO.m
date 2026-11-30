%% =========================================================================
% STEP12B_BUILD_DEEP_DATASET_LOSO
%
% EXPORT X-SONANCE DATASET
%
% Leave-One-Subject-Out (LOSO)
%
% OUTPUT
%
% 0_250/
%   Subj1/
%       EEG_train.mat
%       EEG_test.mat
%
%   Subj2/
%       EEG_train.mat
%       EEG_test.mat
%
% 250_500/
%   Subj1/
%       EEG_train.mat
%       EEG_test.mat
%
%   ...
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

cfgDL.useSubEpochs = false;
cfgDL.t_epoch = 0.5;

cfgDL.useBootStrapData = true;
cfgDL.useBootStrapTrialsAugmentation = false;
cfgDL.BootStrap_N = 50;
cfgDL.BootStrapData_Factor = 2;
cfgDL.BootStrapData_TimeLagged = 0;

cfgDL.overlap_percent = 75;

% Custom time windows, in milliseconds
cfgDL.winT1_ms = [-500];
cfgDL.winT2_ms = [1000];

cfgDL.outputRoot = ...
    fullfile( ...
    projectRoot,...
    'STEP12B_DEEP_DATASET_LOSO_TIMEWINDOWS');

if cfgDL.useSubEpochs
    cfgDL.outputRoot = fullfile(cfgDL.outputRoot,'SUBEPOCH',sprintf('%d_%d',1000*cfgDL.t_epoch,cfgDL.overlap_percent));
end

if cfgDL.useBootStrapTrialsAugmentation
    cfgDL.outputRoot = fullfile(cfgDL.outputRoot,sprintf('BOOTSTRAP_AUGM_FACTOR_%d',cfgDL.BootStrapData_Factor));
end

if cfgDL.useBootStrapData
    cfgDL.outputRoot = fullfile(cfgDL.outputRoot,sprintf('BOOTSTRAP_%d',cfgDL.BootStrap_N));
end

if ~exist(cfgDL.outputRoot,'dir')
    mkdir(cfgDL.outputRoot);
end
%% =========================================================================
% CHECKS
%% =========================================================================
assert(numel(cfgDL.winT1_ms) == numel(cfgDL.winT2_ms), ...
    'winT1_ms and winT2_ms must have the same length');

assert(all(cfgDL.winT2_ms > cfgDL.winT1_ms), ...
    'Every t2 must be greater than the corresponding t1');

nTimeWindows = numel(cfgDL.winT1_ms);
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
fprintf('Time windows : %d\n',nTimeWindows);
fprintf('========================================\n');
%% =========================================================================
% TIME WINDOW LOOP
%% =========================================================================
for iWin = 1:nTimeWindows
    winT1_ms = cfgDL.winT1_ms(iWin);
    winT2_ms = cfgDL.winT2_ms(iWin);

    windowFolderName = sprintf('%d_%d', ...
        winT1_ms, ...
        winT2_ms);

    cfgDL.outputDir = ...
        fullfile( ...
        cfgDL.outputRoot,...
        windowFolderName);

    if ~exist(cfgDL.outputDir,'dir')
        mkdir(cfgDL.outputDir);
    end

    fprintf('\n');
    fprintf('========================================\n');
    fprintf('TIME WINDOW %d / %d\n', ...
        iWin,...
        nTimeWindows);
    fprintf('Window   : [%d %d] ms\n', ...
        winT1_ms,...
        winT2_ms);
    fprintf('Output   : %s\n', ...
        cfgDL.outputDir);
    fprintf('========================================\n');

    %% ---------------------------------------------------------------------
    % SPLIT INFO
    %% ---------------------------------------------------------------------
    SplitInfo = repmat(struct( ...
        'Fold', [], ...
        'TestSubject', '', ...
        'TrainSubjects', {{}}, ...
        'nTrain', [], ...
        'nTest', []), ...
        cfgDL.numSubjects,1);

    %% ---------------------------------------------------------------------
    % LOSO LOOP
    %% ---------------------------------------------------------------------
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

        %% -----------------------------------------------------------------
        % TRAIN / TEST INDICES
        %% -----------------------------------------------------------------
        idxTest = ...
            strcmp({EEG_trials.subjectID}, ...
            testSubject);

        idxTrain = ...
            ~idxTest;

        idxTrainList = find(idxTrain);
        idxTestList = find(idxTest);

        %% -----------------------------------------------------------------
        % BUILD TRAIN
        %% -----------------------------------------------------------------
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

        %% -----------------------------------------------------------------
        % BUILD TEST
        %% -----------------------------------------------------------------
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

        %% -----------------------------------------------------------------
        % TIME WINDOW SELECTION
        %% -----------------------------------------------------------------
        par = struct();
        par.TimeSelect = TimeSelectParams;
        par.TimeSelect.t1 = winT1_ms / 1000;
        par.TimeSelect.t2 = winT2_ms / 1000;
        par.TimeSelect.InField = cfgDL.signal_name;
        par.TimeSelect.OutField = cfgDL.signal_name;
        par.TimeSelect.dt = 1;
        par.exec.funname = {'TimeSelect'};

        EEG_train = run_trials(EEG_train_full,par);
        EEG_test = run_trials(EEG_test_full,par);

        if cfgDL.useSubEpochs

            parEpoch = epochComputeParams();

            parEpoch.InField = cfgDL.signal_name;

            parEpoch.OutField = cfgDL.signal_name;

            parEpoch.fample = EEG_train(1).srate;

            parEpoch.t_epoch = cfgDL.t_epoch;

            parEpoch.overlap_percent = cfgDL.overlap_percent;

            [EEG_train,~] = epochCompute(EEG_train,parEpoch);
            [EEG_test,~] = epochCompute(EEG_test,parEpoch);
            parMulti = struct();
            parMulti.Infield = cfgDL.signal_name;

            EEG_train = multiEEG(EEG_train,parMulti);
            EEG_test = multiEEG(EEG_test,parMulti);
        end
        %% -----------------------------------------------------------------
        % BOOTSTRAP DATA: MEAN-BASED PSEUDO-TRIALS
        %% -----------------------------------------------------------------
        if cfgDL.useBootStrapData

            nTrainOriginal = numel(EEG_train);

            par.BootStrapData = BootStrapDataEvolutionParams;
            par.BootStrapData.N = cfgDL.BootStrap_N;
            par.BootStrapData.InField = cfgDL.signal_name;
            par.BootStrapData.OutField = cfgDL.signal_name;
            par.BootStrapData.TimeLagged = 0;

            [EEG_train,out] = BootStrapDataEvolution(EEG_train,par.BootStrapData);

            nTrainPseudo = out.nPseudo;
            nTrainFinal = numel(EEG_train);

            fprintf('Train trials original : %d\n',nTrainOriginal);
            fprintf('Bootstrap pseudo-trials: %d\n',nTrainPseudo);
            fprintf('Train trials final: %d\n',nTrainFinal);
        end
        %% -----------------------------------------------------------------
        % BOOTSTRAP TRIALS AUGMENTATION
        %% -----------------------------------------------------------------
        if cfgDL.useBootStrapTrialsAugmentation

            nTrainOriginal = numel(EEG_train);

            parBoot = struct();
            parBoot.factor = cfgDL.BootStrapData_Factor;
            parBoot.seed = 1000 + 100*iWin + iSub;
            parBoot.trialType = 'trialType';

            [EEG_train,BootInfo] = BootStrapTrialsAugmentation(EEG_train,parBoot);

            nTrainAugmented = numel(EEG_train);
            nTrainFinal = nTrainOriginal * cfgDL.BootStrapData_Factor;
            fprintf('Train trials original  : %d\n',nTrainOriginal);
            fprintf('Train trials augmented : %d\n',nTrainAugmented);
        else
            nTrainAugmented = nTrainOriginal;
        end
        %% -----------------------------------------------------------------
        % SUMMARY
        %% -----------------------------------------------------------------
        fprintf('Train trials : %d\n', ...
            numel(EEG_train));
        fprintf('Test trials  : %d\n', ...
            numel(EEG_test));
        fprintf('Channels     : %d\n', ...
            size(EEG_train(1).eeg,1));
        fprintf('Samples      : %d\n', ...
            size(EEG_train(1).eeg,2));

        %% -----------------------------------------------------------------
        % OUTPUT DIR
        %% -----------------------------------------------------------------
        foldDir = fullfile( ...
            cfgDL.outputDir,...
            testSubject);

        if ~exist(foldDir,'dir')
            mkdir(foldDir);
        end

        %% -----------------------------------------------------------------
        % SAVE
        %% -----------------------------------------------------------------
        save( ...
            fullfile(foldDir,'EEG_train.mat'), ...
            'EEG_train');

        save( ...
            fullfile(foldDir,'EEG_test.mat'), ...
            'EEG_test');

        %% -----------------------------------------------------------------
        % SPLIT INFO
        %% -----------------------------------------------------------------
        SplitInfo(iSub).Fold = iSub;
        SplitInfo(iSub).TestSubject = testSubject;
        SplitInfo(iSub).TrainSubjects = subjects(~strcmp(subjects,testSubject));
        SplitInfo(iSub).nTrain = numel(EEG_train);
        SplitInfo(iSub).nTest = numel(EEG_test);
        SplitInfo(iSub).nTrainOriginal = nTrainOriginal;
        SplitInfo(iSub).nTrainFinal = numel(EEG_train);
    end

    %% ---------------------------------------------------------------------
    % SAVE SPLIT INFO
    %% ---------------------------------------------------------------------
    save( ...
        fullfile( ...
        cfgDL.outputDir,...
        'STEP12B_LOSO_info.mat'), ...
        'SplitInfo', ...
        'cfgDL');
end
%% =========================================================================
% FINAL SUMMARY
%% =========================================================================
fprintf('\n');
fprintf('========================================\n');
fprintf('STEP12B COMPLETED\n');
fprintf('========================================\n');
fprintf('Subjects exported : %d\n', ...
    cfgDL.numSubjects);
fprintf('Time windows created : %d\n', ...
    nTimeWindows);
fprintf('Output root:\n');
fprintf('%s\n',cfgDL.outputRoot);
fprintf('========================================\n');