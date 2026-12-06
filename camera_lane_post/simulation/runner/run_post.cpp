// state CSV -> lane_post_entry (노드와 같은 호출: dt/speed/yaw = NaN, valid=0 이면 건너뜀) -> post CSV
#include <cstdio>
#include <cmath>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <limits>
#include "lane_post_entry.h"
int main(int argc, char** argv) {
  std::ifstream in(argv[1]); std::string line; std::getline(in, line);
  std::map<std::string, int> c; { std::stringstream ss(line); std::string h; int i = 0; while (std::getline(ss, h, ',')) c[h] = i++; }
  FILE* o = fopen(argv[2], "w");
  fprintf(o, "frame,valid,left0,left1,left2,left3,right0,right1,right2,right3,status_l,status_r,score_l,score_r,center0,center1,center2,center3,center_state,center_score,path0,path1,path2,path3,path_state,path_age,path_valid,path_cat,slewed,c0lim,status\n");
  const double N = std::numeric_limits<double>::quiet_NaN();
  while (std::getline(in, line)) {
    std::vector<double> v; std::stringstream ss(line); std::string t;
    while (std::getline(ss, t, ',')) v.push_back(t.empty() ? N : atof(t.c_str()));
    double fr = v[c["frame"]];
    if (v[c["valid"]] < 0.5) { fprintf(o, "%.0f,0", fr); for (int i = 0; i < 29; ++i) fprintf(o, ",nan"); fprintf(o, "\n"); continue; }
    double tl[4], tr[4];
    for (int i = 0; i < 4; ++i) { tl[i] = v[c["tl" + std::to_string(i)]]; tr[i] = v[c["tr" + std::to_string(i)]]; }
    struct0_T q;
    lane_post_entry(fr, N, v[c["srcL"]], v[c["srcR"]], tl, tr, v[c["W"]], N, N, false, &q);
    fprintf(o, "%.0f,1", fr);
    for (double x : q.left) fprintf(o, ",%.17g", x);
    for (double x : q.right) fprintf(o, ",%.17g", x);
    fprintf(o, ",%g,%g,%g,%g", q.statusL, q.statusR, q.scoreL, q.scoreR);
    for (double x : q.center) fprintf(o, ",%.17g", x);
    fprintf(o, ",%g,%g", q.centerState, q.centerScore);
    for (double x : q.path) fprintf(o, ",%.17g", x);
    fprintf(o, ",%g,%g,%g,%g,%g,%g,%g\n", q.pathState, q.pathAge, q.pathValid, q.pathCat, q.slewed, q.c0lim, q.status);
  }
  fclose(o);
}
