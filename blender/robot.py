"""6축 용접 로봇 → public/models/robot.glb

blender -b --factory-startup --python-exit-code 1 -P blender/robot.py [-- --preview out.png] [--size 1024]

웹의 역기구학(src/scene/stations/RobotCell.tsx)과 치수가 같아야 한다.
팔을 +x로 곧게 뻗은 자세로 만들고, 노드 원점이 곧 관절이다: Yaw(y 회전) > Upper > Fore > Wrist(z 회전)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

YAW_Y = 0.5
SY = 1.35  # 어깨 높이
UPPER = 1.5
FORE = 1.35
TOOL = 0.4
EX, WX = UPPER, UPPER + FORE  # 팔꿈치·손목의 x


def ring(cx, cy, z, r, n, group):
    """축 덮개 둘레의 볼트"""
    s = 1 if z > 0 else -1
    bolts([(cx + math.cos(i / n * math.tau) * r, cy + math.sin(i / n * math.tau) * r, z) for i in range(n)], (0, 0, s), 0.011, group)


def motor(a, b, r, group):
    """냉각핀이 있는 서보모터"""
    va, vb = Vector(a), Vector(b)
    cyl(a, b, r, BLACK, group, v=24)
    for i in range(5):
        c = va.lerp(vb, 0.18 + i * 0.13)
        d = (vb - va).normalized() * 0.008
        cyl(tuple(c - d), tuple(c + d), r * 1.12, DARK, group, v=24, bevel=0)


# ---------- 고정 베이스 ----------
box(-0.48, 0.48, 0, 0.035, -0.48, 0.48, STEEL, 'Base', 0.006)
for x in (-0.41, 0.41):
    for z in (-0.41, 0.41):
        cyl((x, 0.035, z), (x, 0.065, z), 0.028, CAST, 'Base', v=6, bevel=0)
cyl((0, 0.035, 0), (0, 0.10, 0), 0.40, DARK, 'Base', v=48, bevel=0.012)
cyl((0, 0.10, 0), (0, 0.40, 0), 0.36, DARK, 'Base', v=48, r2=0.31, bevel=0.012)
cyl((0, 0.40, 0), (0, 0.495, 0), 0.34, CAST, 'Base', v=48, bevel=0.012)
box(-0.50, -0.28, 0.12, 0.34, -0.14, 0.14, DARK, 'Base', 0.02)
for z in (-0.07, 0.07):
    cyl((-0.50, 0.23, z), (-0.56, 0.23, z), 0.036, STEEL, 'Base', v=16)
    tube([(-0.55, 0.23, z), (-0.68, 0.20, z), (-0.76, 0.06, z * 1.4), (-0.95, 0.03, z * 1.8)], 0.024, BLACK, 'Base')

# ---------- 선회부 ----------
cyl((0, 0.505, 0), (0, 0.63, 0), 0.35, ORANGE, 'Yaw', v=48, bevel=0.02)
plate(-0.285, 0.285, [(-0.31, 0.60), (0.29, 0.60), (0.30, 0.80), (0.22, 0.98), (-0.20, 1.00), (-0.31, 0.86)], ORANGE, 'Yaw', 0.04)
for s in (-1, 1):
    z0, z1 = sorted((s * 0.185, s * 0.30))
    plate(z0, z1, taper((-0.02, 0.80), (0, SY), 0.27, 0.225), ORANGE, 'Yaw', 0.022)
    cyl((0, SY, s * 0.30), (0, SY, s * 0.335), 0.17, DARK, 'Yaw', v=40, bevel=0.01)
    ring(0, SY, s * 0.335, 0.135, 8, 'Yaw')
motor((0, SY, 0.33), (0, SY, 0.60), 0.105, 'Yaw')
motor((-0.27, 0.84, -0.10), (-0.27, 1.20, -0.10), 0.095, 'Yaw')
# 중력 보상 실린더
cyl((-0.30, 0.88, 0.16), (-0.34, 1.22, 0.16), 0.055, DARK, 'Yaw', v=24)
cyl((-0.34, 1.22, 0.16), (-0.35, 1.34, 0.16), 0.022, STEEL, 'Yaw', v=16)

# ---------- 상완(어깨→팔꿈치) ----------
plate(-0.165, 0.165, taper((0, SY), (UPPER, SY), 0.205, 0.150), ORANGE, 'Upper', 0.032)
for s in (-1, 1):  # 주물 보강 단차
    z0, z1 = sorted((s * 0.160, s * 0.174))
    plate(z0, z1, taper((0.38, SY), (UPPER - 0.36, SY), 0.105, 0.080), DARK, 'Upper', 0.006)
    cyl((0, SY, s * 0.165), (0, SY, s * 0.182), 0.165, CAST, 'Upper', v=40)
    cyl((UPPER, SY, s * 0.165), (UPPER, SY, s * 0.178), 0.120, CAST, 'Upper', v=36)
tube([(0.10, SY + 0.20, 0.06), (0.35, SY + 0.235, 0.06), (0.80, SY + 0.21, 0.06), (1.20, SY + 0.20, 0.06), (1.42, SY + 0.17, 0.06)], 0.026, BLACK, 'Upper')
for x in (0.35, 0.80, 1.20):
    box(x - 0.025, x + 0.025, SY + 0.13, SY + 0.245, 0.02, 0.10, DARK, 'Upper', 0.008)

# ---------- 전완(팔꿈치→손목) ----------
for s in (-1, 1):
    z0, z1 = sorted((s * 0.185, s * 0.262))
    plate(z0, z1, taper((EX, SY), (EX + 0.36, SY), 0.170, 0.150), ORANGE, 'Fore', 0.020)
    cyl((EX, SY, s * 0.262), (EX, SY, s * 0.290), 0.125, DARK, 'Fore', v=36, bevel=0.008)
    ring(EX, SY, s * 0.290, 0.098, 6, 'Fore')
motor((EX, SY, -0.285), (EX, SY, -0.50), 0.085, 'Fore')
box(EX + 0.22, EX + 0.50, SY - 0.150, SY + 0.150, -0.250, 0.250, ORANGE, 'Fore', 0.045)
cyl((EX + 0.48, SY, 0), (EX + 0.60, SY, 0), 0.150, DARK, 'Fore', v=40, r2=0.125, bevel=0.01)
cyl((EX + 0.60, SY, 0), (WX - 0.13, SY, 0), 0.118, ORANGE, 'Fore', v=40, r2=0.088, bevel=0.012)
for s in (-1, 1):  # 손목 포크
    z0, z1 = sorted((s * 0.052, s * 0.092))
    plate(z0, z1, taper((WX - 0.17, SY), (WX, SY), 0.085, 0.070), ORANGE, 'Fore', 0.012)
    cyl((WX, SY, s * 0.092), (WX, SY, s * 0.106), 0.050, DARK, 'Fore', v=28)
# 와이어 송급기와 스풀
box(EX + 0.24, EX + 0.50, SY + 0.150, SY + 0.170, -0.13, 0.13, STEEL, 'Fore', 0.004)
box(EX + 0.22, EX + 0.52, SY + 0.170, SY + 0.350, -0.10, 0.12, DARK, 'Fore', 0.018)
box(EX + 0.25, EX + 0.49, SY + 0.195, SY + 0.325, 0.118, 0.128, WHITE, 'Fore', 0.006)
cyl((EX + 0.31, SY + 0.26, 0.128), (EX + 0.31, SY + 0.26, 0.142), 0.030, STEEL, 'Fore', v=24)
cyl((EX + 0.42, SY + 0.26, 0.128), (EX + 0.42, SY + 0.26, 0.142), 0.030, STEEL, 'Fore', v=24)
tube([(EX + 0.52, SY + 0.26, 0), (EX + 0.70, SY + 0.27, 0), (EX + 1.00, SY + 0.21, 0), (EX + 1.24, SY + 0.17, 0.0), (WX - 0.02, SY + 0.10, 0)], 0.021, BLACK, 'Fore')
box(EX + 0.93, EX + 0.97, SY + 0.09, SY + 0.235, -0.03, 0.03, DARK, 'Fore', 0.006)

# ---------- 손목·용접 토치 ----------
cyl((WX, SY, -0.050), (WX, SY, 0.050), 0.062, CAST, 'Wrist', v=32)
cyl((WX + 0.03, SY, 0), (WX + 0.115, SY, 0), 0.054, DARK, 'Wrist', v=32)
cyl((WX + 0.115, SY, 0), (WX + 0.135, SY, 0), 0.062, STEEL, 'Wrist', v=32)
cyl((WX + 0.135, SY, 0), (WX + 0.215, SY, 0), 0.034, BLACK, 'Wrist', v=24)
cyl((WX + 0.215, SY, 0), (WX + 0.295, SY, 0), 0.020, STEEL, 'Wrist', v=20)
cyl((WX + 0.285, SY, 0), (WX + 0.385, SY, 0), 0.026, COPPER, 'Wrist', r2=0.019, v=24)
cyl((WX + 0.385, SY, 0), (WX + TOOL, SY, 0), 0.004, COPPER, 'Wrist', v=8, bevel=0)

finish(
    'robot',
    'Robot',
    {'Yaw': (0, YAW_Y, 0), 'Upper': (0, SY, 0), 'Fore': (EX, SY, 0), 'Wrist': (WX, SY, 0)},
    {'Upper': 'Yaw', 'Fore': 'Upper', 'Wrist': 'Fore'},
    views=((2.4, 2.6, 4.6), (3.6, 2.6, -3.6)),
    look=(1.3, 1.0, 0),
)
