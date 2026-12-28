"""창고 팔레트 랙 → public/models/rack.glb

blender -b --factory-startup --python-exit-code 1 -P blender/rack.py [-- --preview out.png] [--size 1024]

웹에서 노드별로 인스턴싱한다(원점 = 바닥 중심): Upright(깊이 x 방향 1.0m, 높이 4.8m), Beam(길이 z 방향 2.4m, 윗면이 원점), Guard(기둥 보호대)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

H = 4.8
# ---------- 기둥 프레임 ----------
for s in (-1, 1):
    x = s * 0.5
    box(x - 0.045, x + 0.045, 0, H, -0.04, 0.04, BLUE, 'Upright', 0)
    box(x - 0.09, x + 0.09, 0, 0.012, -0.075, 0.075, STEEL, 'Upright', 0)
    for i in range(20):  # 조립 구멍
        y = 0.35 + i * 0.22
        a, b = sorted((x + s * 0.045, x + s * 0.0465))
        for z in (-0.02, 0.02):
            box(a, b, y, y + 0.07, z - 0.007, z + 0.007, BLACK, 'Upright', 0)
for i in range(6):
    y = 0.25 + i * 0.75
    sx = 1 if i % 2 else -1
    cyl((-0.47 * sx, y, 0), (0.47 * sx, y + 0.70, 0), 0.016, STEEL, 'Upright', v=8, bevel=0)
for y in (0.22, H - 0.12):
    box(-0.46, 0.46, y - 0.018, y + 0.018, -0.018, 0.018, STEEL, 'Upright', 0)

# ---------- 보 ----------
BX, BY = 3.0, 1.0  # 바닥 음영이 묻지 않게 띄워서 만든다
box(BX - 0.025, BX + 0.025, BY - 0.12, BY, -1.155, 1.155, ORANGE, 'Beam', 0.006)
for s in (-1, 1):
    a, b = sorted((s * 1.155, s * 1.162))
    box(BX - 0.045, BX + 0.045, BY - 0.17, BY + 0.04, a, b, ORANGE, 'Beam', 0)
    box(BX + s * 0.025 - 0.0015, BX + s * 0.025 + 0.0015, BY - 0.095, BY - 0.035, -0.11, 0.11, WHITE, 'Beam', 0)

# ---------- 보호대 ----------
GX = 6.0
outline = [(GX - 0.12, -0.10), (GX + 0.12, -0.10), (GX + 0.12, 0.10), (GX + 0.105, 0.10), (GX + 0.105, -0.085), (GX - 0.105, -0.085), (GX - 0.105, 0.10), (GX - 0.12, 0.10)]
slab(0, 0.42, outline, YELLOW, 'Guard', 0)
for y in (0.10, 0.24):
    box(GX - 0.122, GX + 0.122, y, y + 0.06, -0.102, -0.09, BLACK, 'Guard', 0)

finish('rack', 'Rack', {'Upright': (0, 0, 0), 'Beam': (BX, BY, 0), 'Guard': (GX, 0, 0)}, size=1024, views=((3.5, 3.5, 7.5), (6.5, 0.9, 2.0)), look=(3.0, 1.2, 0))
