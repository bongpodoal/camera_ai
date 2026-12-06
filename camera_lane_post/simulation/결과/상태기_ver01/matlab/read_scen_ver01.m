function T = read_scen_ver01(S)
%READ_SCEN_VER01  data/RGB시나리오_프레임별_ver01.csv 읽기 (글자 열은 string)
fn = fullfile(S.data, 'RGB시나리오_프레임별_ver01.csv');
opts = detectImportOptions(fn, 'Encoding', 'UTF-8', 'VariableNamingRule', 'preserve');
opts = setvartype(opts, {'sid', 'cls', 'name', 'transition', 'pair', 'condition'}, 'string');
T = readtable(fn, opts);
end
