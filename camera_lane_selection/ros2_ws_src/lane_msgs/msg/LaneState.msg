# 노드2 출력 (스테이트머신): 후속 노드가 구독
std_msgs/Header header
bool valid          # false 면 확정 전이므로 나머지 값은 쓰지 말 것 (MinRun 1 이라 지연 없이 첫 프레임부터 true)
int32 frame         # 확정된 프레임 번호 (MinRun 1 → 입력 프레임과 같음, 지연 없음). valid=false 면 -1
uint8 src_l         # 왼쪽 차선: 1 측정/융합, 2 예측, 0 그 외(가상선·없음)
uint8 src_r         # 오른쪽 차선 (같은 코드)
float64[4] tl       # 왼쪽 차선 다항식 [a0 a1 a2 a3]. 없으면 NaN
float64[4] tr       # 오른쪽 차선 다항식
float64 w           # 차선 폭 [m]. valid=false 면 NaN
float32 proc_ms     # 노드2 처리 시간
