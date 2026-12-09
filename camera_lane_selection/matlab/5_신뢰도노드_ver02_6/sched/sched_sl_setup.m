function sched_sl_setup()
% SCHED_SL_SETUP  차선 필터 차트가 쓰는 버스 객체 · 초기값 · 설정(Pl)을 기본 작업공간에 만듦 (모델의 PreLoadFcn · InitFcn 이 부름)
%   11-25 모델의 lp_sl_setup / sm_sl_setup 에서 차선 필터 몫만 가져온 것. 설정값은 sched_params
    Sl0 = lane_filter_init_cg(); Wk0 = sm_work_init(); In0 = lp_in_init(); Pl0 = sched_params();
    mk_('LP_Sl', Sl0); mk_('SM_Wk', Wk0); mk_('LP_In', In0); mk_('LP_Pl', Pl0);
    % NaN/Inf 가 든 구조체는 상수 초기값이 될 수 없어 0 으로 두고, 실제 값은 차트가 채움
    put_('LP_Sl0', nan0_(Sl0), 'Bus: LP_Sl'); put_('SM_Wk0', nan0_(Wk0), 'Bus: SM_Wk'); put_('LP_In0', nan0_(In0), 'Bus: LP_In');
    put_('Pl', Pl0, 'Bus: LP_Pl');
end

function mk_(name, s)
    f = fieldnames(s); els = Simulink.BusElement.empty(0, numel(f));
    for i = 1:numel(f)
        e = Simulink.BusElement; e.Name = f{i}; v = s.(f{i});
        if islogical(v), e.DataType = 'boolean'; else, e.DataType = 'double'; end
        e.Dimensions = size(v); if isscalar(v), e.Dimensions = 1; end
        els(i) = e;
    end
    b = Simulink.Bus; b.Elements = els; assignin('base', name, b);
end

function put_(name, v, dt)
    p = Simulink.Parameter(v); p.DataType = dt; assignin('base', name, p);
end

function s = nan0_(s)
    f = fieldnames(s);
    for i = 1:numel(f)
        v = s.(f{i});
        if isstruct(v), s.(f{i}) = nan0_(v); elseif isfloat(v), v(~isfinite(v)) = 0; s.(f{i}) = v; end
    end
end
