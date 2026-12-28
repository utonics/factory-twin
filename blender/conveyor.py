"""롤러 컨베이어 부품 → public/models/conveyor.glb

blender -b --factory-startup --python-exit-code 1 -P blender/conveyor.py [-- --preview out.png] [--size 1024]

웹에서 노드별로 인스턴싱한다(원점 = 모듈 중심, 진행 방향 +x, 롤러 상면 y 0.85).
Module: 2m 프레임+롤러, Guide: 2m 제품 가이드, Leg: 다리 한 쌍, Drive: 구동 모터, End: 끝단 마감(+x쪽)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

L = 1.0  # 모듈 절반 길이
TOP = 0.85
R = 0.043
PITCH = 0.125

# ---------- 프레임(홈이 있는 알루미늄 프로파일) ----------
for s in (-1, 1):
    a, b = sorted((s * 0.525, s * 0.585))
    box(-L, L, 0.72, 0.93, a, b, STEEL, 'Module', 0.006)
    a, b = sorted((s * 0.583, s * 0.600))
    for y0, y1 in ((0.72, 0.758), (0.790, 0.860), (0.892, 0.93)):
        box(-L, L, y0, y1, a, b, STEEL, 'Module', 0.004)
    a, b = sorted((s * 0.584, s * 0.587))
    box(-L, L, 0.758, 0.790, a, b, BLUE, 'Module', 0)
    # 이음판과 롤러 축 볼트
    a, b = sorted((s * 0.600, s * 0.608))
    box(-L, -L + 0.10, 0.735, 0.915, a, b, CAST, 'Module', 0.003)
    box(L - 0.10, L, 0.735, 0.915, a, b, CAST, 'Module', 0.003)
for i in range(16):
    x = -L + PITCH / 2 + i * PITCH
    cyl((x, TOP - R, -0.505), (x, TOP - R, 0.505), R, STEEL, 'Module', v=20, bevel=0)
    cyl((x, TOP - R, -0.525), (x, TOP - R, -0.505), R * 0.8, BLACK, 'Module', v=12, bevel=0)
    cyl((x, TOP - R, 0.505), (x, TOP - R, 0.525), R * 0.8, BLACK, 'Module', v=12, bevel=0)
    for z in (0.455, 0.475):  # 구동 벨트 홈
        cyl((x, TOP - R, z), (x, TOP - R, z + 0.008), R + 0.002, BLACK, 'Module', v=20, bevel=0)
box(-0.03, 0.03, 0.725, 0.755, -0.525, 0.525, CAST, 'Module', 0.004)

# ---------- 제품 가이드 ----------
for s in (-1, 1):
    cyl((-L, 1.06, s * 0.47), (L, 1.06, s * 0.47), 0.014, STEEL, 'Guide', v=14, bevel=0)
    for x in (-0.5, 0.5):
        cyl((x, 0.93, s * 0.56), (x, 1.085, s * 0.56), 0.011, CAST, 'Guide', v=10, bevel=0)
        cyl((x, 1.06, s * 0.575), (x, 1.06, s * 0.47), 0.009, CAST, 'Guide', v=10, bevel=0)
        box(x - 0.022, x + 0.022, 1.038, 1.082, s * 0.56 - 0.022, s * 0.56 + 0.022, BLACK, 'Guide', 0.005)
        # 광전 센서
    box(0.05, 0.09, 0.93, 1.02, s * 0.565 - 0.018, s * 0.565 + 0.018, YELLOW, 'Guide', 0.005)

# ---------- 다리 ----------
for s in (-1, 1):
    z = s * 0.545
    box(-0.04, 0.04, 0.07, 0.72, z - 0.04, z + 0.04, STEEL, 'Leg', 0.006)
    box(-0.075, 0.075, 0.60, 0.72, z - 0.045, z + 0.045, CAST, 'Leg', 0.006)
    cyl((0, 0.015, z), (0, 0.08, z), 0.014, STEEL, 'Leg', v=12, bevel=0)
    cyl((0, 0, z), (0, 0.02, z), 0.05, BLACK, 'Leg', v=20)
box(-0.025, 0.025, 0.22, 0.28, -0.505, 0.505, STEEL, 'Leg', 0.005)

# ---------- 구동부 ----------
box(-0.13, 0.13, 0.44, 0.70, 0.20, 0.44, DARK, 'Drive', 0.018)
cyl((0.13, 0.57, 0.32), (0.44, 0.57, 0.32), 0.090, BLUE, 'Drive', v=28, bevel=0.008)
for i in range(6):
    cyl((0.18 + i * 0.034, 0.57, 0.32), (0.192 + i * 0.034, 0.57, 0.32), 0.101, BLUE, 'Drive', v=28, bevel=0)
cyl((0.44, 0.57, 0.32), (0.50, 0.57, 0.32), 0.092, BLACK, 'Drive', v=28)
box(0.20, 0.32, 0.655, 0.715, 0.27, 0.37, DARK, 'Drive', 0.008)
box(-0.20, 0.20, 0.69, 0.72, 0.16, 0.525, CAST, 'Drive', 0.004)
box(-0.17, 0.17, 0.42, 0.90, 0.612, 0.660, YELLOW, 'Drive', 0.016)  # 체인 커버
tube([(0.26, 0.70, 0.36), (0.30, 0.71, 0.46), (0.36, 0.66, 0.50), (0.60, 0.64, 0.50), (0.90, 0.66, 0.50)], 0.012, BLACK, 'Drive')

# ---------- 끝단 ----------
box(0.0, 0.05, 0.72, 0.93, -0.60, 0.60, YELLOW, 'End', 0.008)

finish('conveyor', 'Conveyor', {}, size=1024, spread=4, views=((1.6, 1.9, 2.2), (-1.8, 0.7, 2.4)), look=(0, 0.6, 0))
