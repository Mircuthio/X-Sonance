function par = BootStrapDataEvolutionParams(parSource)
par.exec = true;
par.ifclass = true;
par.InField = 'eeg';
par.OutField = 'eeg';
par.P = 95;
par.N = 50;
par.TimeLagged = 0;

try
    fnames = fieldnames(parSource);
    for i = 1:length(fnames)
        par.(fnames{i}) = parSource.(fnames{i});
    end
catch
end
end