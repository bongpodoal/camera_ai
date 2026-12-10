# 차선 ROS2 3노드 — m파일·시뮬링크 묶음 (2026-12-06 정리, 2026-12-07 시험판 반영, 2026-12-08 판 반영)
> 최신화: 2026-12-09 00:21 — 12-08 판 반영 (피치 0.6도 · std_a3)

ROS2 차선 파이프라인의 세 단계인 **추론 → BEV(후보 생성) → state(스테이트머신)** 의 MATLAB m파일과 Simulink 모델을 모아 둔 폴더다.
원본은 `~/Desktop/MATLAB/시뮬링크/` 에 그대로 있고, 이 폴더는 복사본이다 (원본은 수정하지 않았다).

## 1. 폴더 구성

| 폴더 | 내용 |
|---|---|
| `1_m파일/` | `lane_perception.m` — 원본 RGB → 신경망 추론 → 후보 → state 까지 한 파일로 합친 자체 완결 버전 (모델 내장, 4.3 MB). 추론 단계만 쓰려면 `lane_perception('prob', rgb)` (이 파일 안의 후보·state 는 12-06 이전 판, 추론만 쓸 것) |
| | `lane_cand.m` — 확률맵 → BEV 변환 → 후보 점 → 순차 RANSAC → 후보 다항식 8개 (카메라 높이 1.1 m, 12-07) |
| | `lane_std_core.m` — 스테이트머신 코어(한 파일, 12-07 시험판 반영) |
| `2_시뮬링크/` | `lane_infer_sl.slx`(추론), `lane_cand_sl.slx`(BEV·후보), `lane_std_sl.slx`(state), **`lane_system_sl.slx`(3단계 통합: RGB → L1·R1, 위 3개를 모델 참조)** + `build_lane_system_sl.m`(통합 모델 다시 만들기), **`lane_system_share_sl.slx`(공유용: 파일 하나로 열림)** + `build_lane_system_share_sl.m`, `demo_lane_system_sl.m`(표준영상으로 통합 모델 실행·그림), `std/` — `lane_std_core.m` 과 같은 로직을 단계별로 쪼갠 `std_*.m` 35개 (`lane_std_sl` 이 사용, 모델을 열면 자동으로 경로 추가, 12-07 `std_ang.m` · 12-08 `std_a3.m` 추가), `외부함수/lane_infer_c.c·.h`(추론 C 함수 스텁) |
| `3_설명서/` | 이 문서 |
| `4_디버깅m파일/` | 단계별 디버깅 함수 step1~6 (결과 이미지·CSV·그림). 사용법은 그 폴더 README |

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
R = '~/github/camera_ai/camera_lane_selection/matlab';   % 이 폴더 위치
addpath([R '/1_m파일'], [R '/2_시뮬링크']);
```
`lane_std_sl.slx` 는 열 때 옆의 `2_시뮬링크/std/` 를 스스로 경로에 넣는다. `lane_cand_sl`·`lane_infer_sl` 은 `1_m파일` 이 경로에 있어야 한다. m파일 3개는 서로 독립이라 하나씩 따로 쓸 수 있다.
**`std/` 와 `lane_std_core.m` 은 같은 로직의 두 벌이다. state 를 고치면 둘 다 고친다.**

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
open_system('lane_system_sl')     % 3단계 통합: 입력 rgb·frameIn·dtIn·speed·yaw → 출력 valid·frame·srcL·srcR·tl·tr·W
```
- **공유용 `lane_system_share_sl.slx`**: 파일 하나만 있으면 열림(MATLAB + Simulink, R2026a 이상). 하위 모델 3개를 서브시스템으로 복사하고, MATLAB Function 블록 60개 안에 그 블록이 쓰는 `lane_cand.m` 단계 함수·`std_*.m` 코드를 넣었다(블록을 열면 코드가 보임). P1 추론은 0 을 내는 자리 표시. 로직을 바꾸면 `build_lane_system_share_sl` 로 다시 만든다.
- `lane_system_sl` 은 `LaneSystem` 안에서 P1(`lane_infer_sl`) → P2(`lane_cand_sl`) → P3(`lane_std_sl`) 를 모델 참조로 잇는다. 하위 모델을 고치면 통합 모델도 따라간다. 열 때 `2_시뮬링크`·`std/`·`1_m파일` 을 스스로 경로에 넣는다. 다시 만들 때는 `build_lane_system_sl` (하위 모델은 수정·저장하지 않음).
- 세 모델 모두 고정 스텝 0.2 s(5 fps)다. 입력·출력 이름과 단계 설명은 모델 안 주석에 있다.
- `lane_cand_sl` 의 블록은 `lane_cand.m` 을, `lane_std_sl` 의 블록은 `std/std_*.m` 을, `lane_infer_sl` 은 `lane_perception('prob', rgb)` 를 부르므로 위 경로가 잡혀 있어야 한다.
- 모델을 저장하기 전에 `bdclose all` 로 다른 모델 세션을 닫는다. 열려 있는 옛 모델이 저장되면 C++ 설정이 덮어써질 수 있다.
- C 코드 생성(ERT, C++)과 모델 재생성(`build_lane_*_sl.m`)은 원본 폴더 `~/Desktop/MATLAB/시뮬링크/아키텍처만드는m파일/` 에서 한다 (이 묶음에는 넣지 않았다).

