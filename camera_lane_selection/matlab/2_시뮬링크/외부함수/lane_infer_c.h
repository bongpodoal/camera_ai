#ifndef LANE_INFER_C_H
#define LANE_INFER_C_H
/* 차선 모델 추론 (RGB -> 차선 확률맵). lane_system_sl 의 P1_Inference 블록이 C 코드 생성 시 이 함수를 부른다.
 *   rgb  : 384 x 672 x 3, uint8.  MATLAB 과 같은 열 우선(column-major) 배치: rgb[r + 384*c + 384*672*ch]  (r 행 0~383, c 열 0~671, ch 0=R 1=G 2=B)
 *   prob : 384 x 672, double, 0~1.  prob[r + 384*c]  (차선 확률. 모델 출력의 sigmoid(logit[1]-logit[0]))
 * 실제 구현(카메라/가속기 쪽 모델 실행)으로 lane_infer_c.c 를 바꿔 넣을 것. 지금 파일은 자리만 채운 스텁(전부 0). */
#ifdef __cplusplus
extern "C" {
#endif
void lane_infer_c(const unsigned char *rgb, double *prob);
#ifdef __cplusplus
}
#endif
#endif
