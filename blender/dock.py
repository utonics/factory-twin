"""출하 도크 → public/models/dock.glb

blender -b --factory-startup --python-exit-code 1 -P blender/dock.py [-- --preview out.png] [--size 1024]

원점 = 도크 벽 중심 바닥, 트럭은 +x 쪽에서 후진 접안한다(후면 x 0.4). 폭 5.2m라 나란히 놓으면 벽이 이어진다.
웹에서 움직이는 노드: Door(원점 = 위쪽 끝), LiftTop(원점 = 상판 윗면, 중심 x -1.4), ArmA·ArmB(길이 2m, 원점 = 가운데),
발광: Signal(접안 신호), Lamp. Num1·Num2는 도크 번호에 맞춰 하나만 보인다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

Z0, Z1 = 1.25, 2.6
Y0, Y1, H = 1.15, 3.80, 5.0
LX = -1.4  # 리프트 중심

# ---------- 벽 ----------
for s in (-1, 1):
    a, b = sorted((s * Z0, s * Z1))
    box(-0.10, 0.10, 0, H, a, b, WHITE, bevel=0)
    for i in range(7):  # 패널 골
        z = s * (Z0 + 0.22 + i * 0.19)
        for x0, x1 in ((-0.112, -0.10), (0.10, 0.112)):
            box(x0, x1, 0.5, H - 0.1, z - 0.022, z + 0.022, WHITE, bevel=0.004)
    box(-0.17, 0.17, 0, H + 0.02, s * 2.6 - 0.07 if s > 0 else -2.6, 2.6 if s > 0 else -2.53, BLUE, bevel=0.008)
    a, b = sorted((s * (Z0 - 0.02), s * (Z0 + 0.10)))
    box(-0.16, 0.16, Y0 - 0.1, Y1 + 0.12, a, b, DARK, bevel=0.010)  # 문틀
    a, b = sorted((s * (Z0 + 0.0), s * (Z0 + 0.34)))
    box(0.12, 0.385, 1.02, 4.08, a, b, BLACK, bevel=0.05)  # 도크 실
    a, b = sorted((s * 1.0, s * 0.72))
    box(0.10, 0.36, 0.72, 1.08, a, b, BLACK, bevel=0.02)  # 완충 고무
    # 안전 기둥
    cyl((-3.0, 0, s * 1.38), (-3.0, 0.95, s * 1.38), 0.075, YELLOW, v=28, bevel=0.02)
    cyl((-3.0, 0, s * 1.38), (-3.0, 0.015, s * 1.38), 0.14, DARK, v=28)
    for y in (0.62, 0.78):
        cyl((-3.0, y, s * 1.38), (-3.0, y + 0.07, s * 1.38), 0.0765, BLACK, v=28, bevel=0)
box(-0.10, 0.10, 0, Y0 - 0.02, -Z0, Z0, WHITE, bevel=0)
box(-0.10, 0.10, Y1, H, -Z0, Z0, WHITE, bevel=0)
box(-0.16, 0.16, Y1, Y1 + 0.12, -Z0, Z0, DARK, bevel=0.010)
box(0.12, 0.385, 3.90, 4.20, -Z0 - 0.34, Z0 + 0.34, BLACK, bevel=0.05)
box(-0.17, 0.17, H - 0.02, H + 0.10, -2.6, 2.6, BLUE, bevel=0.010)
# 셔터 상자, 차양
box(-0.46, -0.10, Y1 + 0.02, Y1 + 0.36, -Z0 - 0.1, Z0 + 0.1, WHITE, bevel=0.03)
box(0.10, 1.75, 4.62, 4.70, -2.5, 2.5, BLUE, bevel=0.010)
for z in (-2.2, 0, 2.2):
    cyl((0.10, 4.98, z), (1.5, 4.70, z), 0.022, STEEL, v=12, bevel=0)
box(0.5, 1.3, 4.595, 4.62, -0.5, 0.5, LIGHT, 'Lamp', 0)
# 문
for i in range(6):
    y = Y0 + 0.002 + i * 0.4416
    box(-0.075, -0.035, y, y + 0.434, -Z0 + 0.02, Z0 - 0.02, STEEL, 'Door', 0.006)
    if i == 3:
        for z in (-0.72, -0.24, 0.24, 0.72):
            box(-0.082, -0.072, y + 0.09, y + 0.34, z - 0.18, z + 0.18, BLACK, 'Door', 0.006)

# ---------- 번호판, 신호등, 조작함 ----------
box(-0.13, -0.10, 4.26, 4.94, -0.36, 0.36, DARK, bevel=0.006)
for n, u in ((1, 0.0), (2, 0.25)):
    sign(-0.1325, 4.60, 0, 0.62, 0.62, 'x-', (u, 0.5, u + 0.25, 0.75), SITE_DECAL, f'Num{n}')
for f in (-1, 1):
    a, b = sorted((f * 0.10, f * 0.22))
    box(a, b, 2.45, 3.05, -1.99, -1.71, DARK, bevel=0.02)
    for y in (2.60, 2.88):
        cyl((f * 0.22, y, -1.85), (f * 0.232, y, -1.85), 0.090, LIGHT, 'Signal', v=28, bevel=0)
box(-0.22, -0.10, 1.25, 1.75, 1.70, 2.05, WHITE, bevel=0.012)
for i, m in enumerate((GREEN, RED, BLACK)):
    cyl((-0.22, 1.62 - i * 0.12, 1.875), (-0.24, 1.62 - i * 0.12, 1.875), 0.028, m, v=24, bevel=0.004)
tube([(-0.14, 1.75, 1.98), (-0.14, 2.1, 2.30), (-0.14, 3.5, 2.30), (-0.14, 4.0, 1.40)], 0.018, DARK)
sign(-0.1145, 2.30, 1.88, 0.62, 0.30, 'x-', (0.5, 0.25, 1, 0.5), SITE_DECAL)

# ---------- 유압 리프트 ----------
box(LX - 1.12, LX + 1.12, 0, 0.05, -1.02, 1.02, DARK, bevel=0.010)
for s in (-1, 1):
    box(LX - 1.10, LX + 1.10, 0.05, 0.10, s * 0.86 - 0.05, s * 0.86 + 0.05, CAST, bevel=0.006)
    for g, off in (('ArmA', 0.875), ('ArmB', 0.815)):
        plate(s * off - 0.022, s * off + 0.022, taper((LX - 1.0, 0.14), (LX + 1.0, 0.14), 0.045, 0.0449, steps=6), YELLOW, g, 0.004)
cyl((LX, 0.14, -0.9), (LX, 0.14, 0.9), 0.024, STEEL, 'ArmA', v=16, bevel=0)
box(LX - 1.18, LX + 1.18, Y0 - 0.055, Y0, -1.12, 1.12, STEEL, 'LiftTop', 0.006)
for i in range(11):  # 미끄럼 방지 무늬
    for j in range(5):
        box(LX - 1.05 + i * 0.21 - 0.055, LX - 1.05 + i * 0.21 + 0.055, Y0, Y0 + 0.003, -0.8 + j * 0.4 - 0.012, -0.8 + j * 0.4 + 0.012, CAST, 'LiftTop', 0)
for s in (-1, 1):
    a, b = sorted((s * 1.08, s * 1.12))
    box(LX - 1.18, LX + 1.18, Y0 - 0.12, Y0 - 0.05, a, b, DARK, 'LiftTop', 0.004)
    sign(LX, Y0 - 0.085, s * 1.1215, 2.3, 0.065, 'z+' if s > 0 else 'z-', STRIPES, AGV_DECAL, 'LiftEdge')
    for x in (LX - 1.0, LX, LX + 1.0):  # 난간
        cyl((x, Y0, s * 1.08), (x, Y0 + 0.95, s * 1.08), 0.018, YELLOW, 'LiftTop', v=14, bevel=0)
    for y in (0.5, 0.95):
        cyl((LX - 1.0, Y0 + y, s * 1.08), (LX + 1.0, Y0 + y, s * 1.08), 0.018, YELLOW, 'LiftTop', v=14, bevel=0)
sign(LX - 1.1815, Y0 - 0.028, 0, 2.2, 0.05, 'x-', STRIPES, AGV_DECAL, 'LiftEdge')

finish('dock', 'Dock', {'Door': (0, Y1, 0), 'LiftTop': (LX, Y0, 0), 'LiftEdge': (LX, Y0, 0), 'ArmA': (LX, 0.14, 0), 'ArmB': (LX, 0.14, 0)}, parents={'LiftEdge': 'LiftTop'}, views=((-7.5, 4.2, 6.0), (7.5, 4.4, 6.5)), look=(-0.4, 2.1, 0))
