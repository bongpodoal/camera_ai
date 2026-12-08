# 차선 신뢰도 노드 (ver02_6) — 후처리 + Good / Normal / Bad

파이프라인의 마지막 노드입니다. `P1 추론 → P2 후보 → P3 라인 셀렉(T7) → 이 노드`

## 실행 (MATLAB R2026a · Simulink · Stateflow)

이 폴더에서:

```matlab
open_system('lane_node_ver02_6')
sim('lane_node_ver02_6')
```

입력은 `data/` 의 녹화 4,506프레임을 자동으로 읽습니다 (`init_lane_node_ver02_6.m`).
`fcn_*.m` · `post/*.m` 을 고친 뒤에는 `build_lane_node_ver02_6` 으로 모델을 다시 만듭니다 (slx 에서 직접 고친 내용은 덮어씀).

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

`state` (1 Good · 2 Normal · 3 Bad), `confidence`, `score_raw`, `transition`, `cond_row`, `geo`, `lc`, `rej_l`, `rej_r`, `road_mode`, `left`, `right`, `center`, `path`, `path_state`

## 노드 안의 순서

`input_adapter → road_mode_judge → C0_jump_reject → lane_post → signals_and_score → confidence_update → 상태기(Stateflow)`

## 확인한 것

녹화 입력 4,506프레임에서 상태 · 신뢰도 · 점수 · `road_mode` · `left` · `right` · `center` · `path` 가 기존 ver02_6 결과와 차이 0.

## 아직 안 된 것 · 주의

- **앞단 모델과 연결해 돌려 보지 않았습니다.** `P3` / `lane_std_sl` 은 후보 4개를 아직 내보내지 않습니다.
- **녹화 데이터는 12-08 변경 전의 T7 결과입니다.** 12-08 `lane_std_core.m` 은 출력 형식은 같지만 기본 폭 `Wnom` 이 3.0 m 입니다. 이 노드는 `W` 가 3.0 이상 3.3 m 미만이면 점수를 낮춥니다 (첫 프레임 95, 이후 75). 시작 직후나 폭 초기화 뒤에 점수가 낮게 나올 수 있으며, 새 T7 결과로는 아직 확인하지 않았습니다.
- 속도 · 요레이트는 입력으로 받지 않고 `NaN` 입니다.
- C0 는 ver02_6 의 튐 거절(0.3 / 1.0 / 0.2 m, 3프레임)을 씁니다. 실차 후처리 노드의 C0 hold 와 다릅니다.
- ROS2 노드는 아닙니다 (Simulink 모델만).
- `post/` 는 `camera_lane_post` 의 후처리 m파일 사본입니다. 원본을 바꾸면 여기도 복사한 뒤 다시 빌드해야 합니다.
