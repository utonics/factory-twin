"""리프트형 무인 운반차 → public/models/agv.glb

blender -b --factory-startup --python-exit-code 1 -P blender/agv.py [-- --preview out.png] [--size 1024]

+x가 전진 방향. 웹에서 움직이는 노드: Deck(y 이동, 원점 = 상판 윗면 y 0.42), Wheels(축 z 회전),
발광: Led(상태 띠), Lamp(전조등), Beacon(경광등)
"""
import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

DECK = 0.42


def rect(hx, hz, c):
    """모서리를 c만큼 깎은 직사각형 윤곽"""
    return [(hx, -hz + c), (hx, hz - c), (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c), (-hx + c, -hz), (hx - c, -hz)]


# ---------- 차체 ----------
slab(0.035, 0.150, rect(0.89, 0.60, 0.10), BLACK, bevel=0.018)  # 범퍼
slab(0.150, 0.172, rect(0.845, 0.555, 0.19), DARK, bevel=0)
led = slab(0.156, 0.170, rect(0.862, 0.572, 0.19), LIGHT, 'Led', bevel=0)
# 흐림 처리 때 속이 비치지 않도록 위아래 면을 없애고 띠만 남긴다
bm = bmesh.new()
bm.from_mesh(led.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context='FACES_ONLY')
bm.to_mesh(led.data)
bm.free()
slab(0.172, 0.340, rect(0.86, 0.57, 0.19), YELLOW, bevel=0.022)
slab(0.336, 0.362, rect(0.83, 0.54, 0.18), DARK, bevel=0.008)
# 옆면: 점검 도어, 환기구, 바퀴
for s in (-1, 1):
    def side(x0, x1, y0, y1, out, mat, bevel=0.003):
        a, b = sorted((s * 0.566, s * (0.57 + out)))
        return box(x0, x1, y0, y1, a, b, mat, bevel=bevel)
    side(-0.50, -0.26, 0.195, 0.315, 0.004, YELLOW, 0.003)
    for i in range(5):
        side(-0.47, -0.29, 0.213 + i * 0.019, 0.222 + i * 0.019, 0.007, DARK, 0.001)
    side(0.52, 0.535, 0.21, 0.30, 0.012, DARK, 0.004)
    for x in (-0.60, 0.60):  # 비상정지
        cyl((x, 0.262, s * 0.568), (x, 0.262, s * 0.578), 0.034, DARK, v=28, bevel=0.002)
        cyl((x, 0.262, s * 0.578), (x, 0.262, s * 0.602), 0.023, RED, v=28, bevel=0.006)
    # 구동 바퀴와 바퀴 홈
    a, b = sorted((s * 0.585, s * 0.603))
    box(-0.13, 0.13, 0.030, 0.142, a, b, DARK, bevel=0.004)
    cyl((0, 0.075, s * 0.575), (0, 0.075, s * 0.612), 0.074, BLACK, 'Wheels', v=36, bevel=0.006)
    cyl((0, 0.075, s * 0.612), (0, 0.075, s * 0.617), 0.046, STEEL, 'Wheels', v=28, bevel=0.002)
    for i in range(5):
        t = i / 5 * math.tau
        cyl((math.cos(t) * 0.030, 0.075 + math.sin(t) * 0.030, s * 0.617), (math.cos(t) * 0.030, 0.075 + math.sin(t) * 0.030, s * 0.622), 0.006, DARK, 'Wheels', v=6, bevel=0)
    # 라벨(양쪽 모두 바로 읽히게 방향을 맞춘다)
    z = s * 0.5712
    x0, x1 = (-0.20, 0.40) if s > 0 else (0.40, -0.20)
    quad([(x0, 0.184, z), (x1, 0.184, z), (x1, 0.334, z), (x0, 0.334, z)], AGV_DECAL, 'Decal', ((0, 0.5), (1, 0.5), (1, 1), (0, 1)))
    # 범퍼 경고 줄무늬
    for u0, u1 in ((-0.72, -0.24), (0.24, 0.72)):
        a0, a1 = (u0, u1) if s > 0 else (u1, u0)
        zz = s * 0.6008
        quad([(a0, 0.062, zz), (a1, 0.062, zz), (a1, 0.122, zz), (a0, 0.122, zz)], AGV_DECAL, 'Decal', ((0, 0.02), (1, 0.02), (1, 0.48), (0, 0.48)))

