function show_results(stage, varargin)
% SHOW_RESULTS  단계별 결과 이미지를 3x3 (9장) 으로 한 창에 띄운다.
%   show_results                         % 모든 단계를 단계마다 창 하나씩
%   show_results('cand')                 % 한 단계만: rgb | overlay | bev | points | cand | state
%   show_results('state', 'Frames', [3600 3610 3620])   % 번호 지정 (남는 칸은 고르게 채움)
%   show_results('bev', 'Pick', 'random', 'Seed', 3)    % 무작위 9장
%   show_results('cand', 'Save', true)                  % <결과폴더>/_view_cand.png 로도 저장
%   show_results('cand', 'Root', 'D:/결과')            % 결과 폴더 (기본 ~/Desktop/MATLAB/디버깅_결과)
    ip = inputParser; ip.addParameter('Root', fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과')); ip.addParameter('Frames', []);
    ip.addParameter('Pick', 'even'); ip.addParameter('Seed', 1); ip.addParameter('Save', false); ip.parse(varargin{:}); o = ip.Results;
    st = {'rgb', '01_prob', '_rgb.png'; 'overlay', '02_overlay', '.png'; 'bev', '03_bev', '_bev.png'; 'points', '04_points', '_points.png'; 'cand', '05_cand', '_cand.png'; 'state', '06_state', '_state.png'};
    if nargin < 1 || isempty(stage), for s = 1:size(st, 1), if isfolder(fullfile(o.Root, st{s, 2})), show_results(st{s, 1}, varargin{:}); end, end, return; end
    s = find(strcmpi(st(:, 1), stage)); if isempty(s), error('단계 이름: %s', strjoin(st(:, 1)', ' | ')); end
    d = fullfile(o.Root, st{s, 2}); f = dir(fullfile(d, ['*' st{s, 3}])); f = f(~startsWith({f.name}, '_'));
    fr = sort(cellfun(@(x) str2double(regexp(x, '^\d+', 'match', 'once')), {f.name})); fr = fr(~isnan(fr));
    if isempty(fr), error('결과가 없습니다: %s', d); end
    pick = intersect(o.Frames, fr, 'stable'); rest = setdiff(fr, pick); k = 9 - numel(pick);
    if k > 0 && ~isempty(rest)
        if strcmpi(o.Pick, 'random'), rng(o.Seed); rest = rest(sort(randperm(numel(rest), min(k, numel(rest))))); else, rest = rest(unique(round(linspace(1, numel(rest), min(k, numel(rest)))))); end
        pick = [pick(:)' rest(:)'];
    end
    fg = figure('Name', sprintf('%s (%s)', stage, d), 'Color', 'w', 'Position', [50 50 1500 900]); try, theme(fg, 'light'); catch, end, t = tiledlayout(3, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
    for i = 1:min(9, numel(pick))
        nexttile; imshow(imread(fullfile(d, sprintf('%06d%s', pick(i), st{s, 3})))); title(sprintf('%d', pick(i)));
    end
    title(t, sprintf('%s · %d장 중 %d장', stage, numel(fr), min(9, numel(pick))));
    if o.Save, exportgraphics(fg, fullfile(o.Root, sprintf('_view_%s.png', stage))); end
end
