# LanePost.msg — 노드3 lane_post_node 출력: 나의 후처리 (좌·우 차선 C0~C3 후처리 -> 중앙선 -> 진행 경로). 후속 노드가 구독.
# 차량 좌표 X 전방 / Y 좌측 [m].  다항식 [c0 c1 c2 c3] : Y = c0 + c1 X + c2 X^2 + c3 X^3.  값이 없으면 NaN.
# 계산 = post/lane_post_entry.m (MATLAB Coder 생성 C++).  입력 = /lane/state (lane_msgs/LaneState, T7 스테이트머신 출력)
std_msgs/Header header      # 입력 LaneState 의 header 를 그대로 복사 (시간표·frame_id 유지)
bool valid                  # false 면 나머지 값은 쓰지 말 것 (입력 LaneState.valid 가 false 인 프레임: 후처리를 부르지 않음)
int32 frame                 # 프레임 번호 (= 입력 LaneState.frame). valid=false 면 -1
string status               # 종합 상태 "Good" / "Normal" / "Bad"  (valid=false 면 빈 문자열 "")
                            #   Good   : 왼쪽·오른쪽 상태가 모두 H 또는 L
                            #   Normal : 한쪽이라도 가상 차선(V_H·V_L), 또는 그 밖 (한쪽만 X, 양쪽 X 가 아직 1~2프레임째)
                            #   Bad    : 왼쪽·오른쪽이 모두 X 인 프레임이 3프레임 이상 연속
float64[4] left             # 최종 왼쪽 차선 [c0 c1 c2 c3]. 상태 X(lost) 면 NaN
float64[4] right            # 최종 오른쪽 차선
uint8 status_l              # 차선 상태: 0 X(lost) · 1 H(실측) · 2 L(유지) · 3 V_H(가상, 반대쪽 H 기준) · 4 V_L(가상, 반대쪽 L 기준)
uint8 status_r
float64 score_l             # 차선 점수 0~10 (0 = lost)
float64 score_r
float64 dt                  # 이번 프레임 간격 [s] (dt_from_stamp=false 면 프레임 번호 차이 x 0.2 s)
float64[4] center           # 중앙선 [c0 c1 c2 c3] (좌우 단순 평균)
uint8 center_state          # 0 lost · 1 both · 2 left_only · 3 right_only
float64 center_score        # min(score_l, score_r)
bool center_valid           # 좌우 H/H 이고 점수 10
float64[4] path             # 최종 진행 경로 [c0 c1 c2 c3] (없으면 NaN, 직진 보정이면 모두 0). 유효 X 범위 3.5 ~ path_xmax
float64[4] path_raw         # 속도·시작점 제한 전 경로
uint8 path_state            # 0 없음 · 1 유효 · 2 유지 · 3 직진 보정 · 4 H 차선 확정
float64 path_age            # 유지 경과 [s]
float64 path_xmax           # 경로 유효 최대 X [m] (기본 7)
bool path_valid             # 유효 규칙(R2: 좌우 상태가 모두 H·V_H·V_L) 만족
uint8 path_cat              # 1 H/H · 2 V_H · 3 V_L · 4 L · 5 H 확정 · 0 유효 아님
bool slewed                 # 경로 속도 제한(1 m/s)이 걸림
bool c0lim                  # 경로 시작점(C0) 제한이 걸림
float32 proc_ms             # 노드3 처리 시간 [ms]
# 2026-12-03 후보정 (lane_postcorr.hpp, 후처리 입구 = lane_post_entry 호출 직전, 12-02 에 lane_state_node 에 있던 것을 옮김)
#   보정 전 값 = /lane/state tl·tr (스테이트머신 출력 그대로)
uint8 road_mode             # 0 직선 · 1 곡선 (후보정 꺼짐이면 0)
float64 road_c1             # 판정에 쓴 C1 (판정 안 함이면 NaN)
uint8 hold_l                # 왼쪽 C0 안정화: 0 입력 그대로 · 1 유지 차선 출력 · 2 이번에 새 차선으로 갱신
uint8 hold_r                # 오른쪽 (같은 코드)
float64[4] tl_in            # 후처리에 실제로 넣은 왼쪽 차선 (후보정 후, 꺼짐이면 /lane/state tl 과 같음)
float64[4] tr_in            # 후처리에 실제로 넣은 오른쪽 차선
