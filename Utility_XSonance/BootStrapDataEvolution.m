function [data_trials,out] = BootStrapDataEvolution(data_trials,par)
% BOOTSTRAPDATAEVOLUTION
%
% Genera pseudo-trial bootstrap della media di classe e le aggiunge
% alle trial originali.
%
% OUTPUT
%   data_trials : trial originali + pseudo-trial bootstrap
%   out.data_trials : trial originali
%   out.pseudo_trials : pseudo-trial bootstrap
%   out.nOriginal : numero di trial originali
%   out.nPseudo : numero di pseudo-trial
%
% Richiede:
%   par.exec
%   par.ifclass
%   par.InField
%   par.OutField
%   par.P
%   par.N
%   par.TimeLagged
%
% Esempio:
%   [EEG_train,out] = BootStrapDataEvolution(EEG_train,par);

execinfo = par.exec;

if ~isempty(execinfo)
    t = tic;
    fprintf('Function: %s ',mfilename);
end

OutField = par.OutField;
InField = par.InField;

try
    trialTypes = par.trialType;
catch
    trialTypes = [data_trials.trialType];
end

trialNames = {data_trials.trialName};
[classes,ord] = unique(trialTypes);
trialNames = trialNames(ord);

nClasses = length(classes);
ifclass = par.ifclass;
P = par.P;
nBootSamples = par.N;

nOriginal = numel(data_trials);
nPseudoTotal = nBootSamples * nClasses;

alpha = (1-P/100);

% ---------------------------------------------------------------------------
% Initialize pseudo-trials using the first original trial as template
% This preserves all original fields.
% ---------------------------------------------------------------------------
pseudo_trials = repmat(data_trials(1),nPseudoTotal,1);

iclend = 0;

for icl = 1:nClasses

    cl = classes(icl);
    icl_idx = trialTypes == cl;

    dat = cat(3,data_trials(icl_idx).(InField));
    [nChannels,nTimes,~] = size(dat);

    iclstart = iclend + 1;
    iclend = nBootSamples * icl;
    icls = iclstart:iclend;

    % Initialize pseudo-trial signal and metadata
    for iSample = 1:nBootSamples
        iNew = icls(iSample);

        pseudo_trials(iNew,1).(OutField) = nan(nChannels,nTimes);
        pseudo_trials(iNew,1).(['time' OutField]) = ...
            data_trials(1).(['time' InField]);

        pseudo_trials(iNew,1).trialName = trialNames{icl};
        pseudo_trials(iNew,1).trialType = cl;
        pseudo_trials(iNew,1).trialId = nOriginal + iNew;
        pseudo_trials(iNew,1).OlDtrialId = NaN;
        pseudo_trials(iNew,1).bootstrapPseudoTrial = true;
        pseudo_trials(iNew,1).train = true;
        pseudo_trials(iNew,1).valid = false;
        pseudo_trials(iNew,1).test = false;
    end

    % Optional time-lagged augmentation before bootstrap
    if par.TimeLagged
        tmpdat = dat;

        for ilag = 1:par.TimeLagged
            adddat = tmpdat;
            adddat(:,1:(end-ilag),:) = tmpdat(:,(1+ilag):end,:);
            dat = cat(3,dat,adddat);

            adddat = tmpdat;
            adddat(:,(1+ilag):end,:) = tmpdat(:,1:(end-ilag),:);
            dat = cat(3,dat,adddat);
        end
    end

    % Bootstrap the mean for each channel and time point
    for iChannel = 1:nChannels

        if nTimes == 1
            data_channel = squeeze(dat(iChannel,:,:));
        else
            data_channel = squeeze(dat(iChannel,:,:))';
        end

        channelBootsVals = nan(nBootSamples,nTimes);

        for iTime = 1:nTimes
            [~,channelBootsValsTime] = bootci( ...
                nBootSamples, ...
                {@mean,data_channel(:,iTime)}, ...
                'alpha',alpha);

            channelBootsVals(:,iTime) = channelBootsValsTime;
        end

        for iSample = 1:nBootSamples
            pseudo_trials(icls(iSample),1).(OutField)(iChannel,:) = ...
                channelBootsVals(iSample,:);
        end
    end
end

% ---------------------------------------------------------------------------
% Add bootstrap pseudo-trials to the original trials
% ---------------------------------------------------------------------------

% Add bootstrapPseudoTrial field to original trials
for i = 1:nOriginal
    data_trials(i).bootstrapPseudoTrial = false;
end

if ifclass
    out.data_trials = data_trials;
    out.pseudo_trials = pseudo_trials;

    data_trials = [data_trials,pseudo_trials'];
else
    out.pseudo_trials = pseudo_trials;
end

out.nOriginal = nOriginal;
out.nPseudo = nPseudoTotal;
out.nFinal = numel(data_trials);
out.classes = classes;

if ~isempty(execinfo)
    out.exectime = toc(t);
    fprintf('| Time Elapsed: %.2f s\n',out.exectime);
end
end