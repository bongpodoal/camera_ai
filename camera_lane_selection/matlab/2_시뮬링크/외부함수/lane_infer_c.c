#include "lane_infer_c.h"
/* 스텁: 실제 모델 추론으로 교체해야 함. (확률 0 = 차선 없음) */
void lane_infer_c(const unsigned char *rgb, double *prob)
{
    int i; (void)rgb;
    for (i = 0; i < 384 * 672; i++) prob[i] = 0.0;
}