## 4. 현재 설정값과 주의

- **state 설정 (`2_시뮬링크/std/std_cfg.m`, `lane_std_core.m` 안 `cfg_()`)**: FPS 5, MinRun 1(지연 없이 첫 호출부터 `valid = true`), 기본 폭 3.5 m, 예측 유지 최대 25프레임.
- **12-07 시험판 변경 (표준영상 20261204 교내 1바퀴로 조정)**:

  | 항목 | 12-06 | 12-07 |
  |---|---|---|
  | 약한 후보 버림 | 신뢰도 < 0.15 또는 길이 < 2.0 m | 신뢰도 < 0.25 또는 길이 < 2.5 m |
  | 실측 선 a0 변화 제한 · a0 범위 검사 | 0.5 m · 0~3 m | 끔 (후보 우선) |
  | 짝 고르기 | 간격 2.0~5.0 m, 기억 폭 ±0.6 m | 간격 2.0 m 이상만 |
  | 차로 폭 W 갱신 | 믿을 만한 실측 최근 20개 중앙값 | 양쪽 실측 5프레임 연속이면 최근 5프레임 평균 |
  | 가상선 | 반대편 모양 + a0 프레임당 0.1 m 이동 제한 | 반대편 선의 완전한 평행 이동 (a0 = 반대편 ± W) |
  | 추정 선 모양 | 반대편 실측 모양 따름 | 자기 모양 유지 |
  | 가상선에서 이어진 선 | 추정(실선) | 계속 가상선(점선) |
  | 좌우 평행 검사 | 없음 | X = 4.5 m 각도 차 > 15도면 더 달라진 쪽을 가상선으로 |
  | 출력 제한 | 없음 | \|a0\| > 2.75 m 선은 출력 안 함 |
  | 차로 폭 초기값 (Wnom) | 3.5 m | 3.0 m |
  | 폭 초기화 | 없음 | W 가 100프레임(WReset, 20 s) 넘게 갱신 안 되면 Wnom 으로 |
  | 후보 생성 재탐색 (`lane_cand` ⑤ `retry`) | 없음 | 강한 후보(신뢰도 ≥ 0.25 · 길이 ≥ 2.5 m)가 차량 한쪽에만 있으면 빠진 쪽을 점 확률 문턱 0.3 으로 다시 찾음 (기본 문턱 0.5) |

