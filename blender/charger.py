"""AGV 충전기와 바닥 충전판 → public/models/charger.glb

blender -b --factory-startup --python-exit-code 1 -P blender/charger.py [-- --preview out.png] [--size 1024]

원점 = 충전 베이 중심 바닥. 충전기는 앞쪽(z 1.3)에 낮게 두어 베이 안 AGV를 가리지 않게 한다.
발광: Led(충전 상태), Screen
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

Z = 1.30
box(-0.40, 0.40, 0, 0.07, Z - 0.20, Z + 0.20, BLACK, bevel=0.008)
box(-0.42, 0.42, 0.07, 0.84, Z - 0.21, Z + 0.21, WHITE, bevel=0.035)
box(-0.36, 0.36, 0.30, 0.78, Z + 0.205, Z + 0.216, DARK, bevel=0.006)
quad([(-0.33, 0.53, Z + 0.2175), (-0.05, 0.53, Z + 0.2175), (-0.05, 0.75, Z + 0.2175), (-0.33, 0.75, Z + 0.2175)], SCREEN, 'Screen')
label(-0.02, 0.56, 0.36, 0.18, Z + 0.2175, (0, 0.25, 0.5, 0.5), mat=SITE_DECAL)
for i, m in enumerate((GREEN, WHITE)):
    cyl((0.06 + i * 0.09, 0.43, Z + 0.214), (0.06 + i * 0.09, 0.43, Z + 0.230), 0.024, m, v=24, bevel=0.003)
cyl((0.27, 0.43, Z + 0.214), (0.27, 0.43, Z + 0.222), 0.046, YELLOW, v=28, bevel=0.002)
cyl((0.27, 0.43, Z + 0.222), (0.27, 0.43, Z + 0.258), 0.030, RED, v=28, bevel=0.008)
for i in range(6):
    box(-0.30, 0.30, 0.115 + i * 0.026, 0.127 + i * 0.026, Z + 0.206, Z + 0.216, DARK, bevel=0.001)
box(-0.405, 0.405, 0.835, 0.855, Z - 0.19, Z + 0.19, DARK, bevel=0.008)
box(-0.36, 0.36, 0.850, 0.868, Z - 0.03, Z + 0.03, LIGHT, 'Led', 0.004)
# 옆 케이블
tube([(0.42, 0.34, Z), (0.56, 0.30, Z - 0.02), (0.60, 0.08, Z - 0.14), (0.58, 0.022, Z - 0.42), (0.42, 0.022, 0.52), (0.30, 0.022, 0.34)], 0.022, BLACK)
cyl((0.41, 0.34, Z), (0.47, 0.335, Z), 0.036, DARK, v=20)
# 바닥 충전판
box(-0.36, 0.36, 0, 0.018, -0.34, 0.34, DARK, bevel=0.008)
for z in (-0.15, 0.15):
    box(-0.26, 0.26, 0.016, 0.024, z - 0.055, z + 0.055, COPPER, bevel=0.003)
for z in (-0.30, 0.30):
    box(-0.34, 0.34, 0.017, 0.0195, z - 0.015, z + 0.015, YELLOW, bevel=0)
# 보호 기둥
for x in (-0.72, 0.80):
    cyl((x, 0, Z), (x, 0.62, Z), 0.050, YELLOW, v=24, bevel=0.014)
    cyl((x, 0, Z), (x, 0.012, Z), 0.10, DARK, v=24)
    cyl((x, 0.42, Z), (x, 0.50, Z), 0.0512, BLACK, v=24, bevel=0)

finish('charger', 'Charger', {}, size=1024, views=((1.8, 1.5, 3.6), (-1.9, 1.7, -1.6)), look=(0, 0.35, 0.7))
