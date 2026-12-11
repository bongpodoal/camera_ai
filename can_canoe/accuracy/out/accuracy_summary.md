| 모델 | 실행 방식 | 문턱값 | 정답 박스(red+green) | 맞춘 수(TP) | 오검출(FP) | 놓침(FN) | 정밀도 | 재현율 | F1 | AP50(위치만) | 색 정확도 | red↔green 뒤바뀜 | 색까지 맞춘 재현율 | AP50 red | AP50 green |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| traffic_light | pytorch_imgsz960 | 0.350 | 1510 | 1462 | 103 | 48 | 0.934 | 0.968 | 0.951 | 0.978 | 0.999 | 0 | 0.968 | 0.979 | 0.969 |
| traffic_light | pytorch_imgsz416 | 0.350 | 1510 | 1248 | 104 | 262 | 0.923 | 0.826 | 0.872 | 0.853 | 0.998 | 0 | 0.825 | 0.890 | 0.784 |

정답 이미지 567장, 채점 정답 red+green 1510개, IoU 0.5 이상이 맞음. 색 없는 모델(COCO)은 색 지표가 비어 있다.

혼동(정답→예측) traffic_light: {'green->green': 546, 'green->red': 0, 'red->green': 0, 'red->off': 1, 'red->red': 915}

혼동(정답→예측) traffic_light: {'green->green': 439, 'green->red': 0, 'red->green': 0, 'red->off': 1, 'red->red': 807, 'red->yellow': 1}
