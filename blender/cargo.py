"""목재 팔레트와 원자재 상자 → public/models/cargo.glb

blender -b --factory-startup --python-exit-code 1 -P blender/cargo.py [-- --preview out.png]

노드(원점 = 바닥 중심): Pallet 1.1 × 0.14 × 1.1, Tote 0.46 × 0.46 × 0.46,
ToteStack(상자 8개, 창고 랙용 간략 형상). 웹에서 인스턴싱하므로 삼각형 수를 아낀다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

TOTE = material('Tote', (0.075, 0.235, 0.42), 0, 0.48, grime=0.3)
INSIDE = material('ToteInside', (0.045, 0.14, 0.25), 0, 0.6, grime=0.1)
WOOD_X, WOOD_Z = wood('WoodX', 'x'), wood('WoodZ', 'z')

# ---------- 팔레트 ----------
S = 0.55
for i, w in enumerate((0.145, 0.10, 0.10, 0.145, 0.10, 0.10, 0.145)):  # 상판
    z = -S + 0.0725 + i * (2 * S - 0.145) / 6
    box(-S, S, 0.119, 0.14, z - w / 2, z + w / 2, WOOD_X, 'Pallet', 0)
for x in (-S + 0.05, 0, S - 0.05):
    box(x - 0.05, x + 0.05, 0.098, 0.119, -S, S, WOOD_Z, 'Pallet', 0)
    box(x - 0.05, x + 0.05, 0.0, 0.020, -S, S, WOOD_Z, 'Pallet', 0)
    for z in (-S + 0.0725, 0, S - 0.0725):
        box(x - 0.048, x + 0.048, 0.020, 0.098, z - 0.07, z + 0.07, WOOD_X, 'Pallet', 0)


# ---------- 원자재 상자 ----------
def tote(cx, cz, y, group, detail, filled=True):
    r, t, h = 0.215, 0.012, 0.455
    bx = lambda x0, x1, y0, y1, z0, z1, m: box(cx + x0, cx + x1, y + y0, y + y1, cz + z0, cz + z1, m, group, 0)
    if detail:
        bx(-r, r, 0.0, 0.03, -r, r, INSIDE)
        for s in (-1, 1):
            a, b = sorted((s * r, s * (r - t)))
            bx(a, b, 0.0, h - 0.03, -r, r, TOTE)
            bx(-r + t, r - t, 0.0, h - 0.03, a, b, TOTE)
    else:
        bx(-r, r, 0.0, h - 0.10, -r, r, TOTE)
        for s in (-1, 1):
            a, b = sorted((s * r, s * (r - t)))
            bx(a, b, h - 0.10, h - 0.03, -r, r, TOTE)
            bx(-r + t, r - t, h - 0.10, h - 0.03, a, b, TOTE)
    e = 0.229
    for s in (-1, 1):  # 테두리
        a, b = sorted((s * e, s * (r - t - 0.004)))
        bx(a, b, h - 0.045, h, -e, e, TOTE)
        bx(-r + t + 0.004, r - t - 0.004, h - 0.045, h, a, b, TOTE)
        z0, z1 = sorted((s * r, s * (r + 0.004)))
        bx(-0.075, 0.075, 0.13, 0.23, z0, z1, WHITE)  # 라벨
        z2, z3 = sorted((s * (r + 0.004), s * (r + 0.0052)))
        if detail:
            for i in range(9):
                bx(-0.060 + i * 0.013, -0.060 + i * 0.013 + 0.004 + (i * 5 % 3) * 0.002, 0.145, 0.19, z2, z3, BLACK)
            bx(-0.060, 0.030, 0.203, 0.215, z2, z3, BLACK)
        z4, z5 = sorted((s * r, s * (r + 0.003)))
        bx(-0.07, 0.07, 0.325, 0.365, z4, z5, BLACK)  # 손잡이 홈
        bx(z4, z5, 0.325, 0.365, -0.07, 0.07, BLACK)
        if detail:
            z6, z7 = sorted((s * r, s * (r + 0.011)))
            for u in (-0.195, -0.115, 0.115, 0.195):  # 세로 보강 살
                bx(u - 0.007, u + 0.007, 0.0, h - 0.045, z6, z7, TOTE)
                bx(z6, z7, 0.0, h - 0.045, u - 0.007, u + 0.007, TOTE)
            bx(-r, r, 0.265, 0.279, z6, z7, TOTE)
            bx(z6, z7, 0.265, 0.279, -r, r, TOTE)
    # 담긴 부품: 절단한 강재 블록
    for i in range(3 if filled else 0):
        for j in range(3):
            top = h - 0.075 - ((i * 3 + j * 5) % 4) * 0.012
            x, z = (i - 1) * 0.128, (j - 1) * 0.128
            box(cx + x - 0.056, cx + x + 0.056, y + (0.03 if detail else h - 0.11), y + top, cz + z - 0.056, cz + z + 0.056, STEEL if (i + j) % 3 else CAST, group, 0.006 if detail else 0)


tote(1.2, 0, 0, 'Tote', True)
for layer in range(2):
    for x in (-0.27, 0.27):
        for z in (-0.27, 0.27):
            tote(2.6 + x, z, layer * 0.46, 'ToteStack', False, filled=layer == 1)

finish('cargo', 'Cargo', {'Pallet': (0, 0, 0), 'Tote': (1.2, 0, 0), 'ToteStack': (2.6, 0, 0)}, size=2048, views=((1.6, 1.9, 3.2), (3.2, 1.6, -2.6)), look=(1.3, 0.25, 0))
