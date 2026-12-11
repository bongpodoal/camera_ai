function in = lp_in_init()
% LP_IN_INIT  입력 묶음 inb(LP_In 버스)의 기본값. 차트가 매 프레임 처음에 불러 쓴다 (NaN 이 든 구조체를 상수 매개변수로 두면 코드 생성이 안 되므로, 초기값은 0 으로 두고 NaN 은 여기서 채운다).
    in = struct('frame', 0, 'dtIn', NaN, 'srcL', 0, 'srcR', 0, 'tl', nan(1, 4), 'tr', nan(1, 4), 'W', 3.5, 'speed', NaN, 'yaw', NaN, 'road', 0);
end
