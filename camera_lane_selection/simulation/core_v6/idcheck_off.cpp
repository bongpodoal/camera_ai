// '차선 번호 바뀜 검사'(2026-12-03 시험, 사용자 취소) 자리만 남긴 껍데기 — 항상 끔, 고친 프레임 0
// 12-08 생성 코드에는 이 검사가 없으므로 libstd_v6.so = libstd.so 와 같은 계산 + 아래 함수 3개
extern "C" __attribute__((visibility("default"))) void std_set_idcheck(int) {}
extern "C" __attribute__((visibility("default"))) int std_get_idfix() { return 0; }
extern "C" __attribute__((visibility("default"))) int std_get_idfixN() { return 0; }
