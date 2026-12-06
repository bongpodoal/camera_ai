function p = std_fit(X, Y)
%#codegen
    c = polyfit(X(:), Y(:), 3); p = [c(4) c(3) c(2) c(1)];
end
