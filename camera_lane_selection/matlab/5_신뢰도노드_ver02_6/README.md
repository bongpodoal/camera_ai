# 차선 신뢰도 노드 (ver02_6) — 후처리 + Good / Normal / Bad

파이프라인의 마지막 노드입니다. `P1 추론 → P2 후보 → P3 라인 셀렉(T7) → 이 노드`

## 파일

| 파일 | 용도 |
|---|---|
| `lane_node_codegen.slx` | **코드 생성(Embedded Coder)·팀 연결용.** 노드 1개와 입력 11개(모두 double) · 출력 15개만 있음. 점수표까지 안에 있어 이 파일만으로 열림 |
| `lane_node_ver02_6.slx` | 시험용. 같은 노드에 `data/` 의 녹화 4,506프레임을 넣어 실행 |
| `run_pipeline_ver02_6.m` | 표준영상 → `../1_m파일` 앞단 → 이 노드 → 결과 CSV · 영상 (`out/`) |

## 실행 (MATLAB R2026a · Simulink · Stateflow)

이 폴더에서:

```matlab
open_system('lane_node_ver02_6')
sim('lane_node_ver02_6')
run_pipeline_ver02_6        % C:\camera_ai\표준영상 필요, 전체 약 40분
```

`fcn_*.m` · `post/*.m` 을 고친 뒤에는 `build_lane_node_ver02_6` 으로 두 모델을 다시 만듭니다 (slx 에서 직접 고친 내용은 덮어씀).

## C++ 코드 생성 (Embedded Coder)

`lane_node_codegen.slx` 를 열고 **앱 → Embedded Coder → 빌드**. 현재 폴더의 `lane_node_codegen_ert_rtw/` 에 C++ 코드가 생깁니다.

- 설정: `ert.tlc` · C++ · 고정 크기. C++ 컴파일러가 있으면 컴파일까지 합니다 (모델을 만든 PC 기준).
- 타깃 하드웨어는 기본값(PC)입니다.
- `candP` 8×4 · `candXr` 8×2 는 C++ 배열에 **열 우선**으로 채웁니다.
- 이전 프레임 상태를 내부에 기억하므로 프레임 순서대로 한 번씩 `step()` 을 부릅니다.
- `lane_node_ver02_6.slx`(시험용)는 입력 데이터에 `NaN` 이 있어 코드 생성이 안 됩니다.

## 입력 11개

| 이름 | 크기 | 보내는 곳 |
|---|---|---|
| `valid`, `frame`, `srcL`, `srcR`, `W` | 각 1 | P3 (T7) |
| `tl`, `tr` | 1×4 | P3 (T7) |
| `nCand` | 1 | P2 (후보) |
| `candP` | 8×4 (또는 32×1, 후보별로 이어 붙임) | P2 (후보) |
| `candXr` | 8×2 (또는 16×1) | P2 (후보) |
| `candConf` | 8×1 | P2 (후보) |

후보 4개는 T7 이 처리하기 전 값 그대로, T7 출력과 **같은 프레임**의 것이어야 합니다.

## 출력

| 구분 | 이름 |
|---|---|
| 하위단용 7개 | `left`, `right`, `center`, `path` (3차식 계수 4개), `path_state`, `state` (1 Good · 2 Normal · 3 Bad), `confidence` |
| 확인용 8개 | `score_raw`, `transition`, `cond_row`, `geo`, `lc`, `rej_l`, `rej_r`, `road_mode` |

## 노드 안의 구조

| 단계 | 하는 일 | 쓰는 입력 |
|---|---|---|
| `input_adapter` | 배열 모양만 맞춤 | |
| `1_후처리` | 직선/곡선 판정 → C0 튐 거절 → 차선 필터 · 가상 차선 · 중앙선 · 경로 | P3 7개 |
| `2_신뢰도점수` | 조건 162개 중 최저점 → 신뢰도 갱신 | 후처리 결과 + P3 + P2 4개 |
| `3_상태판정` | Stateflow 상태기 Good / Normal / Bad | 신뢰도 |

## 확인한 것

- 녹화 입력 4,506프레임에서 상태 · 신뢰도 · 점수 · `road_mode` · `left` · `right` · `center` · `path` 가 기존 ver02_6 결과와 차이 0.
- Embedded Coder 가 만든 C++ 를 컴파일해 실행한 값이 녹화 4,506프레임 · 표준영상 7,301프레임 결과와 일치 (2026-12-08).
- 표준영상 7,301프레임을 `run_pipeline_ver02_6` 으로 실행: Good 63.8 % · Normal 12.9 % · Bad 23.2 % (2026-12-08, 앞단은 `1_m파일`).

## 아직 안 된 것 · 주의

- **앞단 Simulink 모델과는 연결해 보지 않았습니다.** `P3` / `lane_std_sl` 은 후보 4개를 아직 내보내지 않습니다.
- **위 전체 실행의 T7 값은 `적용영상/20261208_1821_*.csv` 와 다릅니다** (후보 수 761프레임, `W` 4,341프레임). 원인은 확인하지 않았습니다.
- **`data/` 의 녹화 데이터는 12-08 변경 전의 T7 결과입니다.** 이 노드는 `W` 가 3.0 이상 3.3 m 미만이면 점수를 낮춥니다 (첫 프레임 95, 이후 75). 좌우가 모두 H 인 프레임은 점수와 관계없이 Good 입니다.
- 속도 · 요레이트는 입력으로 받지 않고 `NaN` 입니다.
- C0 는 ver02_6 의 튐 거절(0.3 / 1.0 / 0.2 m, 3프레임)을 씁니다. 실차 후처리 노드의 C0 hold 와 다릅니다.
- ROS2 노드는 아닙니다 (Simulink 모델만).
- `post/` 는 `camera_lane_post` 의 후처리 m파일 사본입니다. 원본을 바꾸면 여기도 복사한 뒤 다시 빌드해야 합니다.
