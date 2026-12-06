"""글 속 초 단위('1.2 s', '2.0 s 넘게')를 프레임 단위로 바꿈. 1프레임 = 0.2 s (5 fps)."""
import re
_P = re.compile(r'(\d+(?:\.\d+)?)\s*s(?![A-Za-z가-힣])')


def to_frames(text):
    return _P.sub(lambda m: f'{round(float(m.group(1)) * 5)}프레임', str(text))
