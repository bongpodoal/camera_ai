# 차선 ROS2 3노드 — m파일·시뮬링크 묶음 (2026-12-06 정리)

ROS2 차선 파이프라인의 세 단계인 **추론 → BEV(후보 생성) → state(스테이트머신)** 의 MATLAB m파일과 Simulink 모델을 모아 둔 폴더다.
원본은 `~/Desktop/MATLAB/시뮬링크/` 에 그대로 있고, 이 폴더는 복사본이다 (원본은 수정하지 않았다).

## 1. 폴더 구성

| 폴더 | 내용 |
|---|---|
| `1_m파일/1_추론/` | `lane_perception.m` — 원본 RGB → 신경망 추론 → 후보 → state 까지 한 파일로 합친 자체 완결 버전 (모델 내장, 4.3 MB). 추론 단계만 쓰려면 `lane_perception('prob', rgb)` |
| `1_m파일/2_BEV_후보생성/` | `lane_cand.m` — 확률맵 → BEV 변환 → 후보 점 → 순차 RANSAC → 후보 다항식 8개 |
| `1_m파일/3_state/` | `lane_std_core.m` — 스테이트머신 코어(한 파일). `std/` — 같은 로직을 단계별로 쪼갠 `std_*.m` 33개 (2026-12-06 `std_wupd.m` 추가) (Simulink `lane_std_sl` 이 사용) |
| `2_시뮬링크/` | `lane_infer_sl.slx`(추론), `lane_cand_sl.slx`(BEV·후보), `lane_std_sl.slx`(state), `외부함수/lane_infer_c.c·.h`(추론 C 함수 스텁) |
| `3_설명서/` | 이 문서 |

복사 원본 위치와 날짜:
- m파일·slx: `~/Desktop/MATLAB/시뮬링크/아키텍처만드는m파일/` (`lane_std_core.m` 2026-11-26 20:34, `lane_std_sl.slx` 11-26 19:20, `lane_cand.m`·`lane_cand_sl.slx`·`lane_infer_sl.slx` 11-23~25)
- `std/`: `~/Desktop/MATLAB/시뮬링크/std/` (11-26)
- `외부함수/`: `~/Desktop/MATLAB/시뮬링크/외부함수/`

## 2. ROS2 노드와의 대응

| 단계 | ROS2 노드 (camera_ai / lane_ros2_can) | m파일 | Simulink | 입력 → 출력 |
|---|---|---|---|---|
| 추론 | `lane_cam_node.py` (OAK 칩이 추론, 5 Hz) | `lane_perception.m` (`'prob'` 모드, MATLAB 참조 신경망) | `lane_infer_sl.slx` | RGB 384×672×3 uint8 → 확률맵 384×672 (0~1), 토픽 `/lane/prob` |
| BEV·후보 | `lane_cand_node` (C++) | `lane_cand.m` | `lane_cand_sl.slx` | 확률맵 → 후보 다항식 최대 8개, 토픽 `/lane/candidates` |
| state | `lane_state_node` (C++) | `lane_std_core.m` (`std/`) | `lane_std_sl.slx` | 후보 + 속도·헤딩 → 좌·우 차선 다항식·폭, 토픽 `/lane/state` |

- 실제 차에서는 추론이 OAK 칩 안에서 돈다. `lane_perception.m` 의 추론은 칩 결과와 비교하기 위한 MATLAB 참조 구현이고, `lane_infer_sl.slx` 의 C 코드 생성용 `lane_infer_c` 는 **전부 0 을 내는 스텁**이다 (실제 추론으로 교체해야 함).
- ROS2 노드의 C++ 는 `lane_cand.m`, `lane_std_core.m` 을 MATLAB Coder(`codegen`)로 변환한 것이다. 생성 코드는 손으로 고치지 말고 m파일을 고친 뒤 다시 생성한다.
- 좌표: X 전방, Y 좌측 (m). 차선 다항식 `Y = a0 + a1 X + a2 X² + a3 X³`.

## 3. 사용법

### 경로 설정 (MATLAB, 처음 한 번)
```matlab
R = '~/Desktop/차선_ROS2_3노드_m파일_시뮬링크';      % 이 폴더 위치
addpath([R '/1_m파일/1_추론'], [R '/1_m파일/2_BEV_후보생성'], ...
        [R '/1_m파일/3_state'], [R '/1_m파일/3_state/std'], [R '/2_시뮬링크']);
```
`std/` 를 경로에 넣어야 `lane_std_sl.slx` 가 열린다. m파일 3개는 서로 독립이라 하나씩 따로 쓸 수 있다.

### 단계별 호출 예 (프레임 1장)
```matlab
rgb  = imread('002502.png');                          % 384x672x3 uint8 (가로 672, 세로 384)
prob = lane_perception('prob', rgb);                  % 1) 추론: 확률맵 384x672
[n, P, Xr, C] = lane_cand('run', prob, 2502);         % 2) BEV·후보: 후보 수, 계수(8x4), X 범위(8x2), 신뢰도(8x1)
clear lane_std_core                                   % 영상이 바뀔 때 state 초기화
[valid, frame, srcL, srcR, tl, tr, W] = ...           % 3) state: 프레임 번호, 속도(m/s), 헤딩(도)
    lane_std_core(2502, n, P, Xr, C, 0.2, 1.0, 0);
```
- 한 번에: `out = lane_perception(rgb, 2502)`, 이미지 파일 이름만: `lane_perception('002502.png')`, 여러 장: `lane_perception('batch','RGB','Range',[3000 3100],'Csv','out.csv')`. 처음 한 번 `lane_perception('reset')`.
- `lane_cand` 는 단계별로도 부를 수 있다: `'bev'` → `'points'` → (차선별 `'ransac'`, `'fit'`, `'validate'`) → `'collect'`. 설명은 파일 머리말.
- `lane_std_core` 입력: `frameIn`(프레임 번호, 정확히 +1 씩 증가해야 이어짐, 끊기면 초기화), `nCand`(0~8), `candP`(8×4), `candXr`(8×2), `candConf`(8×1), `dtIn`(프레임 간격 s, NaN 이면 0.2), `speed`(m/s, NaN 이면 1.0), `yaw`(도, 좌회전 +, NaN 이면 변화 0).
- `lane_std_core` 출력: `valid`, `frame`, `srcL`/`srcR`(1 실제 검출 · 2 추정 · 0 그 외), `tl`/`tr`(왼쪽·오른쪽 [a0 a1 a2 a3], 없으면 NaN), `W`(차로 폭 m).

