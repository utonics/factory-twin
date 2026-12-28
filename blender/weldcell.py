"""용접 로봇 셀의 고정 설비(지그, 안전 펜스, 전원, 가스) → public/models/weldcell.glb

blender -b --factory-startup --python-exit-code 1 -P blender/weldcell.py [-- --preview out.png] [--size 1024]

컨베이어 프레임(z ±0.60, y 0.72~0.93)이 지그 위를 지나고, 제품은 z ±0.39 안쪽으로 통과한다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

# ---------- 지그 테이블 ----------
for x in (-1.35, 0, 1.35):
    for z in (-0.56, 0.56):
        box(x - 0.06, x + 0.06, 0.03, 0.62, z - 0.06, z + 0.06, DARK)
        box(x - 0.11, x + 0.11, 0, 0.03, z - 0.11, z + 0.11, STEEL, bevel=0.004)
for z in (-0.56, 0.56):
    box(-1.45, 1.45, 0.54, 0.64, z - 0.05, z + 0.05, DARK)
    box(-1.35, 1.35, 0.16, 0.22, z - 0.03, z + 0.03, DARK)
box(-1.5, 1.5, 0.64, 0.70, -0.68, 0.68, CAST, bevel=0.01)
bolts([(x, 0.70, z) for x in (-1.4, -0.7, 0.7, 1.4) for z in (-0.64, 0.64)], (0, 1, 0), 0.016)
# 공압 클램프(양쪽에서 제품을 잡는 모양)
for s in (-1, 1):
    for x in (-0.24, 0.24):
        box(x - 0.055, x + 0.055, 0.93, 1.10, s * 0.57 - 0.045, s * 0.57 + 0.045, BLUE, bevel=0.010)
        cyl((x, 1.03, s * 0.61), (x, 1.03, s * 0.72), 0.034, STEEL, v=24)
        cyl((x, 1.03, s * 0.53), (x, 1.03, s * 0.44), 0.014, STEEL, v=16)
        box(x - 0.045, x + 0.045, 0.985, 1.075, s * 0.425 - 0.013, s * 0.425 + 0.013, COPPER, bevel=0.005)
        tube([(x, 1.10, s * 0.57), (x, 1.17, s * 0.60), (x + 0.10, 1.12, s * 0.70), (x + 0.16, 0.86, s * 0.70), (x + 0.16, 0.70, s * 0.64)], 0.009, BLACK)
box(0.55, 0.85, 0.30, 0.50, 0.60, 0.70, WHITE, bevel=0.01)  # 밸브 박스
for i in range(4):
    box(0.58 + i * 0.065, 0.62 + i * 0.065, 0.36, 0.45, 0.70, 0.725, BLACK, bevel=0.004)

# ---------- 안전 펜스(북측 3면) ----------
X, Z0, Z1 = 2.1, -2.9, -1.1
POSTS = [(-X, Z0), (0, Z0), (X, Z0), (-X, Z1), (X, Z1)]
for x, z in POSTS:
    box(x - 0.035, x + 0.035, 0.012, 2.0, z - 0.035, z + 0.035, YELLOW, bevel=0.006)
    box(x - 0.08, x + 0.08, 0, 0.014, z - 0.08, z + 0.08, YELLOW, bevel=0.003)
    bolts([(x + a, 0.014, z + b) for a in (-0.055, 0.055) for b in (-0.055, 0.055)], (0, 1, 0), 0.010)


def mesh_panel(along_x, c, a, b):
    """용접 철망: 세로선 5cm, 가로선 20cm 간격"""

    def bar(u0, u1, y0, y1, r, mat, group):
        if along_x:
            box(u0, u1, y0, y1, c - r, c + r, mat, group, bevel=0)
        else:
            box(c - r, c + r, y0, y1, u0, u1, mat, group, bevel=0)

    for y in (0.16, 1.94):
        bar(a, b, y - 0.014, y + 0.014, 0.014, DARK, 'Body')
    n = int((b - a) / 0.05)
    for i in range(1, n):
        u = a + (b - a) * i / n
        bar(u - 0.0025, u + 0.0025, 0.16, 1.94, 0.0025, WIRE, 'Wire')
    for i in range(1, 9):
        y = 0.16 + i * 0.1978
        bar(a, b, y - 0.003, y + 0.003, 0.003, WIRE, 'Wire')


mesh_panel(True, Z0, -X + 0.04, -0.04)
mesh_panel(True, Z0, 0.04, X - 0.04)
# 측면은 용접광 차단 커튼
for s in (-1, 1):
    box(s * X - 0.02, s * X + 0.02, 1.92, 1.96, Z0, Z1, DARK)
    n = 6
    w = (Z1 - Z0 - 0.08) / n
    for i in range(n):
        z = Z0 + 0.04 + i * w
        dx = 0.012 if i % 2 else -0.012
        quad([(s * X + dx, 0.12, z - 0.02), (s * X + dx, 0.12, z + w + 0.02), (s * X + dx, 1.92, z + w + 0.02), (s * X + dx, 1.92, z - 0.02)], CURTAIN, 'Curtain')
# 남측은 라이트 커튼 기둥으로 개방
for x in (-X, X):
    box(x - 0.045, x + 0.045, 0, 1.45, 2.86, 2.94, YELLOW, bevel=0.008)
    box(x - 0.09, x + 0.09, 0, 0.016, 2.80, 3.00, DARK, bevel=0.003)
    s = -1 if x > 0 else 1
    a, b = sorted((x + s * 0.044, x + s * 0.050))
    box(a, b, 0.25, 1.38, 2.88, 2.92, BLACK, bevel=0)

# ---------- 용접 전원·로봇 제어기(펜스 뒤) ----------
box(0.55, 1.35, 0.10, 1.30, -3.42, -3.00, WHITE, bevel=0.016)
box(0.58, 1.32, 0.0, 0.10, -3.40, -3.02, DARK)
box(0.95, 0.957, 0.13, 1.27, -2.999, -2.994, DARK, bevel=0)
for i in range(7):
    box(1.02, 1.28, 0.25 + i * 0.035, 0.265 + i * 0.035, -3.005, -2.992, DARK, bevel=0.002)
cyl((0.65, 1.12, -3.0), (0.65, 1.12, -2.97), 0.032, RED, v=24)
for i, m in enumerate((GREEN, YELLOW, WHITE)):
    cyl((0.74 + i * 0.06, 1.12, -3.0), (0.74 + i * 0.06, 1.12, -2.985), 0.016, m, v=20)
box(-0.35, 0.30, 0.08, 0.72, -3.42, -3.02, BLUE, bevel=0.025)
box(-0.30, 0.25, 0.42, 0.66, -3.022, -3.005, DARK, bevel=0.006)
for x in (-0.20, 0.0):
    cyl((x, 0.54, -3.006), (x, 0.54, -2.98), 0.028, STEEL, v=24)
for x in (-0.28, 0.22):
    for z in (-3.34, -3.10):
        cyl((x - 0.02, 0.05, z), (x + 0.02, 0.05, z), 0.05, BLACK, v=20)
for dz in (0, 0.07):
    tube([(-0.35, 0.30, -3.2 + dz), (-0.55, 0.12, -3.15 + dz), (-0.75, 0.03, -2.95 + dz), (-1.1, 0.03, -2.4 + dz), (-1.28, 0.03, -1.85 + dz)], 0.022, BLACK)
# 보호 가스 용기
for i, x in enumerate((-1.45, -1.15)):
    z = -3.2
    cyl((x, 0.0, z), (x, 1.28, z), 0.115, [GREEN, CAST][i], v=36, bevel=0.012)
    cyl((x, 1.28, z), (x, 1.40, z), 0.113, [GREEN, CAST][i], v=36, r2=0.045, bevel=0)
    cyl((x, 1.40, z), (x, 1.50, z), 0.030, STEEL, v=16)
    cyl((x, 1.46, z), (x, 1.46, z + 0.09), 0.022, COPPER, v=16)
    cyl((x, 1.50, z), (x, 1.53, z), 0.045, BLACK, v=12)
box(-1.62, -0.98, 0.82, 0.88, -3.35, -3.31, YELLOW)
box(-1.62, -0.98, 0.0, 0.03, -3.36, -3.04, YELLOW)
# 경고판
box(-1.30, -0.84, 1.24, 1.70, Z0 + 0.012, Z0 + 0.020, WHITE, bevel=0.002)
label(-1.28, 1.26, 0.42, 0.42, Z0 + 0.022, (0, 0, 0.5, 0.5), mat=STATION_DECAL)

finish('weldcell', 'WeldCell', {}, views=((3.4, 3.4, 6.2), (-3.4, 3.2, -6.4)), look=(0, 0.8, -0.8))
