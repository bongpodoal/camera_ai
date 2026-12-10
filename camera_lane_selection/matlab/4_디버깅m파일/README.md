# 4_디버깅m파일 — 차선 인식 단계별 디버깅
> 최신화: 2026-12-10 18:51 — 엔진을 1_m파일과 같게 맞춤 · VS Code 실행 설정 · 오차 그림 2개 · a0a1 배경색

실차와 같은 엔진(`엔진/`: `lane_perception.m` · `lane_cand.m` · `lane_std_core.m`, 2026-12-10 `1_m파일` 과 같게 맞춤 = 12-08 보강 2~5 · 가상선 하한 · 카메라 1.1 m · 피치 0.6°)을 **처리 단계별 함수**로 나눠 부른다.
단계마다 결과(이미지·CSV)를 폴더에 저장하므로 어느 단계에서 틀렸는지 눈으로 확인할 수 있다.

| 단계 | 파일 | 하는 일 (엔진 함수) | 출력 폴더 (`<root>/`) |
|---|---|---|---|
| 1 | `step1_mask_extract.m` | RGB → 차선 확률맵 (`lane_perception('prob')`) | `01_prob/` `_rgb.png` `_prob.png` `prob_stats.csv` |
| 1 확인 | `step2_mask_overlay.m` | 확률 0.05~0.95 무지개 합성 | `02_overlay/` |
| 2-① | `step3_bev_transform.m` | 확률맵 → BEV 격자 (`lane_cand('bev')`) | `03_bev/` `_bevprob.png` `_bev.png` |
| 2-② | `step4_bev_points.m` | BEV → 후보 점 (`lane_cand('points')`) | `04_points/` `points.mat` `points.csv` `_points.png` |
| 2-③④⑤ | `step5_bev_fit.m` | RANSAC·피팅·검증·정렬·재탐색 (`'ransac'`→`'fit'`→`'validate'`→`'collect'`→`'retry'`) | `05_cand/` `cand.mat` `cand.csv` `tried.csv`(탈락 포함) `_cand.png` |
| 3 | `step6_state.m` | L1·R1 선택·추적 (`lane_std_core`) | `06_state/` `state.csv` `_state.png` |
| — | `show_results.m` | 인자 없이 = 단계별 이미지 3×3 창 6개(결과 없으면 자동 실행) + 표준영상 전체 7301프레임 L1·R1 a0·a1 그래프 (후보 캐시 + 현재 `lane_std_core`) + **m파일 vs ROS 오차 그림 2개**. `show_results('cand')` = 한 단계, `show_results('a0a1')` = 전체 그래프만 | `'Save', true` 일 때 저장 (`_view_err_overlay.png`, `_view_err_zoom.png`) |
| — | `show_results('err')` | **m파일(`1_m파일`) vs ROS 생성 C++(`ros2_ws_src/lane_nodes/gen`) 오차만** (약 1분). state = 후보 캐시 7301프레임을 둘 다에 넣음 (dt·속도·요 NaN = `lane_state_node` 기본), 후보 = `01_prob` 확률맵을 둘 다에 넣음 (카메라 1.1 m · 0.6° = `lane_cand_node` 기본). 그림 2개: ① **겹쳐 그리기** = L1·R1 a0·a1 를 m파일(굵은 옅은 선)·ROS(가는 점선)로 겹침 → 눈에 보이는 오차 확인 ② **차이 확대** = L1·R1 a0·a1·폭 W 의 차이(ROS − m파일)를 그 크기에 맞춘 세로축(×10ⁿ)으로 + 후보 최대 차이. valid·src·후보 개수가 다른 프레임은 빨간 ×, 한쪽만 NaN 은 빨간 ○ | — |
| — | `ros_cmp/` | ROS 노드와 같은 생성 C++ 를 부르는 실행 파일 (`ros_cmp.cpp`, `build.sh`, FMA 끔 = ROS CMakeLists 와 같음). 생성 코드가 바뀌면 `show_results('err')` 가 자동으로 다시 빌드, 결과는 `ros_cmp/bin/` (git 제외) | — |
| — | `run_all.m` | 1~6 한 번에 | — |

**2026-12-09 오차 확인:** state 7301프레임 계수 최대 차이 8.8e-13 · 폭 3.6e-15 · valid·src 다른 프레임 0, 후보 100프레임 최대 1.0e-12 · 개수 다른 프레임 0 (맥, 엔진 아닌 `1_m파일` 기준).

기본 `<root>` = `~/Desktop/MATLAB/디버깅_결과`, 기본 입력 = `camera_ai/표준영상/` mp4 2개 (프레임 100~7400).

## VS Code ▶ 실행 버튼 설정 (2026-12-10)

▶ 버튼은 파일 이름으로 실행하므로 폴더가 MATLAB 경로에 있어야 한다.

