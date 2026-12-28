"""완성 박스 → public/models/carton.glb

blender -b --factory-startup --python-exit-code 1 -P blender/carton.py [-- --preview out.png]

노드 Carton: 0.78 × 0.62 × 0.78 m, 원점 = 박스 중심. 컨베이어 제품과 팔레트 적재물이 함께 쓴다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

S, H = 0.39, 0.62
box(-S, S, 0, H - 0.004, -S, S, CARD, 'Carton', 0.010)
# 윗면 날개 두 장과 가운데 이음새, 테이프
box(-S + 0.002, S - 0.002, H - 0.004, H, 0.002, S - 0.002, CARD, 'Carton', 0.0015)
box(-S + 0.002, S - 0.002, H - 0.004, H, -S + 0.002, -0.002, CARD, 'Carton', 0.0015)
box(-S - 0.001, S + 0.001, H - 0.002, H + 0.0012, -0.032, 0.032, TAPE, 'Carton', 0)
for s in (-1, 1):
    a, b = sorted((s * (S - 0.002), s * (S + 0.0012)))
    box(a, b, H - 0.13, H + 0.0012, -0.032, 0.032, TAPE, 'Carton', 0)
    # 인쇄: 위쪽 화살표 2개와 라벨
    z0, z1 = sorted((s * (S - 0.002), s * (S + 0.0008)))
    for x in (0.17, 0.26):
        plate(z0, z1, [(x - 0.012, 0.36), (x + 0.012, 0.36), (x + 0.012, 0.44), (x + 0.032, 0.44), (x, 0.50), (x - 0.032, 0.44), (x - 0.012, 0.44)], DARK, 'Carton', 0)
    box(0.13, 0.30, 0.325, 0.337, z0, z1, DARK, 'Carton', 0)
    box(-0.30, -0.06, 0.14, 0.30, z0, z1, WHITE, 'Carton', 0)
    for i in range(11):
        w = 0.004 + (i * 7 % 3) * 0.003
        z2, z3 = sorted((s * S, s * (S + 0.0016)))
        box(-0.28 + i * 0.018, -0.28 + i * 0.018 + w, 0.19, 0.27, z2, z3, BLACK, 'Carton', 0)

finish('carton', 'CartonRoot', {'Carton': (0, H / 2, 0)}, size=1024, views=((1.2, 1.4, 1.6), (-1.2, 0.8, 1.4)), look=(0, 0.3, 0))
