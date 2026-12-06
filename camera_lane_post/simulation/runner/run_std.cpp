// cand.csv 형식 입력 -> lane_std_core (T7 상태기, 노드와 같은 호출: dt/speed/yaw = NaN) -> state CSV
#include <cstdio>
#include <cmath>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <limits>
#include "lane_std_core.h"
int main(int argc, char** argv) {
  std::ifstream in(argv[1]); std::string line; std::getline(in, line);
  std::map<std::string, int> c; { std::stringstream ss(line); std::string h; int i = 0; while (std::getline(ss, h, ',')) c[h] = i++; }
  FILE* o = fopen(argv[2], "w");
  fprintf(o, "frame,valid,srcL,srcR,tl0,tl1,tl2,tl3,tr0,tr1,tr2,tr3,W\n");
  const double N = std::numeric_limits<double>::quiet_NaN();
  while (std::getline(in, line)) {
    std::vector<double> v; std::stringstream ss(line); std::string t;
    while (std::getline(ss, t, ',')) v.push_back(t.empty() ? N : atof(t.c_str()));
    double candP[32], candXr[16], conf[8];
    for (int k = 0; k < 8; ++k) {
      for (int j = 0; j < 4; ++j) candP[j * 8 + k] = v[c["p" + std::to_string(k) + "_" + std::to_string(j)]];
      candXr[0 * 8 + k] = v[c["xr" + std::to_string(k) + "_min"]];
      candXr[1 * 8 + k] = v[c["xr" + std::to_string(k) + "_max"]];
      conf[k] = v[c["conf" + std::to_string(k)]];
    }
    boolean_T valid = false; double frame = N, sL = 0, sR = 0, tl[4], tr[4], W = N;
    lane_std_core(v[c["frame"]], v[c["n_cand"]], candP, candXr, conf, N, N, N, &valid, &frame, &sL, &sR, tl, tr, &W);
    fprintf(o, "%.0f,%d,%.0f,%.0f,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n", v[c["frame"]], (int)valid, sL, sR,
            tl[0], tl[1], tl[2], tl[3], tr[0], tr[1], tr[2], tr[3], W);
  }
  fclose(o);
}
