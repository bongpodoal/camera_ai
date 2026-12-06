# 칩에서 받은 차선 확률맵 (노드1 입력)
std_msgs/Header header
uint32 seq          # 프레임 번호 (칩/카메라가 준 seq)
uint16 height       # 384
uint16 width        # 672
float32[] prob      # height*width, 행 우선(row-major), 값 0~1 (차선 확률)