| 항목 | 내용 |
|---|---|
| `../setup_path.m` | `1_m파일` · `2_시뮬링크` · `4_디버깅m파일` · `5_신뢰도노드_ver02_6` · `적용영상` 을 경로 맨 뒤에 추가 (하위 폴더 `엔진` 등은 넣지 않음: 같은 이름 함수 충돌) |
| `~/Documents/MATLAB/startup.m` (PC 마다 한 번) | MATLAB 이 켜질 때마다 `setup_path.m` 실행. 내용: `run(fullfile(getenv('HOME'), 'github', 'camera_ai', 'camera_lane_selection', 'matlab', 'setup_path.m'))` |
| `camera_ai/.vscode/settings.json` | `MATLAB.matlabConnectionTiming: onStart` → VS Code 를 켜면 MATLAB 자동 연결 |
| 연결이 끊겼을 때 (맥 잠자기 등) | 상태 표시줄 `MATLAB` → Connect, 또는 `Cmd+Shift+P` → `MATLAB: Change MATLAB Connection` |

## 그림 (VS Code 실행 버튼 = 인자 없이 실행)

각 step 파일을 인자 없이 실행하면 처리 후 그림을 띄우고 출력 폴더에 `_fig_*.png` 로도 저장한다. `run_all` 은 그림 없이 처리만.

| 파일 | 그림 |
|---|---|
| `step1_mask_extract` | 처리한 모든 프레임의 차선 픽셀 수(확률 > 0.5) 시간축 선 그래프 |
| `step2_mask_overlay` | `step2_mask_overlay([3650 3700])` = 지정 프레임, 인자 없으면 무작위 4프레임: 원본 위 무지개 차선 확률 (색 막대 = 임계값) |
| `step3_bev_transform` | `step3_bev_transform([3650 3700])` = 지정 프레임, 인자 없으면 무작위 4프레임: 위 = 원본 + 확률, 아래 = BEV |
| `step4_bev_points` | `step4_bev_points([3650 3700])` = 지정 프레임, 인자 없으면 무작위 4프레임: BEV 위 후보 점(색 = 점 평균 확률) |
| `step5_bev_fit` | `step5_bev_fit([3650])` = 지정 프레임, 인자 없으면 무작위 4프레임: BEV + 후보 점 + 채택 선(번호·a0·a1·신뢰도) + 탈락 선(회색 점선) |
| `step6_state` | ① 모든 프레임의 L1·R1 a0(−3~3 m)·a1(−1~1) 시간축 비교 ② `step6_state([4304 4311])` = 지정 프레임(1~4개), 인자 없으면 무작위 4프레임의 라인 셀렉션 결과 (카메라 + BEV) |

- **앞 단계 결과가 없으면 자동으로 먼저 실행한다** (`dbg_need.m`). 예: 빈 결과 폴더에서 `step6_state` 만 실행해도 step1~5 를 돌린 뒤 그래프를 그린다. step6 이 step1 을 새로 돌릴 때는 state 가 이어지도록 연속 3600~3799(200장, 약 1분).
- **step2~6 은 `step5_bev_fit(3650)` 처럼 프레임 번호(1~4개)만 넣으면 된다.** 처리되지 않은 프레임이면 그 프레임만 추론부터 자동 처리한다 (`dbg_frames.m`). 5개 이상이면 멈춘다.
- step1 기본은 무작위 100장이라 시간축 그래프·step6 그래프는 점이 흩어진다. 연속 구간은 `step1_mask_extract([], [], 'Range', [a b], 'Sample', 0)` 후 나머지 step 실행.

## 사용

```matlab
cd camera_lane_selection/matlab/4_디버깅m파일
run_all                                              % 무작위 100장 (state 는 매 장 초기화됨)
run_all([], [], 'Range', [3600 3700], 'Sample', 0)  % 연속 구간: state 확인용
show_results('cand')                                 % 단계 이름: rgb | overlay | bev | points | cand | state
step5_bev_fit([3650 3700])                           % 한 단계만 다시 + 지정 프레임 그림 (앞 단계 결과를 읽음)
```

- 입력은 mp4 · 이미지 폴더 · 이미지 한 장 (384×672). 예: `step1_mask_extract('~/Desktop/MATLAB/RGB', [], 'Sample', 0)`
- **state 는 프레임 번호가 +1 씩 이어져야 추적된다.** 무작위 표본은 후보(1~5단계) 확인용.
- 그림 색: 5단계 = 후보 번호별 색(실선), 탈락 선 회색 점선 / 6단계 = L1 파랑 · R1 주황, 가상선 점선, 후보 회색.
- 속도 1.0 m/s · 헤딩 0 은 임시값 (`step6_state([], 'Speed', v, 'Yaw', deg)`).
- 같은 `<root>` 에 다른 구간을 다시 돌리면 이전 파일이 섞이므로 폴더를 바꾸거나 비울 것.

## 검증 (2026-12-07, 표준영상)

| 비교 | 결과 |
|---|---|
| 무작위 100장 후보(5단계) vs 영상 만들 때 쓴 후보 캐시 | 100장 완전 일치 |
| 연속 3600~3699 후보 vs 캐시 | 100장 완전 일치 |
| 연속 3600~3699 state(6단계) vs `lane_std_core` 직접 실행 | 100장 일치 |

실행 시간: 100장 약 30초 (추론 약 15초).
