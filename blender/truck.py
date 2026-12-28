"""출하 트럭(트랙터 + 박스 트레일러) → public/models/truck.glb

blender -b --factory-startup --python-exit-code 1 -P blender/truck.py [-- --preview out.png] [--size 1024]

길이 13m, 원점 = 중심 바닥, 앞쪽 +x, 후면 x -6.5. 적재함 바닥 y 1.15.
웹에서 움직이는 노드: Axle1~5(축 z 회전, 바퀴 반지름 0.48), RearDoor(원점 = 위쪽 끝, y 배율로 말려 올라감), 발광: Lamp
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

WINDOW = material('Window', (0.012, 0.018, 0.024), 0, 0.10, grime=0.02)
R = 0.48
T0, T1, ZW = -6.5, 3.3, 1.275

# ---------- 트레일러(속이 빈 적재함) ----------
box(T0, T1, 1.05, 1.15, -ZW + 0.02, ZW - 0.02, CAST, bevel=0)
for s in (-1, 1):
    a, b = sorted((s * ZW, s * (ZW - 0.03)))
    box(T0, T1, 1.15, 3.88, a, b, WHITE, bevel=0)
    for i in range(16):  # 외판 이음 골
        x = T0 + 0.62 + i * 0.6
        if abs(x + 1.6) < 2.8:  # 광고 글자를 가르지 않는다
            continue
        a, b = sorted((s * ZW, s * (ZW + 0.005)))
        box(x - 0.012, x + 0.012, 1.2, 3.84, a, b, WHITE, bevel=0)
    a, b = sorted((s * (ZW - 0.05), s * (ZW + 0.012)))
    box(T0, T1, 1.03, 1.17, a, b, BLUE, bevel=0.006)
    box(T0, T1, 3.84, 3.93, a, b, STEEL, bevel=0.010)
    for i in range(8):  # 측면 반사판
        x = T0 + 0.6 + i * 1.2
        a, b = sorted((s * (ZW + 0.012), s * (ZW + 0.016)))
        box(x, x + 0.16, 1.075, 1.115, a, b, YELLOW if i % 2 else RED, bevel=0)
    # 옆 보호판
    a, b = sorted((s * 1.20, s * 1.235))
    box(-1.95, 0.70, 0.45, 0.96, a, b, WHITE, bevel=0.010)
    sign(-1.6, 2.55, s * (ZW + 0.0075), 5.6, 1.4, 'z+' if s > 0 else 'z-', (0, 0.75, 1, 1), SITE_DECAL)
    # 지지 다리
    box(1.18, 1.30, 0.30, 1.03, s * 0.75 - 0.06, s * 0.75 + 0.06, DARK, bevel=0.008)
    box(1.10, 1.38, 0.27, 0.30, s * 0.75 - 0.13, s * 0.75 + 0.13, DARK, bevel=0.005)
    # 섀시 빔, 뒷바퀴 흙받이
    box(T0 + 0.1, T1 - 0.2, 0.84, 1.05, s * 0.46 - 0.05, s * 0.46 + 0.05, DARK, bevel=0.006)
    box(-5.80, -2.20, 0.995, 1.012, s * 0.98 - 0.29, s * 0.98 + 0.29, BLACK, bevel=0.003)
    # 후미등, 범퍼
    a, b = sorted((s * 0.72, s * 1.16))
    box(T0 + 0.02, T0 + 0.08, 0.72, 0.86, a, b, DARK, bevel=0.008)
    for i, m in enumerate((RED, YELLOW, RED)):
        c = s * (0.80 + i * 0.13)
        cyl((T0 + 0.02, 0.79, c), (T0 - 0.005, 0.79, c), 0.050, m, v=24, bevel=0.004)
    a, b = sorted((s * (ZW - 0.09), s * (ZW + 0.004)))
    box(T0 - 0.02, T0 + 0.06, 1.05, 3.93, a, b, STEEL, bevel=0.010)
box(T0, T1, 3.87, 3.915, -ZW + 0.02, ZW - 0.02, WHITE, bevel=0)
box(T1 - 0.04, T1, 1.05, 3.88, -ZW + 0.02, ZW - 0.02, WHITE, bevel=0)
box(T0 - 0.02, T0 + 0.06, 3.80, 3.94, -ZW, ZW, STEEL, bevel=0.010)
box(T0 - 0.02, T0 + 0.10, 0.52, 0.64, -1.15, 1.15, DARK, bevel=0.010)
box(T0 + 0.02, T0 + 0.05, 0.70, 0.84, -0.26, 0.26, WHITE, bevel=0.004)
# 뒷문(셔터)
for i in range(6):
    y = 1.16 + i * 0.44
    box(T0 + 0.005, T0 + 0.035, y, y + 0.432, -1.18, 1.18, WHITE, 'RearDoor', 0.008)
box(T0 - 0.012, T0 + 0.008, 1.24, 1.30, -0.16, 0.16, STEEL, 'RearDoor', 0.005)

# ---------- 트랙터 ----------
for s in (-1, 1):
    box(1.95, 6.2, 0.70, 0.84, s * 0.42 - 0.05, s * 0.42 + 0.05, DARK, bevel=0.006)
box(2.2, 3.2, 0.84, 1.02, -0.45, 0.45, DARK, bevel=0.02)
cab = [(4.20, 1.02), (6.40, 1.02), (6.44, 1.80), (6.20, 3.05), (6.02, 3.28), (4.20, 3.34)]
plate(-1.22, 1.22, cab, BLUE, bevel=0.055)
plate(-1.10, 1.10, [(4.22, 3.30), (5.75, 3.27), (5.25, 3.62), (4.65, 3.86), (4.22, 3.90)], BLUE, bevel=0.05)  # 지붕 바람막이
plate(-1.06, 1.06, [(6.41, 1.93), (6.427, 1.93), (6.222, 3.0), (6.200, 3.0)], WINDOW, bevel=0.004)
box(6.18, 6.42, 3.03, 3.09, -1.08, 1.08, BLACK, bevel=0.012)  # 햇빛 가리개
for z in (-0.5, 0.35):  # 와이퍼
    cyl((6.445, 1.93, z), (6.375, 2.32, z + 0.42), 0.010, BLACK, v=8, bevel=0)
box(6.40, 6.462, 1.12, 1.76, -0.84, 0.84, BLACK, bevel=0.014)  # 그릴
for i in range(6):
    box(6.455, 6.478, 1.18 + i * 0.095, 1.215 + i * 0.095, -0.80, 0.80, STEEL, bevel=0.005)
plate(-1.23, 1.23, [(5.98, 0.36), (6.44, 0.36), (6.50, 0.50), (6.50, 0.94), (6.42, 1.04), (5.98, 1.04)], DARK, bevel=0.03)  # 범퍼
box(6.495, 6.51, 0.52, 0.64, -0.26, 0.26, WHITE, bevel=0.003)
for s in (-1, 1):
    a, b = sorted((s * 0.74, s * 1.14))
    box(6.49, 6.505, 0.68, 0.88, a, b, BLACK, bevel=0.005)
    a, b = sorted((s * 0.78, s * 1.10))
    box(6.50, 6.516, 0.72, 0.84, a, b, LIGHT, 'Lamp', 0.004)
    f0, f1 = sorted((s * 1.216, s * 1.226))
    plate(f0, f1, [(5.02, 1.98), (6.10, 1.98), (5.93, 2.86), (5.02, 2.86)], WINDOW, bevel=0.003)  # 옆 유리
    for x0, x1, y0, y1 in ((4.90, 4.912, 1.10, 2.98), (6.17, 6.182, 1.10, 1.95), (4.90, 6.18, 2.968, 2.98)):  # 문틈
        box(x0, x1, y0, y1, f0, f1, BLACK, bevel=0)
    a, b = sorted((s * 1.222, s * 1.250))
    box(4.97, 5.14, 1.80, 1.835, a, b, BLACK, bevel=0.005)
    # 거울
    tube([(6.10, 2.86, s * 1.20), (6.22, 2.90, s * 1.34), (6.24, 2.80, s * 1.42)], 0.016, BLACK)
    a, b = sorted((s * 1.34, s * 1.52))
    box(6.19, 6.28, 2.24, 2.80, a, b, BLACK, bevel=0.025)
    # 발판, 앞바퀴 덮개, 연료 탱크
    a, b = sorted((s * 0.90, s * 1.23))
    box(4.26, 4.98, 0.40, 1.04, a, b, DARK, bevel=0.02)
    for y in (0.52, 0.80):
        a, b = sorted((s * 1.20, s * 1.25))
        box(4.36, 4.88, y, y + 0.035, a, b, STEEL, bevel=0.006)
    a, b = sorted((s * 0.92, s * 1.245))
    box(4.98, 6.02, 0.995, 1.05, a, b, BLACK, bevel=0.012)
    cyl((3.36, 0.66, s * 0.92), (4.16, 0.66, s * 0.92), 0.29, STEEL, v=40, bevel=0.03)
    for x in (3.52, 4.0):
        cyl((x - 0.02, 0.66, s * 0.92), (x + 0.02, 0.66, s * 0.92), 0.297, DARK, v=40, bevel=0)
    box(2.25, 3.25, 0.995, 1.012, s * 0.98 - 0.29, s * 0.98 + 0.29, BLACK, bevel=0.003)
cyl((3.95, 0.8, 0.95), (3.95, 3.45, 0.95), 0.06, STEEL, v=24)  # 배기관
for z, m in ((-0.25, RED), (-0.12, BLUE), (0.02, BLACK)):  # 공기·전기 호스
    tube([(4.20, 1.9, z), (3.95, 1.35, z + 0.05), (3.62, 1.35, z - 0.04), (3.32, 1.75, z)], 0.016, m)

# ---------- 바퀴 ----------
for n, x in enumerate((-5.2, -4.0, -2.8, 2.75, 5.50)):
    g = f'Axle{n + 1}'
    dual = n < 4
    cyl((x, R, -0.95), (x, R, 0.95), 0.06, DARK, g, v=12, bevel=0)
    for s in (-1, 1):
        cyl((x, R, s * (0.70 if dual else 0.92)), (x, R, s * 1.225), R, BLACK, g, v=44, bevel=0.035)
        if dual:
            cyl((x, R, s * 0.945), (x, R, s * 0.965), R + 0.002, DARK, g, v=44, bevel=0)
        cyl((x, R, s * 1.21), (x, R, s * 1.229), 0.30, STEEL, g, v=40, bevel=0.004)
        cyl((x, R, s * 1.225), (x, R, s * 1.262), 0.115, CAST, g, v=28, bevel=0.010)
        for i in range(8):
            t = i / 8 * math.tau
            p = (x + math.cos(t) * 0.20, R + math.sin(t) * 0.20)
            cyl((*p, s * 1.228), (*p, s * 1.246), 0.018, CAST, g, v=6, bevel=0)

finish('truck', 'Truck', {'RearDoor': (T0, 3.80, 0), **{f'Axle{i + 1}': (x, R, 0) for i, x in enumerate((-5.2, -4.0, -2.8, 2.75, 5.50))}}, views=((11.5, 4.2, 9.5), (-13.0, 4.6, 8.5)), look=(0, 1.7, 0))
