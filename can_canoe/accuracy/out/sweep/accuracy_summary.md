| 모델 | 실행 방식 | 문턱값 | 정답 박스(red+green) | 맞춘 수(TP) | 오검출(FP) | 놓침(FN) | 정밀도 | 재현율 | F1 | AP50(위치만) | 색 정확도 | red↔green 뒤바뀜 | 색까지 맞춘 재현율 | AP50 red | AP50 green |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| traffic_light | pytorch_imgsz320 | 0.350 | 1510 | 938 | 92 | 572 | 0.911 | 0.621 | 0.739 | 0.679 | 0.997 | 2 | 0.619 | 0.704 | 0.621 |
| traffic_light | pytorch_imgsz416 | 0.350 | 1510 | 1248 | 104 | 262 | 0.923 | 0.826 | 0.872 | 0.853 | 0.998 | 0 | 0.825 | 0.890 | 0.784 |
| traffic_light | pytorch_imgsz512 | 0.350 | 1510 | 1376 | 107 | 134 | 0.928 | 0.911 | 0.919 | 0.927 | 0.999 | 1 | 0.911 | 0.947 | 0.894 |
| traffic_light | pytorch_imgsz640 | 0.350 | 1510 | 1440 | 99 | 70 | 0.936 | 0.954 | 0.945 | 0.965 | 0.999 | 1 | 0.952 | 0.978 | 0.939 |
| traffic_light | pytorch_imgsz960 | 0.350 | 1510 | 1462 | 103 | 48 | 0.934 | 0.968 | 0.951 | 0.978 | 0.999 | 0 | 0.968 | 0.979 | 0.969 |

정답 이미지 567장, 채점 정답 red+green 1510개, IoU 0.5 이상이 맞음. 색 없는 모델(COCO)은 색 지표가 비어 있다.

혼동(정답→예측) traffic_light: {'green->green': 332, 'green->red': 2, 'red->green': 0, 'red->off': 1, 'red->red': 603}

혼동(정답→예측) traffic_light: {'green->green': 439, 'green->red': 0, 'red->green': 0, 'red->off': 1, 'red->red': 807, 'red->yellow': 1}

혼동(정답→예측) traffic_light: {'green->green': 493, 'green->red': 0, 'red->green': 1, 'red->red': 882}

혼동(정답→예측) traffic_light: {'green->green': 531, 'green->off': 1, 'green->red': 0, 'red->green': 1, 'red->red': 907}

혼동(정답→예측) traffic_light: {'green->green': 546, 'green->red': 0, 'red->green': 0, 'red->off': 1, 'red->red': 915}
