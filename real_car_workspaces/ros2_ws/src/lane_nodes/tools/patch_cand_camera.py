"""생성된 gen/cand/lane_cand.cpp·.h 에 lane_cand_set_camera(높이 m, 피치 deg) 를 넣는다 (MATLAB 생성 아님, 2026-12-08 다시 작성).
기본값 = lane_cand.m cfg_ 의 H 1.1 m · 피치 0.6° 로 생성된 상수 그대로 (같은 값이면 생성 코드와 비트 단위로 같음)."""
import sys, pathlib
d = pathlib.Path(sys.argv[1])
cpp = d / 'lane_cand.cpp'; h = d / 'lane_cand.h'
s = cpp.read_text(encoding='utf-8')
CP, ZC0, SP, V0 = '0.9999451693655121', '0.011518962527870373', '0.010471784116245792', '1.0999396863020634'
old1 = f'zc = X * {CP} + {ZC0};'; old2 = f'-X * {SP} + {V0}'
assert s.count(old1) == 1 and s.count(old2) == 1, '생성 코드의 카메라 상수가 예상과 다름 (lane_cand.m 의 H·pitchDeg 확인)'
s = s.replace(old1, 'zc = X * g_cam_cp + g_cam_zc0;   // 카메라 높이·피치 = lane_cand_set_camera')
s = s.replace(old2, '-X * g_cam_sp + g_cam_v0')
anchor = 'static boolean_T U_not_empty;\n'
assert s.count(anchor) == 1
block = f'''// 카메라 높이·피치를 파라미터로 (손으로 추가, MATLAB 생성 아님 — patch_cand_camera.py). 기본 = lane_cand.m 과 같은 1.1 m · 0.6°
static double g_cam_cp = {CP};   // cos(피치)
static double g_cam_sp = {SP};  // sin(피치)
static double g_cam_zc0 = {ZC0}; // 높이 × sin(피치)
static double g_cam_v0 = {V0};    // 높이 × cos(피치)
void lane_cand_set_camera(double h_m, double pitch_deg)
{{
  if (h_m == 1.1 && pitch_deg == 0.6) {{
    g_cam_cp = {CP}; g_cam_sp = {SP};
    g_cam_zc0 = {ZC0}; g_cam_v0 = {V0};
  }} else {{
    const double p = pitch_deg * 3.14159265358979323846 / 180.0;
    g_cam_cp = std::cos(p); g_cam_sp = std::sin(p);
    g_cam_zc0 = h_m * g_cam_sp; g_cam_v0 = h_m * g_cam_cp;
  }}
  U_not_empty = false;   // 다음 프레임에 대응표 다시 계산
}}
'''
s = s.replace(anchor, anchor + block)
cpp.write_text(s, encoding='utf-8')
t = h.read_text(encoding='utf-8'); a = 'void bev__init();\n'; assert t.count(a) == 1
h.write_text(t.replace(a, a + 'void lane_cand_set_camera(double h_m, double pitch_deg);   // 손으로 추가 (patch_cand_camera.py): 카메라 높이 m · 피치 deg\n'), encoding='utf-8')
print('patched', cpp)
