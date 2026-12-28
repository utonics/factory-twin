"""겐트리형 팔레트 적재기 → public/models/palletizer.glb

blender -b --factory-startup --python-exit-code 1 -P blender/palletizer.py [-- --preview out.png] [--size 1024]

원점 = 컨베이어 끝(x 0) 바닥, 팔레트 중심 x 1.6. 웹에서 움직이는 노드:
Bridge(x 이동, 원점 x 0), Carriage(x·z 이동), Mast(x·y·z 이동, 원점 = 흡착 패드 아랫면)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

X0, X1, ZP, RAIL = -0.55, 2.45, 1.22, 3.0
PX = 1.0  # 움직이는 부품을 만들어 두는 위치
PAD = 1.95

for x in (X0, X1):
    for s in (-1, 1):
        z = s * ZP
        box(x - 0.07, x + 0.07, 0, RAIL, z - 0.07, z + 0.07, WHITE, bevel=0.012)
        box(x - 0.14, x + 0.14, 0, 0.018, z - 0.14, z + 0.14, STEEL, bevel=0.003)
        bolts([(x + dx, 0.018, z + dz) for dx in (-0.11, 0.11) for dz in (-0.11, 0.11)], (0, 1, 0), r=0.014)
        sign(x, 0.42, s * (ZP + 0.0715), 0.138, 0.55, 'z+' if s > 0 else 'z-', (0, 0.02, 0.25, 0.48), AGV_DECAL)
        # 모서리 보강판
        d = 1 if x < 1 else -1
        plate(z - 0.012, z + 0.012, [(x + d * 0.07, RAIL), (x + d * 0.42, RAIL), (x + d * 0.07, RAIL - 0.35)], BLUE, bevel=0.003)
    box(x - 0.06, x + 0.06, RAIL - 0.02, RAIL + 0.12, -ZP, ZP, BLUE, bevel=0.012)
for s in (-1, 1):  # 주행 레일
    box(X0 - 0.12, X1 + 0.12, RAIL, RAIL + 0.14, s * ZP - 0.07, s * ZP + 0.07, BLUE, bevel=0.012)
    box(X0 - 0.10, X1 + 0.10, RAIL + 0.14, RAIL + 0.165, s * ZP - 0.022, s * ZP + 0.022, STEEL, bevel=0.003)
for i in range(16):  # 케이블 체인
    box(X0 + 0.05 + i * 0.105, X0 + 0.14 + i * 0.105, RAIL + 0.145, RAIL + 0.20, -ZP - 0.19, -ZP - 0.11, BLACK, bevel=0.010)
box(X0, X1, RAIL + 0.125, RAIL + 0.143, -ZP - 0.21, -ZP - 0.07, STEEL, bevel=0.003)
# 팔레트 위치 안내대
for sx in (-1, 1):
    for sz in (-1, 1):
        cx, cz = 1.6 + sx * 0.60, sz * 0.60
        a, b = sorted((cx, cx - sx * 0.26))
        box(a, b, 0, 0.10, cz - 0.02, cz + 0.02, YELLOW, bevel=0.006)
        a, b = sorted((cz, cz - sz * 0.26))
        box(cx - 0.02, cx + 0.02, 0, 0.10, a, b, YELLOW, bevel=0.006)
# 제어반
box(-1.30, -0.72, 0.06, 1.50, 1.02, 1.38, WHITE, bevel=0.016)
box(-1.27, -0.75, 0, 0.06, 1.05, 1.35, BLACK)
box(-1.26, -0.76, 1.08, 1.42, 1.378, 1.388, DARK, bevel=0.005)
label(-1.235, 1.19, 0.45, 0.2, 1.3895, (0.5, 0.5, 1, 0.75), mat=SITE_DECAL)
for i, m in enumerate((GREEN, WHITE, RED)):
    cyl((-1.14 + i * 0.13, 0.96, 1.378), (-1.14 + i * 0.13, 0.96, 1.398), 0.026, m, v=24, bevel=0.004)
box(-0.80, -0.78, 0.55, 0.75, 1.378, 1.402, DARK, bevel=0.005)
tube([(-1.0, 1.50, 1.2), (-0.98, 1.9, 1.22), (-0.70, 2.4, 1.24), (-0.62, 2.9, 1.24)], 0.024, BLACK)

# ---------- 움직이는 부품 ----------
for s in (-1, 1):
    box(PX + s * 0.15 - 0.045, PX + s * 0.15 + 0.045, RAIL + 0.20, RAIL + 0.34, -ZP - 0.02, ZP + 0.02, STEEL, 'Bridge', 0.010)
    box(PX - 0.24, PX + 0.24, RAIL + 0.15, RAIL + 0.36, s * ZP - 0.06, s * ZP + 0.06, DARK, 'Bridge', 0.014)
    cyl((PX + 0.24, RAIL + 0.27, s * ZP), (PX + 0.42, RAIL + 0.27, s * ZP), 0.052, BLACK, 'Bridge', v=24)
box(PX - 0.22, PX + 0.22, RAIL + 0.34, RAIL + 0.40, -0.20, 0.20, DARK, 'Carriage', 0.012)
for s in (-1, 1):
    box(PX - 0.09, PX + 0.09, RAIL + 0.14, RAIL + 0.52, s * 0.10 - 0.02, s * 0.10 + 0.02, CAST, 'Carriage', 0.006)
box(PX + 0.06, PX + 0.20, RAIL + 0.40, RAIL + 0.62, -0.07, 0.07, BLACK, 'Carriage', 0.014)
box(PX - 0.045, PX + 0.045, PAD + 0.12, PAD + 2.70, -0.045, 0.045, STEEL, 'Mast', 0.006)
box(PX - 0.20, PX + 0.20, PAD + 0.06, PAD + 0.12, -0.20, 0.20, DARK, 'Mast', 0.010)
box(PX - 0.08, PX + 0.08, PAD + 0.12, PAD + 0.24, -0.08, 0.08, YELLOW, 'Mast', 0.012)
for dx in (-0.14, 0.14):
    for dz in (-0.14, 0.14):
        cyl((PX + dx, PAD + 0.02, dz), (PX + dx, PAD + 0.06, dz), 0.014, STEEL, 'Mast', v=12, bevel=0)
        cyl((PX + dx, PAD, dz), (PX + dx, PAD + 0.024, dz), 0.042, BLACK, 'Mast', r2=0.020, v=24, bevel=0)

finish('palletizer', 'Palletizer', {'Bridge': (PX, 0, 0), 'Carriage': (PX, 0, 0), 'Mast': (PX, PAD, 0)}, size=1024, views=((5.5, 3.6, 5.5), (-3.6, 4.0, 5.2)), look=(0.9, 1.6, 0))
