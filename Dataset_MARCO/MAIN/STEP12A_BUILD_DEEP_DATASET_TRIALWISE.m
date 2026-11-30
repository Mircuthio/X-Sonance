%% =========================================================================
% STEP12A_BUILD_DEEP_DATASET_TRIALWISE
%
% EXPORT X-SONANCE DATASET
%
% 10 HOLDOUT ITERATIONS x CUSTOM TIME WINDOWS
%
% OUTPUT
%
% <windowFolder>/
%   Iter_01/
%     EEG_train.mat
%     EEG_test.mat
%
%   Iter_02/
%     EEG_train.mat
%     EEG_test.mat
%
%   ...
%
%   Iter_10/
%     EEG_train.mat
%     EEG_test.mat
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

% Time windows to export
cfgDL.winT1_ms = [-500];
cfgDL.winT2_ms = [1000];
cfgDL.nWindows = numel(cfgDL.winT1_ms);

cfgDL.randomSeed = 10;
cfgDL.testRatio = 0.20;
cfgDL.nIter = 10;

% Sub-epoching
cfgDL.useSubEpochs = false;
cfgDL.t_epoch = 0.5;
cfgDL.overlap_percent = 75;

% Mean-based bootstrap pseudo-trials
cfgDL.useBootStrapData = false;
cfgDL.BootStrap_N = 50;
cfgDL.BootStrapData_TimeLagged = 0;

% Trial-level augmentation
cfgDL.useBootStrapTrialsAugmentation = true;
cfgDL.BootStrapData_Factor = 2;

% Output root
cfgDL.outputRoot = ...
    fullfile( ...
    projectRoot,...
    'STEP12A_DEEP_DATASET_ITERATION_TIMEWINDOWS_CUSTOM');

% ---------------------------------------------------------------------------
% OUTPUT SUBFOLDERS: same logic as STEP12B
% ---------------------------------------------------------------------------
if cfgDL.useSubEpochs
    cfgDL.outputRoot = fullfile(cfgDL.outputRoot, ...
        'SUBEPOCH', ...
        sprintf('%d_%d', ...
        1000*cfgDL.t_epoch, ...
        cfgDL.overlap_percent));
end

if cfgDL.useBootStrapTrialsAugmentation
    cfgDL.outputRoot = fullfile(cfgDL.outputRoot, ...
        sprintf('BOOTSTRAP_AUGM_FACTOR_%d', ...
        cfgDL.BootStrapData_Factor));
end

if cfgDL.useBootStrapData
    cfgDL.outputRoot = fullfile(cfgDL.outputRoot, ...
        sprintf('BOOTSTRAP_MEAN_N_%d', ...
        cfgDL.BootStrap_N));
end

if ~exist(cfgDL.outputRoot,'dir')
    mkdir(cfgDL.outputRoot);
end

%% =========================================================================
% BUILD CUSTOM TIME WINDOWS
%% =========================================================================
assert(numel(cfgDL.winT1_ms) == numel(cfgDL.winT2_ms), ...
    'winT1_ms and winT2_ms must have the same length');

assert(all(cfgDL.winT2_ms > cfgDL.winT1_ms), ...
    'Every t2 must be greater than the corresponding t1');

nTimeWindows = numel(cfgDL.winT1_ms);

timeWindows = repmat(struct( ...
    'windowId', [], ...
    't1', [], ...
    't2', [], ...
    'duration_ms', [], ...
    'label', ''), ...
    nTimeWindows, 1);

for iWin = 1:nTimeWindows
    timeWindows(iWin).windowId = iWin;
    timeWindows(iWin).t1 = ...
        cfgDL.winT1_ms(iWin) / 1000;
    timeWindows(iWin).t2 = ...
        cfgDL.winT2_ms(iWin) / 1000;
    timeWindows(iWin).duration_ms = ...
        cfgDL.winT2_ms(iWin) - cfgDL.winT1_ms(iWin);
    timeWindows(iWin).label = ...
        sprintf('W%02d_[%d_%d]ms', ...
        iWin, ...
        cfgDL.winT1_ms(iWin), ...
        cfgDL.winT2_ms(iWin));
end

cfgDL.timeWindows = timeWindows;
cfgDL.nTimeWindows = nTimeWindows;

%% =========================================================================
% TRIALS
%% =========================================================================
EEG_trials = ...
    NSA_Dataset.trials;

Y = ...
    [EEG_trials.trialType]';

%% =========================================================================
% SPLIT INFO
%% =========================================================================
nSplitInfo = cfgDL.nIter * nTimeWindows;

SplitInfo = repmat(struct( ...
    'Iteration', [], ...
    'WindowId', [], ...
    'WindowFolder', '', ...
    'WindowLabel', '', ...
    't1', [], ...
    't2', [], ...
    'idxTrain', [], ...
    'idxTest', [], ...
    'nTrainOriginal', [], ...
    'nTrainFinal', [], ...
    'nTest', []), ...
    nSplitInfo, 1);

