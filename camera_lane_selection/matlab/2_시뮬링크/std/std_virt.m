function [V, h] = std_virt(pr, h0, sg, F, Wprev, cfg) %#ok<INUSL>
%#codegen
% 가상 차선 (11-25 단순화): 한쪽 차선이 소실되면 반대쪽 실측 선 F 의 모양(기울기·곡률)을 그대로 따르고,
%   시작점(a0)만 이전 차로 폭 Wprev 만큼 옮긴다.  sg = +1 왼쪽, -1 오른쪽.  (pr·h0·cfg 는 블록 연결 유지용, 쓰지 않음)
    V = F; V.p(1) = F.p(1) + sg * Wprev; V.id = 0; h = 0;
end
