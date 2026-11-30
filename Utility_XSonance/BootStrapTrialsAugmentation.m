function [data_trials,out] = BootStrapTrialsAugmentation(data_trials,par)
% BOOTSTRAP TRIAL-LEVEL AUGMENTATION
%
% Ricampiona le trial originali con replacement.
% Il campionamento è stratificato per il campo indicato in par.trialType.
%
% par.factor    : fattore di oversampling, es. 2, 3, 5
% par.seed      : seed opzionale
% par.trialType : campo etichetta, default 'trialType'

if nargin < 2
    par = struct();
end

if ~isfield(par,'factor')
    par.factor = 1;
end

if ~isfield(par,'seed')
    par.seed = [];
end

if ~isfield(par,'trialType')
    par.trialType = 'trialType';
end

if ~isempty(par.seed)
    rng(par.seed,'twister');
end

labels = [data_trials.(par.trialType)];

if iscell(labels)
    classes = unique(labels);
else
    classes = unique(labels);
end

nOriginal = numel(data_trials);
nOut = 0;

BootstrapInfo = struct( ...
    'factor',par.factor, ...
    'seed',par.seed, ...
    'classes',{{}}, ...
    'nOriginal',{{}}, ...
    'nBootstrap',{{}});

for icl = 1:numel(classes)
    cl = classes(icl);

    if iscell(classes)
        idxClass = find(strcmp(labels,cl));
    else
        idxClass = find(labels == cl);
    end

    nClass = numel(idxClass);
    nClassBoot = round(nClass * par.factor);

    idxBoot = idxClass(randi(nClass,[1 nClassBoot]));

    for k = 1:nClassBoot
        iSrc = idxBoot(k);
        nOut = nOut + 1;

        data_trials(nOut) = data_trials(iSrc);

        data_trials(nOut).trialId = nOriginal + nOut;
        data_trials(nOut).OlDtrialId = iSrc;
        data_trials(nOut).bootstrapSourceTrial = iSrc;
        data_trials(nOut).bootstrapClass = cl;
        data_trials(nOut).train = true;
        data_trials(nOut).valid = false;
        data_trials(nOut).test = false;
    end

    BootstrapInfo.classes{icl} = cl;
    BootstrapInfo.nOriginal{icl} = nClass;
    BootstrapInfo.nBootstrap{icl} = nClassBoot;
end

out.BootstrapInfo = BootstrapInfo;
out.nOriginal = nOriginal;
out.nAugmented = nOut;
out.factor = par.factor;
out.classes = classes;
end