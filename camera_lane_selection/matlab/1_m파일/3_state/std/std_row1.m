function [item, f] = std_row1(Q)
%#codegen
    item = Q(1, :); f = Q(1, 1);
end