%% =========================================================================
% ITERATIVE HOLDOUT SPLITS
%% =========================================================================
for iIter = 1:cfgDL.nIter

    fprintf('\n');
    fprintf('========================================\n');
    fprintf('ITERATION %d / %d\n', ...
        iIter,...
        cfgDL.nIter);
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
    % CUSTOM TIME WINDOWS
    %% ---------------------------------------------------------------------
    for iWin = 1:cfgDL.nTimeWindows

        fprintf('\n');
        fprintf('Window %d / %d : %s\n', ...
            iWin,...
            cfgDL.nTimeWindows,...
            timeWindows(iWin).label);

        % -----------------------------------------------------------------
        % TIME SELECTION
        % -----------------------------------------------------------------
        par = struct();
        par.TimeSelect = TimeSelectParams;
        par.TimeSelect.t1 = ...
            timeWindows(iWin).t1;
        par.TimeSelect.t2 = ...
            timeWindows(iWin).t2;
        par.TimeSelect.InField = ...
            cfgDL.signal_name;
        par.TimeSelect.OutField = ...
            cfgDL.signal_name;
        par.TimeSelect.dt = 1;
        par.exec.funname = {'TimeSelect'};

        EEG_train = run_trials(EEG_train_full,par);
        EEG_test = run_trials(EEG_test_full,par);

        % -----------------------------------------------------------------
        % SUB-EPOCHING
        % -----------------------------------------------------------------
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

        % -----------------------------------------------------------------
        % BOOTSTRAP DATA: MEAN-BASED PSEUDO-TRIALS
        % -----------------------------------------------------------------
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

        % -----------------------------------------------------------------
        % BOOTSTRAP TRIALS AUGMENTATION
        % -----------------------------------------------------------------
        if cfgDL.useBootStrapTrialsAugmentation

            nTrainOriginal = numel(EEG_train);

            parBoot = struct();
            parBoot.factor = cfgDL.BootStrapData_Factor;
            parBoot.seed = 1000 + 100*iIter + iWin;
            parBoot.trialType = 'trialType';

            [EEG_train,BootInfo] = ...
                BootStrapTrialsAugmentation(EEG_train,parBoot);

            nTrainFinal = numel(EEG_train);

            fprintf('Train trials original  : %d\n',nTrainOriginal);
            fprintf('Train trials augmented : %d\n',nTrainFinal);
        end

        % -----------------------------------------------------------------
        % SUMMARY
        % -----------------------------------------------------------------
        fprintf('Train trials : %d\n', ...
            numel(EEG_train));

        fprintf('Test trials  : %d\n', ...
            numel(EEG_test));

        fprintf('Channels     : %d\n', ...
            size(EEG_train(1).eeg,1));

        fprintf('Samples      : %d\n', ...
            size(EEG_train(1).eeg,2));

        % -----------------------------------------------------------------
        % OUTPUT DIRECTORIES
        % -----------------------------------------------------------------
        windowFolder = sprintf('%d_%d', ...
            cfgDL.winT1_ms(iWin), ...
            cfgDL.winT2_ms(iWin));

        windowDir = fullfile( ...
            cfgDL.outputRoot, ...
            windowFolder);

        if ~exist(windowDir,'dir')
            mkdir(windowDir);
        end

        iterDir = fullfile( ...
            windowDir, ...
            sprintf('Iter_%02d',iIter));

        if ~exist(iterDir,'dir')
            mkdir(iterDir);
        end

        % -----------------------------------------------------------------
        % SAVE
        % -----------------------------------------------------------------
        trainFile = fullfile( ...
            iterDir, ...
            'EEG_train.mat');

        testFile = fullfile( ...
            iterDir, ...
            'EEG_test.mat');

        save(trainFile,'EEG_train');
        save(testFile,'EEG_test');

        % -----------------------------------------------------------------
        % SPLIT INFO
        % -----------------------------------------------------------------
        splitIndex = ...
            (iIter - 1) * cfgDL.nTimeWindows + iWin;

        SplitInfo(splitIndex).Iteration = ...
            iIter;

        SplitInfo(splitIndex).WindowId = ...
            iWin;

        SplitInfo(splitIndex).WindowFolder = ...
            windowFolder;

        SplitInfo(splitIndex).WindowLabel = ...
            timeWindows(iWin).label;

        SplitInfo(splitIndex).t1 = ...
            timeWindows(iWin).t1;

        SplitInfo(splitIndex).t2 = ...
            timeWindows(iWin).t2;

        SplitInfo(splitIndex).idxTrain = ...
            idxTrain;

        SplitInfo(splitIndex).idxTest = ...
            idxTest;

        SplitInfo(splitIndex).nTrainOriginal = ...
            nTrainOriginal;

        SplitInfo(splitIndex).nTrainFinal = ...
            numel(EEG_train);

        SplitInfo(splitIndex).nTest = ...
            sum(idxTest);
    end
end

%% =========================================================================
% SAVE SPLIT INFO
%% =========================================================================
save( ...
    fullfile( ...
    cfgDL.outputRoot,...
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
    cfgDL.nIter);
fprintf('Created %d custom time windows per iteration\n', ...
    cfgDL.nTimeWindows);
fprintf('Output directory:\n');
fprintf('%s\n', ...
    cfgDL.outputRoot);
fprintf('========================================\n');