### Simulink
```matlab
open_system('lane_cand_sl'); open_system('lane_std_sl'); open_system('lane_infer_sl');
```
- 세 모델 모두 고정 스텝 0.2 s(5 fps)다. 입력·출력 이름과 단계 설명은 모델 안 주석에 있다.
- `lane_cand_sl` 의 블록은 `lane_cand.m` 을, `lane_std_sl` 의 블록은 `std/std_*.m` 을, `lane_infer_sl` 은 `lane_perception('prob', rgb)` 를 부르므로 위 경로가 잡혀 있어야 한다.
- 모델을 저장하기 전에 `bdclose all` 로 다른 모델 세션을 닫는다. 열려 있는 옛 모델이 저장되면 C++ 설정이 덮어써질 수 있다.
- C 코드 생성(ERT, C++)과 모델 재생성(`build_lane_*_sl.m`)은 원본 폴더 `~/Desktop/MATLAB/시뮬링크/아키텍처만드는m파일/` 에서 한다 (이 묶음에는 넣지 않았다).

## 4. 현재 설정값과 주의

- **state 설정 (`std/std_cfg.m`, `lane_std_core.m` 안 `cfg_()`)**: FPS 5, MinRun 1(지연 없이 첫 호출부터 `valid = true`), 폭 기억(기본 3.5 m, 허용 2.5~5.0 m), 예측 유지 최대 25프레임, 실측 선 a0 변화 제한(직전 선과 0.5 m 이상 차이면 직전 선 유지, 10프레임 넘게 지속되면 새 선 인정), a0 범위(왼쪽 0~3 m, 오른쪽 −3~0 m 밖이면 5프레임 대기). 이 값들은 11-25~26 후보정 시험의 현재 채택 설정이다.
- `lane_std_core.m` 의 머리말 일부("처음 2번 호출 동안 valid false", "2프레임 앞선 프레임", a0 20%·4 m 등)는 11-25 이전 문구가 남은 것이다. 실제 동작은 위 설정값(MinRun 1)이며, 2026-12-06 예행으로 첫 호출에서 `valid = 1` 을 확인했다.
- **카메라 가정값 (`lane_cand.m` 의 `cfg`)**: 높이 H = 0.98 m, 피치 2.4°, 초점거리 fx 516.95 / fy 516.80, 주점 cx 331.56 / cy 191.54, BEV 범위 X 2.35~7 m · Y ±3 m · 0.02 m/px. 실차 ROS2 설정(`cam_height_m`, `cam_pitch_deg`)은 이 값과 다를 수 있으니 (카메라 본체·장착 높이 실측 기준) 맞춰서 쓴다.
- **난수**: RANSAC 난수는 (프레임 번호, 차선 번호)로 시드하는 고정 생성기다. 같은 입력이면 결과가 항상 같다. 인라이어 경계의 아주 작은 차이는 있을 수 있다.
- **`-ffp-contract=off`**: ROS2 쪽 C++ 빌드에서 곱셈·덧셈 융합을 끄지 않으면 RANSAC 경계 프레임에서 후보가 달라질 수 있다 (ROS2 CMake 에 이미 적용됨).
- RANSAC 단계에서 "행렬이 특이 행렬" 경고가 날 수 있다. 후보가 적은 프레임에서 정상적으로 나오며, 결과에는 영향이 없다.
- 처리 시간(MATLAB): 추론 약 80 ms + 후보 약 7 ms + state 약 1 ms (프레임당).

## 5. 확인한 내용 (2026-12-06)

이 묶음을 새 MATLAB 세션에서 경로만 잡고 실행해 확인했다.
- `lane_infer_sl`, `lane_cand_sl`, `lane_std_sl` 3개 모델이 모두 열린다.
- 표준데이터 `002502.png` 한 장으로 `lane_perception('prob')` → `lane_cand('run')` → `lane_std_core` 를 차례로 호출: 후보 2개, state `valid = 1`, 프레임 2502, 왼쪽 실제 검출(srcL 1), 폭 3.96 m. 같은 장을 `lane_perception(rgb, 2502)` 한 번에 호출해도 `valid = 1`, 후보 2개로 같다.
- Simulink 시뮬레이션과 C++ 코드 생성은 이번에 다시 돌리지 않았다.

## 6. 관련 문서 (원본 쪽)
- `~/Desktop/MATLAB/README.md` — m파일·Simulink·ROS2 변환 전체 설명(14절 ROS2 노드, 11-26 후보정 변경 기록)
- `~/Desktop/차선_ROS2_아키텍처_camera_ai.png` — ROS2 노드 구조도 (카메라 관련 노드만)