- Simulink: `lane_cand_sl` 에 `C5_Retry` 블록 추가(⑤ 재탐색), `lane_std_sl` 의 상태 초기값(`Mem_Sc`)은 숫자 대신 `std_S0()` 를 불러 `std_cfg.m` 값을 따름. 공유본은 숫자로 넣음.
- 영상: `camera_lane_selection/적용영상/make_applied_video.m` (이름 `날짜_시간_1|2`). 후보 캐시(`_cache/`, git 제외)는 `lane_perception.m`·`lane_cand.m` 내용(MD5)이 같으면 재사용 → state 만 고치면 약 20초, 후보 생성을 고치면 약 12분.
- `lane_std_core.m` 의 머리말 일부("처음 2번 호출 동안 valid false", "2프레임 앞선 프레임", a0 20%·4 m 등)는 11-25 이전 문구가 남은 것이다. 실제 동작은 위 설정값(MinRun 1)이며, 2026-12-06 예행으로 첫 호출에서 `valid = 1` 을 확인했다.
- **카메라 가정값 (`lane_cand.m` 의 `cfg`)**: 높이 H = 1.1 m (12-07, 이전 1.2 m), 피치 0.6° (12-08, 이전 2.4°), 초점거리 fx 516.95 / fy 516.80, 주점 cx 331.56 / cy 191.54, BEV 범위 X 2.35~7 m · Y ±3 m · 0.02 m/px. 실차 ROS2 설정(`cam_height_m`, `cam_pitch_deg`)은 이 값과 다를 수 있으니 (카메라 본체·장착 높이 실측 기준) 맞춰서 쓴다.
- **난수**: RANSAC 난수는 (프레임 번호, 차선 번호)로 시드하는 고정 생성기다. 같은 입력이면 결과가 항상 같다. 인라이어 경계의 아주 작은 차이는 있을 수 있다.
- **`-ffp-contract=off`**: ROS2 쪽 C++ 빌드에서 곱셈·덧셈 융합을 끄지 않으면 RANSAC 경계 프레임에서 후보가 달라질 수 있다 (ROS2 CMake 에 이미 적용됨).
- RANSAC 단계에서 "행렬이 특이 행렬" 경고가 날 수 있다. 후보가 적은 프레임에서 정상적으로 나오며, 결과에는 영향이 없다.
- 처리 시간(MATLAB): 추론 약 80 ms + 후보 약 7 ms + state 약 1 ms (프레임당).

## 5. 확인한 내용 (2026-12-06)

이 묶음을 새 MATLAB 세션에서 경로만 잡고 실행해 확인했다.
- `lane_infer_sl`, `lane_cand_sl`, `lane_std_sl` 3개 모델이 모두 열린다.
- 표준데이터 `002502.png` 한 장으로 `lane_perception('prob')` → `lane_cand('run')` → `lane_std_core` 를 차례로 호출: 후보 2개, state `valid = 1`, 프레임 2502, 왼쪽 실제 검출(srcL 1), 폭 3.96 m. 같은 장을 `lane_perception(rgb, 2502)` 한 번에 호출해도 `valid = 1`, 후보 2개로 같다.
- Simulink 시뮬레이션과 C++ 코드 생성은 이번에 다시 돌리지 않았다.

## 5-0. 2026-12-08 판 반영 (분석 `camera_lane_selection/분석_20261208/`)

| 항목 | 12-07 | 12-08 | 반영 파일 |
|---|---|---|---|
| 카메라 피치 | 2.4° | 0.6° | `lane_cand.m` (`lane_cand_sl`·공유본은 이 값을 그대로 씀) |
| 약한 후보 문턱 WeakConf | 0.25 | 0.2 | `std_cfg.m` |
| 추적 게이트 | 없음 | 직전 자기 선 예측과 평균 0.3 m 안이면 약한 후보(신뢰도 ≥ 0.12 · 길이 ≥ 1.5 m)도 받음 | `std_linconf.m` |
| 각도 제한 | 없음 | X = 3 m 에서 12° 넘는 후보 버림 | `std_linconf.m`, `std_a3.m`(새로 추가) |
| 차 밑 후보 | 받음 | \|Y(3 m)\| < 0.9 m 후보 버림 (추적 선은 예외) | `std_linconf.m` |
| 가상선 하한 | 없음 | 가상선 \|a0\| < 0.9 m 이거나 반대편이면 반대편 실측 선과 대칭 위치로 | `std_fuse_state.m` |
| 각도 변화 제한 · 유지 선 각도 검사 | — | 시험 후 끔 (`AngDiff` inf, `HoldAng` 0) | `std_cfg.m`, `std_linconf.m`, `std_fuse_state.m` |

