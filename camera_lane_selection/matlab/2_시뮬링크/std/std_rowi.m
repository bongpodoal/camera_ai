function item = std_rowi(Q, i)
%#codegen
    item = Q(i, :);
end
