# 노드1 출력: 차선 후보 (왼쪽 → 오른쪽 순, 최대 8개). 차량 좌표 X 전방 / Y 좌측 [m]
std_msgs/Header header
uint32 frame        # 입력 프레임 번호(seq)
uint8 n_cand        # 후보 수 0~8
float64[32] cand_p  # [k*4 + j] = 후보 k 의 계수 a_j  (Y = a0 + a1 X + a2 X^2 + a3 X^3)
float64[16] cand_xr # [k*2 + 0] = X 최소, [k*2 + 1] = X 최대
float64[8] cand_conf
float32 proc_ms     # 노드1 처리 시간 (확률맵 수신 후 후보 발행까지)
