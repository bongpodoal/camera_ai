// arm64(애플 실리콘)용 대체 헤더: post 생성 코드가 쓰는 SSE2 double 함수 7개만 같은 뜻으로 (두 칸 각각 같은 IEEE 연산 → 결과 비트 동일)
// x86 에서는 build.sh 가 이 폴더를 쓰지 않는다
#pragma once
typedef struct { double v[2]; } __m128d;
static inline __m128d _mm_loadu_pd(const double* p) { __m128d r = {{p[0], p[1]}}; return r; }
static inline void _mm_storeu_pd(double* p, __m128d a) { p[0] = a.v[0]; p[1] = a.v[1]; }
static inline __m128d _mm_set1_pd(double x) { __m128d r = {{x, x}}; return r; }
static inline __m128d _mm_add_pd(__m128d a, __m128d b) { __m128d r = {{a.v[0] + b.v[0], a.v[1] + b.v[1]}}; return r; }
static inline __m128d _mm_sub_pd(__m128d a, __m128d b) { __m128d r = {{a.v[0] - b.v[0], a.v[1] - b.v[1]}}; return r; }
static inline __m128d _mm_mul_pd(__m128d a, __m128d b) { __m128d r = {{a.v[0] * b.v[0], a.v[1] * b.v[1]}}; return r; }
static inline __m128d _mm_div_pd(__m128d a, __m128d b) { __m128d r = {{a.v[0] / b.v[0], a.v[1] / b.v[1]}}; return r; }
