// ros_cmp: ROS 노드(lane_cand_node · lane_state_node)가 부르는 생성 C++ 를 같은 입력으로 돌려 결과를 파일로 쓴다 (show_results('err') 용).
//   ros_cmp_std  std  in.bin out.bin   in  = 프레임마다 double 58개 [frame n candP(32, 열 우선) candXr(16) candConf(8)]
//                                 out = 프레임마다 double 13개 [valid frame srcL srcR tl(4) tr(4) W]
//                                 dt·속도·요는 NaN (lane_state_node 기본: dt_from_stamp=false, /ego 없음)
//   ros_cmp_cand cand in.bin out.bin   in  = 프레임마다 double 1+258048개 [frame prob(384×672, 열 우선)]
//                                 out = 프레임마다 double 57개 [nCand candP(32) candXr(16) candConf(8)]
//                                 카메라 1.1 m · 0.6° (lane_cand_node 기본값과 같음)
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>
#ifdef MODE_STD                       // gen/std 와 gen/cand 는 같은 이름 함수(mldivide 등)가 있어 실행 파일을 둘로 나눔 (ROS 에서도 노드가 따로)
#include "lane_std_core.h"
#include "lane_std_core_initialize.h"
#else
#include "lane_cand.h"
#include "lane_cand_initialize.h"
#endif

int main(int argc, char **argv) {
  if (argc != 4) { std::fprintf(stderr, "사용: ros_cmp std|cand in.bin out.bin\n"); return 2; }
  FILE *fi = std::fopen(argv[2], "rb"), *fo = std::fopen(argv[3], "wb");
  if (!fi || !fo) { std::fprintf(stderr, "파일을 열 수 없음\n"); return 2; }
#ifdef MODE_STD
  if (std::strcmp(argv[1], "std") == 0) {
    lane_std_core_initialize();
    const double nan = std::numeric_limits<double>::quiet_NaN();
    double in[58];
    while (std::fread(in, sizeof(double), 58, fi) == 58) {
      boolean_T valid; double frame, sL, sR, tl[4], tr[4], W;
      lane_std_core(in[0], in[1], in + 2, in + 34, in + 50, nan, nan, nan, &valid, &frame, &sL, &sR, tl, tr, &W);
      double o[13] = {valid ? 1.0 : 0.0, frame, sL, sR, tl[0], tl[1], tl[2], tl[3], tr[0], tr[1], tr[2], tr[3], W};
      std::fwrite(o, sizeof(double), 13, fo);
    }
  }
#else
  if (std::strcmp(argv[1], "cand") == 0) {
    lane_cand_initialize();
    lane_cand_set_camera(1.1, 0.6);
    std::vector<double> in(1 + 258048);
    while (std::fread(in.data(), sizeof(double), in.size(), fi) == in.size()) {
      double n, P[32], Xr[16], C[8];
      lane_cand(in.data() + 1, in[0], &n, P, Xr, C);
      double o[57]; o[0] = n; std::memcpy(o + 1, P, sizeof P); std::memcpy(o + 33, Xr, sizeof Xr); std::memcpy(o + 49, C, sizeof C);
      std::fwrite(o, sizeof(double), 57, fo);
    }
  }
#endif
  else { std::fprintf(stderr, "이 실행 파일이 지원하지 않는 모드: %s\n", argv[1]); return 2; }
  std::fclose(fi); std::fclose(fo);
  return 0;
}
