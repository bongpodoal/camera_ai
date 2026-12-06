// 입력 CSV (sid,score,valid,gps) · 인자 [bad_down_n] → 출력 CSV (state,transition,request,drive,byte26). sid 가 바뀌면 reset.
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include "lane_state_machine.hpp"

int main(int argc, char** argv) {
  if (argc < 3) { std::cerr << "사용: test_cpp in.csv out.csv [bad_down_n]\n"; return 1; }
  std::ifstream in(argv[1]);
  std::ofstream out(argv[2]);
  std::string line, last;
  std::getline(in, line);
  out << "state,transition,request,drive,byte26\n";
  lane_conf::Params P; if (argc > 3) P.bad_down_n = std::stoi(argv[3]);
  lane_conf::LaneStateMachine sm(P);
  while (std::getline(in, line)) {
    std::stringstream ss(line);
    std::string sid, a, b, c;
    std::getline(ss, sid, ','); std::getline(ss, a, ','); std::getline(ss, b, ','); std::getline(ss, c, ',');
    if (sid != last) { sm.reset(); last = sid; }
    auto o = sm.step(std::stod(a), b == "1", c == "1");
    out << int(o.state) << ',' << int(o.transition) << ',' << int(o.request) << ',' << int(o.drive) << ',' << int(o.byte26) << '\n';
  }
  return 0;
}
