function v = std_lnv(l)
%#codegen
% 선 구조체 → 9원소 벡터
    v = [double(l.v) l.p l.xr l.conf l.id];
end
