function [valid_d, tl_v, tr_v, cp, xr, cf] = input_adapter(valid, tl, tr, candP, candXr, candConf)
% 앞단(P2 후보 검출 · P3 T7) 출력의 배열 모양을 노드 안 계산에 맞춤. 값은 바꾸지 않음
%   candP : 8x4 (P2 출력 그대로) 또는 후보별 a0~a3 로 편 32x1
%   candXr: 8x2 (P2 출력 그대로) 또는 후보별 시작·끝으로 편 16x1
valid_d = double(valid);
tl_v = reshape(tl, 4, 1);
tr_v = reshape(tr, 4, 1);
cp = reshape(candP.', 32, 1);
xr = reshape(candXr.', 16, 1);
cf = reshape(candConf, 8, 1);
end
