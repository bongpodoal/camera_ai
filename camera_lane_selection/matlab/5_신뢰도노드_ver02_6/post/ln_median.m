function m = ln_median(x, n)
%#codegen
% LN_MEDIAN  x 의 앞 n 개의 중앙값 = median(x(1:n)). 배열 크기가 바뀌지 않게 20칸 고정으로 정렬. 값은 유한해야 함
t = inf(20, 1);
for k = 1:20
    if k <= n, t(k) = x(k); end
end
t = sort(t);
h = floor(n / 2);
if mod(n, 2) == 1
    m = t(h + 1);
else
    a = t(h); b = t(h + 1);
    if (a < 0) ~= (b < 0)           % MATLAB median 과 같은 평균 방식
        m = (a + b) / 2;
    else
        m = a + (b - a) / 2;
    end
end
end