# 앞면: 전조등, 3D 카메라 / 뒷면: 충전 단자
box(0.852, 0.868, 0.196, 0.316, -0.31, 0.31, BLACK, bevel=0.006)
for s in (-1, 1):
    a, b = sorted((s * 0.13, s * 0.28))
    box(0.866, 0.8725, 0.242, 0.270, a, b, LIGHT, 'Lamp', 0.003)
box(0.866, 0.884, 0.226, 0.286, -0.075, 0.075, DARK, bevel=0.007)
for z in (-0.045, 0.045):
    cyl((0.884, 0.256, z), (0.888, 0.256, z), 0.016, BLACK, v=24, bevel=0.001)
box(-0.868, -0.852, 0.196, 0.316, -0.24, 0.24, DARK, bevel=0.006)
for y in (0.226, 0.272):
    box(-0.876, -0.866, y - 0.010, y + 0.014, -0.17, 0.17, COPPER, bevel=0.003)
for x, zs in ((0.8908, (-0.42, 0.42)), (-0.8908, (0.42, -0.42))):  # 앞뒤 범퍼 줄무늬
    z0, z1 = (zs[1], zs[0]) if x > 0 else (zs[1], zs[0])
    quad([(x, 0.062, z0), (x, 0.062, z1), (x, 0.122, z1), (x, 0.122, z0)], AGV_DECAL, 'Decal', ((0, 0.02), (1, 0.02), (1, 0.48), (0, 0.48)))

# 안전 라이다(대각선 두 모서리)
for x, z in ((0.785, 0.495), (-0.785, -0.495)):
    cyl((x, 0.150, z), (x, 0.205, z), 0.066, DARK, v=36, bevel=0.004)
    cyl((x, 0.205, z), (x, 0.262, z), 0.056, BLACK, v=36, bevel=0)
    cyl((x, 0.262, z), (x, 0.325, z), 0.068, YELLOW, v=36, bevel=0.010)
# 상판 네 모서리 볼트, 앞쪽 조작부, 뒤쪽 경광등
bolts([(x, 0.362, z) for x in (-0.72, 0.72) for z in (-0.40, 0.40)], (0, 1, 0), r=0.012)
box(0.645, 0.775, 0.360, 0.378, -0.20, 0.20, BLACK, bevel=0.005)
for i, m in enumerate((GREEN, WHITE, BLUE, RED)):
    cyl((0.71, 0.378, -0.13 + i * 0.085), (0.71, 0.388, -0.13 + i * 0.085), 0.016, m, v=24, bevel=0.003)
cyl((-0.725, 0.360, 0.30), (-0.725, 0.385, 0.30), 0.052, BLACK, v=32, bevel=0.004)
cyl((-0.725, 0.385, 0.30), (-0.725, 0.440, 0.30), 0.042, LIGHT, 'Beacon', r2=0.034, v=32, bevel=0.008)
cyl((-0.725, 0.360, -0.30), (-0.725, 0.385, -0.30), 0.020, BLACK, v=20)
cyl((-0.725, 0.385, -0.30), (-0.725, 0.520, -0.30), 0.006, BLACK, v=10, bevel=0)

# ---------- 리프트 상판 ----------
box(-0.575, 0.575, DECK - 0.040, DECK - 0.006, -0.50, 0.50, CAST, 'Deck', 0.008)
for z in (-0.36, -0.12, 0.12, 0.36):  # 미끄럼 방지 고무
    box(-0.54, 0.54, DECK - 0.008, DECK, z - 0.055, z + 0.055, BLACK, 'Deck', 0.003)
for x in (-0.42, 0.42):
    for z in (-0.34, 0.34):
        cyl((x, 0.200, z), (x, DECK - 0.040, z), 0.034, STEEL, 'Deck', v=24, bevel=0)

finish('agv', 'Agv', {'Deck': (0, DECK, 0), 'Wheels': (0, 0.075, 0)}, views=((1.9, 1.3, 2.3), (-2.1, 1.4, -1.9)), look=(0, 0.2, 0))