- `lane_std_sl.slx`: `A_LinConf` 블록 4개(S6_Recompute, S4_Replay/FrameProc1~3)에 입력 `S`(직전 상태)·`prevFr`(직전 프레임 번호)를 추가하고, 같은 블록의 `C_Ego` 와 같은 신호에 연결했다.
- 공유본 `lane_system_share_sl.slx` 는 `build_lane_system_share_sl` 로 다시 만들었다 (코드 넣은 블록 61개).
- **통합 모델 출력 7 → 11개 (lane_post 입력용)**: `lane_system_sl`·`lane_system_share_sl` 의 출력 8~11 에 P2 후보를 추가 (P3 로 가는 선에서 갈라짐, 출력 `frame` 과 같은 프레임). 1~7 순서는 그대로.

  | # | 인자 | 크기 | 뜻 | 나오는 곳 |
  |---|---|---|---|---|
  | 1~7 | valid · frame · srcL · srcR · tl · tr · W | 1 · 1 · 1 · 1 · 1×4 · 1×4 · 1 | 확정 여부 · 프레임 · 출처 · 왼/오른 선 [a0 a1 a2 a3] · 차로 폭 | P3_LaneSTD |
  | 8 | nCand | 1 | 후보 수 (0~8) | P2_LaneCand |
  | 9 | candP | 8×4 | 후보별 [a0 a1 a2 a3] | P2_LaneCand |
  | 10 | candXr | 8×2 | 후보별 보인 구간 [시작 끝] (m) | P2_LaneCand |
  | 11 | candConf | 8×1 | 후보별 확신도 (nCand 행까지만 유효) | P2_LaneCand |

| 비교 (2026-12-08, 출력 11개) | 결과 |
|---|---|
| `lane_system_sl` · 공유본(P1 만 `lane_perception` 으로 바꾼 복사본) vs m파일 (원본 RGB 100~119, 20장) | 두 모델 모두: frame 일치, src 전부 일치, 계수 차이 3.9e-14, 후보 4개 전부 일치(차이 1.7e-16) |

| 비교 (2026-12-08) | 결과 |
|---|---|
| `lane_std_sl` vs `lane_std_core.m` (표준영상 후보 7301프레임, 최종 영상 `20261208_1821` CSV) | src 전부 일치, 계수 차이 최대 1.1e-12, W 7e-15 |
| 공유본의 P3 만 떼어 같은 7301프레임 (std/·1_m파일 경로 없음) | src 전부 일치, 계수 차이 최대 1.1e-12 |
| 공유본의 P2 만 떼어 원본 RGB 100~149 확률맵 50장 vs `lane_cand('run')` | 후보 수 전부 일치, 계수 차이 최대 2e-16 |

## 5-1. 확인한 내용 (2026-12-07, 시험판 반영 뒤)

| 비교 | 결과 |
|---|---|
| `lane_std_sl` 시뮬레이션 vs `lane_std_core.m` (표준영상 후보 7301프레임) | 전 프레임 일치 |
| `lane_cand_sl` 시뮬레이션 vs `lane_cand.m` 후보 (3600~3699, 100장) | 후보 수 전부 일치, 계수 차이 최대 2e-16 (반올림). 12-08 재탐색 블록 추가 뒤 다시 확인: 100장 일치 |
| `lane_system_sl`(통합) 시뮬레이션 vs m파일 3단계 (원본 RGB 3600~3699, 100장) | src 전부 일치, 계수 차이 최대 2e-13, valid 전부 1 (시뮬레이션 122 s) |
| `lane_system_share_sl`(공유용) 빈 폴더에 파일 하나만 두고 열기·시뮬레이션 | 외부 파일 의존 0개, 시뮬레이션 오류 없음 |
| 공유용(P1 만 `lane_perception` 으로 바꾼 복사본) vs m파일 3단계 (3600~3649, 50장) | src 전부 일치, 계수 차이 최대 2e-13 |

- 하위 `.slx` 3개는 바꾸지 않았다 (모델이 부르는 m파일만 바뀜). `lane_system_sl.slx` 는 R2026a 로 새로 만들었다.
- **실차 C++ (`lane_ros2_can`) 은 아직 12-06 판**: 실차에 쓰려면 `lane_cand.m`·`lane_std_core.m` 으로 C++ 를 다시 생성하고 ROS2 의 카메라 높이 설정도 맞춘다.

## 6. 관련 문서 (원본 쪽)
- `~/Desktop/MATLAB/README.md` — m파일·Simulink·ROS2 변환 전체 설명(14절 ROS2 노드, 11-26 후보정 변경 기록)
- `~/Desktop/차선_ROS2_아키텍처_camera_ai.png` — ROS2 노드 구조도 (카메라 관련 노드만)
