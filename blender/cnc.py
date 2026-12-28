"""CNC 머시닝센터 모델 생성 → 베이크 → public/models/cnc.glb

blender -b --factory-startup --python-exit-code 1 -P blender/cnc.py [-- --preview out.png] [--size 2048]

좌표는 웹 장면과 같은 (x, 위쪽 y, 앞쪽 z), 단위 m. 컨베이어(폭 1.2, 높이 0.93)가 x축으로 관통한다.
웹에서 움직이는 노드: DoorL, DoorR(x 이동), Spindle(y 이동), Tool(y 회전), 발광: Light, Screen
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument('--preview')
ap.add_argument('--size', type=int, default=2048)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
ROOT = Path(__file__).resolve().parent.parent
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'NONE'):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        break
    except TypeError:
        continue
for dev in prefs.devices:
    dev.use = dev.type == prefs.compute_device_type
scene.cycles.device = 'GPU' if prefs.compute_device_type != 'NONE' else 'CPU'


def P(x, y, z):
    """웹 좌표 → Blender 좌표"""
    return Vector((x, -z, y))


# ---------- 재질 ----------
def material(name, color, metal, rough, wear=0.0, grime=0.25):
    """도장·금속 재질. 얼룩, 모서리 벗겨짐은 베이크로 텍스처에 굽는다."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    bsdf = n['Principled BSDF']
    geo = n.new('ShaderNodeNewGeometry')
    big = n.new('ShaderNodeTexNoise')
    big.inputs['Scale'].default_value = 2.2
    big.inputs['Detail'].default_value = 8
    fine = n.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 38
    fine.inputs['Detail'].default_value = 4
    for t in (big, fine):
        l.new(geo.outputs['Position'], t.inputs['Vector'])

    def math_node(op, a, b):
        x = n.new('ShaderNodeMath')
        x.operation = op
        x.use_clamp = True
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                l.new(v, x.inputs[i])
        return x.outputs[0]

    def mix(fac, a, b):
        x = n.new('ShaderNodeMix')
        x.data_type = 'RGBA'
        l.new(fac, x.inputs['Factor'])
        for sock, v in ((x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(v, tuple):
                sock.default_value = (*v, 1)
            else:
                l.new(v, sock)
        return x.outputs[2]

    # 아래쪽으로 갈수록 때가 탄다
    sep = n.new('ShaderNodeSeparateXYZ')
    l.new(geo.outputs['Position'], sep.inputs[0])
    low = math_node('SUBTRACT', 1.0, math_node('MULTIPLY', sep.outputs['Z'], 1.4))
    dirt = math_node('MULTIPLY', math_node('ADD', math_node('MULTIPLY', low, 0.9), 0.25), math_node('MULTIPLY', big.outputs['Factor'], grime * 1.6))
    col = mix(dirt, color, tuple(c * 0.35 + 0.02 for c in color))
    rough_v = math_node('ADD', rough - 0.08, math_node('MULTIPLY', big.outputs['Factor'], 0.2))
    metal_v = math_node('ADD', metal, 0.0)
    if wear > 0:
        bev = n.new('ShaderNodeBevel')
        bev.samples = 8
        bev.inputs['Radius'].default_value = 0.012
        dot = n.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        l.new(bev.outputs[0], dot.inputs[0])
        l.new(geo.outputs['Normal'], dot.inputs[1])
        edge = math_node('MULTIPLY', math_node('SUBTRACT', 0.985, dot.outputs['Value']), 9.0)
        chips = math_node('MULTIPLY', math_node('SUBTRACT', fine.outputs['Factor'], 0.52), 9.0)
        mask = math_node('MULTIPLY', math_node('MULTIPLY', edge, chips), wear)
        col = mix(mask, col, (0.36, 0.36, 0.35))
        metal_v = math_node('MAXIMUM', metal_v, mask)
    l.new(col, bsdf.inputs['Base Color'])
    l.new(rough_v, bsdf.inputs['Roughness'])
    l.new(metal_v, bsdf.inputs['Metallic'])
    m['bake'] = True
    return m


WHITE = material('White', (0.70, 0.71, 0.70), 0, 0.36, wear=0.5, grime=0.34)
DARK = material('Graphite', (0.040, 0.045, 0.052), 0, 0.42, wear=0.6)
BLUE = material('Accent', (0.012, 0.085, 0.24), 0, 0.33, wear=0.5)
STEEL = material('Steel', (0.50, 0.51, 0.52), 1, 0.34, grime=0.5)
CAST = material('Cast', (0.20, 0.22, 0.23), 1, 0.52, grime=0.5)
BLACK = material('Rubber', (0.018, 0.018, 0.019), 0, 0.72, grime=0.1)
RED = material('Red', (0.55, 0.012, 0.010), 0, 0.35, grime=0.05)
YELLOW = material('Yellow', (0.72, 0.40, 0.010), 0, 0.40, wear=0.4)
GREEN = material('Green', (0.02, 0.32, 0.08), 0, 0.35, grime=0.05)


def simple(name, color, rough, emission=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Alpha'].default_value = alpha
    if emission:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emission
    return m


GLASS = simple('Glass', (0.10, 0.14, 0.15), 0.04, alpha=0.22)
LIGHT = simple('LightMat', (0.92, 0.96, 1.0), 0.5, emission=6)
SCREEN = simple('ScreenMat', (0.01, 0.03, 0.05), 0.2, emission=1)

# ---------- 형상 도우미 ----------
parts: dict[str, list] = {}


def add(obj, mat, group, bevel=0.0, seg=2):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if bevel:
        b = obj.modifiers.new('b', 'BEVEL')
        b.width = bevel
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(40)
    parts.setdefault(group, []).append(obj)
    return obj


def box(x0, x1, y0, y1, z0, z1, mat, group='Body', bevel=0.008, rot_x=0.0):
    c = P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.object
    o.scale = (abs(x1 - x0), abs(z1 - z0), abs(y1 - y0))
    o.rotation_euler.x = rot_x
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return add(o, mat, group, min(bevel, min(o.dimensions) * 0.35))


def cyl(a, b, r, mat, group='Body', r2=None, v=20, bevel=0.004):
    """두 점(웹 좌표)을 잇는 원기둥"""
    pa, pb = P(*a), P(*b)
    d = pb - pa
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r if r2 is None else r2, depth=d.length, location=(pa + pb) / 2)
    o = bpy.context.object
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return add(o, mat, group, min(bevel, r * 0.3))


def tube(points, r, mat, group='Body'):
    """부드럽게 휘는 배관·케이블"""
    cu = bpy.data.curves.new('tube', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.resolution_u = 6
    s = cu.splines.new('BEZIER')
    s.bezier_points.add(len(points) - 1)
    for bp, p in zip(s.bezier_points, points):
        bp.co = P(*p)
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('tube', cu)
    scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    return add(bpy.context.object, mat, group)


def prism(x0, x1, outline, mat, group='Body', bevel=0.008):
    """(y, z) 윤곽을 x 방향으로 밀어낸 판"""
    n = len(outline)
    me = bpy.data.meshes.new('prism')
    verts = [P(x, y, z) for x in (x0, x1) for y, z in outline]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('prism', me)
    scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return add(o, mat, group, bevel)


def bolts(points, normal, r=0.012, group='Body'):
    n = Vector(normal)
    for p in points:
        q = Vector(p) + n * 0.008
        cyl(p, tuple(q), r, STEEL, group, v=6, bevel=0)


def quad(corners, mat, group, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new('quad')
    me.from_pydata([P(*c) for c in corners], [], [(0, 1, 2, 3)])
    layer = me.uv_layers.new(name='UVMap')
    for i, t in enumerate(uv):
        layer.data[i].uv = t
    o = bpy.data.objects.new('quad', me)
    scene.collection.objects.link(o)
    return add(o, mat, group)


# ---------- 외장 ----------
W = 1.5
F = 1.20  # 전면
B = -1.40  # 후면
H = 2.50
# 하부 프레임과 레벨링 풋
box(-1.42, 1.42, 0.09, 0.22, B + 0.08, F - 0.08, DARK)
for x in (-1.3, 0, 1.3):
    for z in (B + 0.2, F - 0.2):
        cyl((x, 0, z), (x, 0.03, z), 0.075, STEEL)
        cyl((x, 0.03, z), (x, 0.1, z), 0.022, STEEL)
# 하부 전면 패널 3장(이음새 8mm)
for x0, x1 in ((-W, -0.704), (-0.696, 0.696), (0.704, W)):
    box(x0, x1, 0.22, 0.84, F - 0.06, F, WHITE, bevel=0.014)
box(-W, W, 0.848, 0.925, F - 0.07, F + 0.015, DARK, bevel=0.012)
box(-W, W, 0.30, 0.335, F - 0.05, F + 0.004, BLUE)
bolts([(x, y, F) for x in (-1.44, -0.76, 0.76, 1.44) for y in (0.40, 0.78)], (0, 0, 1))
# 점검문 손잡이와 통풍구
box(-0.18, 0.18, 0.62, 0.66, F, F + 0.03, DARK)
for i in range(9):
    box(0.86, 1.34, 0.42 + i * 0.030, 0.434 + i * 0.030, F - 0.01, F + 0.008, DARK, bevel=0.003, rot_x=0.5)
# 측면: 컨베이어 통로(z ±0.66, y 0.70~1.52)를 비운다
for s in (-1, 1):
    a, b = sorted((s * W, s * (W - 0.06)))
    box(a, b, 0.22, 0.70, B, F - 0.065, WHITE)
    box(a, b, 1.52, H, B, -0.004, WHITE)
    prism(a, b, [(1.52, 0.004), (1.52, F - 0.065), (2.125, F - 0.065), (H - 0.045, 0.004)], WHITE)
    box(a, b, 0.708, 1.512, 0.66, F - 0.065, WHITE)
    box(a, b, 0.708, 1.512, B, -0.66, WHITE)
    # 통로 테두리와 고무 스트립 커튼
    a, b = sorted((s * W, s * (W + 0.045)))
    box(a, b, 0.66, 0.71, -0.72, 0.72, DARK)
    box(a, b, 1.50, 1.57, -0.72, 0.72, DARK)
    box(a, b, 0.71, 1.50, 0.655, 0.72, DARK)
    box(a, b, 0.71, 1.50, -0.72, -0.655, DARK)
    for i in range(12):
        z = -0.6 + i * 0.109
        box(s * (W - 0.03) - 0.004, s * (W - 0.03) + 0.004, 1.345 + random.uniform(-0.01, 0.012), 1.51, z - 0.05, z + 0.05, BLACK, bevel=0.002)
    # 측면 이음 볼트, 경고 줄
    bolts([(s * W, y, z) for y in (1.66, 2.38) for z in (-1.3, -0.7, -0.1)], (s, 0, 0))
# 후면, 지붕(앞쪽은 유리로 비워 위에서도 내부가 보인다)
box(-W, W, 0.22, H, B, B + 0.05, WHITE)
box(-W, W, H - 0.05, H, B, -0.02, WHITE, bevel=0.016)
box(-W, W, H - 0.07, H + 0.012, -0.03, 0.05, DARK)
# 전면 고정 패널과 상부 보
for s in (-1, 1):
    a, b = sorted((s * 0.72, s * W))
    box(a, b, 0.93, 2.06, F - 0.10, F - 0.05, WHITE, bevel=0.014)
box(-W, W, 2.06, 2.16, F - 0.12, F, DARK, bevel=0.014)
box(-W, W, 0.925, 0.955, F - 0.10, F + 0.05, STEEL)  # 도어 하부 레일
box(-W, W, 2.03, 2.06, F - 0.05, F + 0.05, STEEL)  # 도어 상부 레일
# 경사 유리 지지대
SLOPE = [(2.14, F - 0.06), (H - 0.02, 0.0)]
for x in (-W + 0.03, -0.5, 0.5, W - 0.03):
    cyl((x, SLOPE[0][0], SLOPE[0][1]), (x, SLOPE[1][0], SLOPE[1][1]), 0.028, DARK, v=4, bevel=0.003)
for x0, x1 in ((-W + 0.05, -0.52), (-0.48, 0.48), (0.52, W - 0.05)):
    quad([(x0, *SLOPE[0]), (x1, *SLOPE[0]), (x1, *SLOPE[1]), (x0, *SLOPE[1])], GLASS, 'Glass')

# ---------- 내부 ----------
box(-1.43, 1.43, 0.90, 2.42, -0.84, -0.80, STEEL)
for i in range(7):  # 신축 커버 주름
    box(-0.52 + i * 0.004, 0.52 - i * 0.004, 1.02 + i * 0.19, 1.20 + i * 0.19, -0.80, -0.745 + i * 0.006, STEEL, bevel=0.005)
for x in (-0.40, 0.40):  # Z축 가이드
    box(x - 0.035, x + 0.035, 1.05, 2.42, -0.74, -0.68, CAST)
for s in (-1, 1):  # 경사 칩 받이
    box(-1.42, 1.42, 0.60, 0.63, s * 0.66 - 0.2, s * 0.66 + 0.2, STEEL, rot_x=s * 0.35)
box(-1.40, 1.40, 0.56, 0.60, -0.80, 1.05, CAST)
for x in (-0.46, 0.46):  # 공작물 클램프
    for s in (-1, 1):
        box(x - 0.05, x + 0.05, 0.93, 1.06, s * 0.53 - 0.05, s * 0.53 + 0.05, CAST)
        cyl((x, 1.0, s * 0.48), (x, 1.0, s * 0.40), 0.018, STEEL, v=12)
for x0, x1 in ((-1.25, -0.62), (0.62, 1.25)):
    box(x0, x1, 2.36, 2.42, -0.35, -0.24, DARK)
    box(x0 + 0.02, x1 - 0.02, 2.348, 2.362, -0.335, -0.255, LIGHT, 'Light', bevel=0)

# 공구 매거진(왼쪽 안쪽 디스크)
MX, MY, MZ = -0.98, 1.92, -0.62
cyl((MX, MY, MZ - 0.12), (MX, MY, MZ + 0.02), 0.31, DARK, v=40)
cyl((MX, MY, MZ + 0.02), (MX, MY, MZ + 0.06), 0.10, STEEL, v=24)
for i in range(14):
    a = i / 14 * math.tau
    x, y = MX + math.cos(a) * 0.25, MY + math.sin(a) * 0.25
    cyl((x, y, MZ), (x, y, MZ + 0.09), 0.032, STEEL, v=14)
    cyl((x, y, MZ + 0.09), (x, y, MZ + 0.09 + random.uniform(0.05, 0.14)), random.uniform(0.008, 0.018), CAST, v=10)

# ---------- 지붕 설비 ----------
box(-0.42, 0.42, H, H + 0.30, -1.12, -0.42, DARK, bevel=0.03)  # Z축 구동부
cyl((0, H + 0.30, -0.77), (0, H + 0.56, -0.77), 0.105, CAST, v=28)
cyl((0, H + 0.56, -0.77), (0, H + 0.64, -0.77), 0.085, BLACK, v=28)
for i in range(6):
    cyl((0, H + 0.33 + i * 0.036, -0.77), (0, H + 0.346 + i * 0.036, -0.77), 0.122, CAST, v=28, bevel=0)
cyl((-1.02, H + 0.06, -0.95), (-1.02, H + 0.52, -0.95), 0.20, WHITE, v=36, bevel=0.02)  # 미스트 집진기
cyl((-1.02, H + 0.52, -0.95), (-1.02, H + 0.60, -0.95), 0.15, DARK, v=36)
cyl((-1.02, H, -0.95), (-1.02, H + 0.06, -0.95), 0.23, DARK, v=36)
cyl((-1.02, H + 0.22, -0.95), (-1.02, H + 0.27, -0.95), 0.204, BLUE, v=36, bevel=0)
tube([(-0.84, H + 0.3, -0.95), (-0.66, H + 0.28, -0.9), (-0.62, H + 0.1, -0.6), (-0.62, H - 0.02, -0.45)], 0.055, BLACK)
box(0.62, 1.38, H, H + 0.10, -1.30, -0.62, WHITE, bevel=0.015)  # 배전 덕트와 냉각팬
for x in (0.81, 1.19):
    cyl((x, H + 0.10, -0.96), (x, H + 0.135, -0.96), 0.155, DARK, v=32)
    cyl((x, H + 0.135, -0.96), (x, H + 0.15, -0.96), 0.045, STEEL, v=20)
    for i in range(8):
        a = i / 8 * math.tau
        cyl((x, H + 0.142, -0.96), (x + math.cos(a) * 0.15, H + 0.142, -0.96 + math.sin(a) * 0.15), 0.005, STEEL, v=6, bevel=0)
for i in range(3):
    dz = i * 0.045
    tube([(0.42, H + 0.1, -0.66 - dz), (0.52, H + 0.12, -0.66 - dz), (0.58, H + 0.05, -0.7 - dz), (0.66, H + 0.05, -0.74 - dz)], 0.016, BLACK)

# ---------- 후면 전장함·칩 컨베이어·절삭유 탱크 ----------
box(0.10, 1.42, 0.12, 2.22, B - 0.42, B - 0.01, WHITE, bevel=0.016)
box(0.755, 0.765, 0.16, 2.18, B - 0.425, B - 0.40, DARK, bevel=0)
box(-1.40, 0.02, 0.05, 0.52, B - 0.62, B - 0.02, DARK, bevel=0.02)
cyl((-0.30, 0.52, B - 0.32), (-0.30, 0.86, B - 0.32), 0.075, BLUE, v=24)
cyl((-0.30, 0.86, B - 0.32), (-0.30, 0.94, B - 0.32), 0.085, BLACK, v=24)
tube([(-0.30, 0.60, B - 0.24), (-0.30, 0.66, B - 0.12), (-0.20, 1.1, B - 0.05), (-0.20, 1.9, B - 0.04), (-0.25, 2.45, B - 0.03), (-0.3, H + 0.05, B + 0.25)], 0.022, BLACK)
box(-1.32, -0.72, 0.50, 0.78, B - 0.75, B - 0.05, CAST, rot_x=0.45)

# ---------- 조작반(스윙 암) ----------
PX, PZ = 1.12, F + 0.27
cyl((1.40, 2.13, F - 0.03), (1.40, 2.13, F + 0.27), 0.032, DARK)
cyl((1.40, 2.13, F + 0.27), (PX, 2.13, PZ), 0.032, DARK)
cyl((PX, 2.13, PZ), (PX, 1.80, PZ), 0.032, DARK)
box(PX - 0.27, PX + 0.27, 1.06, 1.82, PZ - 0.06, PZ + 0.05, DARK, bevel=0.018)
box(PX - 0.25, PX + 0.25, 1.36, 1.80, PZ + 0.045, PZ + 0.058, WHITE, bevel=0.006)
SX0, SX1, SY0, SY1, SZ = PX - 0.205, PX + 0.205, 1.44, 1.755, PZ + 0.0600
box(SX0 - 0.012, SX1 + 0.012, SY0 - 0.012, SY1 + 0.012, PZ + 0.05, PZ + 0.0595, BLACK, bevel=0.003)
quad([(SX0, SY0, SZ), (SX1, SY0, SZ), (SX1, SY1, SZ), (SX0, SY1, SZ)], SCREEN, 'Screen')
for r in range(4):
    for c in range(9):
        x, y = PX - 0.205 + c * 0.032, 1.315 - r * 0.036
        m = {(3, 7): GREEN, (3, 8): RED, (0, 8): YELLOW}.get((r, c), WHITE if c < 6 else STEEL)
        box(x - 0.012, x + 0.012, y - 0.012, y + 0.012, PZ + 0.048, PZ + 0.058, m, bevel=0.003)
cyl((PX + 0.17, 1.27, PZ + 0.05), (PX + 0.17, 1.27, PZ + 0.058), 0.052, YELLOW, v=28)
cyl((PX + 0.17, 1.27, PZ + 0.058), (PX + 0.17, 1.27, PZ + 0.080), 0.018, STEEL)
cyl((PX + 0.17, 1.27, PZ + 0.080), (PX + 0.17, 1.27, PZ + 0.105), 0.036, RED, v=28, bevel=0.008)
cyl((PX + 0.17, 1.13, PZ + 0.05), (PX + 0.17, 1.13, PZ + 0.075), 0.045, STEEL, v=32)
cyl((PX + 0.19, 1.15, PZ + 0.075), (PX + 0.19, 1.15, PZ + 0.10), 0.009, BLACK)

# ---------- 라벨 ----------
decal = bpy.data.materials.new('Decal')
decal.use_nodes = True
tex = decal.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load(str(ROOT / 'blender' / 'textures' / 'cnc_decals.png'))
bs = decal.node_tree.nodes['Principled BSDF']
bs.inputs['Roughness'].default_value = 0.4
decal.node_tree.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
decal.node_tree.links.new(tex.outputs['Alpha'], bs.inputs['Alpha'])


def label(x, y, w, h, z, uv):
    u0, v0, u1, v1 = uv
    quad([(x, y, z), (x + w, y, z), (x + w, y + h, z), (x, y + h, z)], decal, 'Decal', ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))


box(-1.42, -0.82, 0.50, 0.77, F - 0.02, F + 0.006, DARK, bevel=0.004)
label(-1.40, 0.505, 0.56, 0.26, F + 0.0075, (0, 0.52, 1, 1))
label(0.78, 0.70, 0.12, 0.12, F + 0.0015, (0, 0, 0.5, 0.5))
label(-1.42, 1.60, 0.17, 0.17, F - 0.0485, (0, 0, 0.5, 0.5))
label(-1.42, 1.40, 0.17, 0.17, F - 0.0485, (0.5, 0, 1, 0.5))

# ---------- 도어(좌우로 0.66m 열림) ----------
for name, s in (('DoorL', -1), ('DoorR', 1)):
    a, b = sorted((s * 0.004, s * 0.735))
    z0, z1 = F - 0.035, F + 0.03
    box(a, b, 0.96, 1.05, z0, z1, WHITE, name, 0.012)
    box(a, b, 1.95, 2.03, z0, z1, WHITE, name, 0.012)
    box(a, a + 0.085, 1.05, 1.95, z0, z1, WHITE, name, 0.012)
    box(b - 0.085, b, 1.05, 1.95, z0, z1, WHITE, name, 0.012)
    for x0, x1, y0, y1 in ((a + 0.08, b - 0.08, 1.045, 1.065), (a + 0.08, b - 0.08, 1.935, 1.955), (a + 0.08, a + 0.1, 1.05, 1.95), (b - 0.1, b - 0.08, 1.05, 1.95)):
        box(x0, x1, y0, y1, F - 0.012, F + 0.022, BLACK, name, 0.004)
    hx = s * 0.045
    cyl((hx, 1.28, z1 + 0.045), (hx, 1.72, z1 + 0.045), 0.014, STEEL, name)
    for y in (1.31, 1.69):
        cyl((hx, y, z1 - 0.002), (hx, y, z1 + 0.045), 0.010, STEEL, name)
    quad([(a + 0.09, 1.055, F), (b - 0.09, 1.055, F), (b - 0.09, 1.945, F), (a + 0.09, 1.945, F)], GLASS, name + 'Glass')

# ---------- 스핀들(원점 = 공구 물림면, 높이 1.55) ----------
SY = 1.55
box(-0.21, 0.21, SY + 0.20, SY + 0.66, -0.68, 0.20, WHITE, 'Spindle', 0.03)
box(-0.17, 0.17, SY + 0.26, SY + 0.60, 0.195, 0.215, DARK, 'Spindle', 0.01)
box(-0.46, 0.46, SY + 0.22, SY + 0.62, -0.70, -0.60, CAST, 'Spindle', 0.015)
cyl((0, SY + 0.08, 0), (0, SY + 0.20, 0), 0.135, CAST, 'Spindle', v=36, r2=0.16)
cyl((0, SY, 0), (0, SY + 0.08, 0), 0.095, STEEL, 'Spindle', v=36)
for s in (-1, 1):
    tube([(s * 0.13, SY + 0.22, 0.10), (s * 0.17, SY + 0.10, 0.10), (s * 0.13, SY - 0.02, 0.06), (s * 0.07, SY - 0.10, 0.03)], 0.011, YELLOW, 'Spindle')
cyl((0, SY - 0.02, 0), (0, SY, 0), 0.052, STEEL, 'Tool', v=32)
cyl((0, SY - 0.05, 0), (0, SY - 0.02, 0), 0.062, STEEL, 'Tool', v=32)
cyl((0, SY - 0.13, 0), (0, SY - 0.05, 0), 0.030, CAST, 'Tool', r2=0.042, v=24)
cyl((0, SY - 0.28, 0), (0, SY - 0.13, 0), 0.016, STEEL, 'Tool', v=12)
for i in range(4):
    a = i / 4 * math.tau
    cyl((math.cos(a) * 0.016, SY - 0.28, math.sin(a) * 0.016), (math.cos(a + 1.6) * 0.016, SY - 0.16, math.sin(a + 1.6) * 0.016), 0.006, STEEL, 'Tool', v=6, bevel=0)

# ---------- 부품 결합 ----------
ORIGIN = {'Spindle': (0, SY, 0), 'Tool': (0, SY, 0)}
bpy.context.view_layer.update()
nodes = {}
for name, objs in parts.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH')
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.object
    o.name = o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if name in ORIGIN:
        p = P(*ORIGIN[name])
        o.data.transform(Matrix.Translation(-p))
        o.location = p
    if not any(m in (GLASS, SCREEN, decal) for m in o.data.materials):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        for mod in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    nodes[name] = o

# ---------- 베이크: 도장·금속 부품을 텍스처 아틀라스 한 장으로 ----------
baked = [o for o in nodes.values() if any(m.get('bake') for m in o.data.materials)]
bpy.ops.object.select_all(action='DESELECT')
for o in baked:
    while o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap')
    o.select_set(True)
bpy.context.view_layer.objects.active = baked[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0012, area_weight=0.0)
bpy.ops.object.mode_set(mode='OBJECT')

ground = None
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
ground = bpy.context.object
for name, o in nodes.items():
    if 'Glass' in name:
        o.hide_render = True
world = scene.world = bpy.data.worlds.new('World')
world.light_settings.distance = 0.7

SIZE = args.size
mats = [m for m in bpy.data.materials if m.get('bake')]


def bake(name, socket=None):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    restore = []
    for m in mats:
        nt = m.node_tree
        t = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage')
        t.name = 'BAKE'
        t.image = img
        nt.nodes.active = t
        if socket:
            out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL')
            em = nt.nodes.new('ShaderNodeEmission')
            nt.links.new(nt.nodes['Principled BSDF'].inputs[socket].links[0].from_socket, em.inputs['Color'])
            nt.links.new(em.outputs[0], out.inputs['Surface'])
            restore.append((nt, em, out))
    bpy.ops.object.select_all(action='DESELECT')
    for o in baked:
        o.select_set(True)
    bpy.context.view_layer.objects.active = baked[0]
    scene.cycles.samples = 16 if socket else 96
    bpy.ops.object.bake(type='EMIT' if socket else 'AO', margin=6)
    for nt, em, out in restore:
        nt.links.new(nt.nodes['Principled BSDF'].outputs[0], out.inputs['Surface'])
        nt.nodes.remove(em)
    px = np.empty(SIZE * SIZE * 4, np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(-1, 4)


col, rgh, met, ao = bake('c', 'Base Color'), bake('r', 'Roughness'), bake('m', 'Metallic'), bake('a')
srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 1e-6, 1) ** (1 / 2.4) - 0.055)


def save(name, rgb, space):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
    img.colorspace_settings.name = space
    px = np.ones((SIZE * SIZE, 4), np.float32)
    px[:, :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


color_img = save('cnc_color', srgb[:, :3], 'sRGB')
orm_img = save('cnc_orm', np.stack([ao[:, 0], rgh[:, 0], met[:, 0]], 1), 'Non-Color')

atlas = bpy.data.materials.new('CncAtlas')
atlas.use_nodes = True
atlas.use_backface_culling = True  # 양면으로 내보내면 웹에서 자기 그림자 줄무늬가 생긴다
nt = atlas.node_tree
b = nt.nodes['Principled BSDF']
tc, to = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeTexImage')
tc.image, to.image = color_img, orm_img
sepc = nt.nodes.new('ShaderNodeSeparateColor')
nt.links.new(tc.outputs['Color'], b.inputs['Base Color'])
nt.links.new(to.outputs['Color'], sepc.inputs[0])
nt.links.new(sepc.outputs['Green'], b.inputs['Roughness'])
nt.links.new(sepc.outputs['Blue'], b.inputs['Metallic'])
grp = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
grp.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
g = nt.nodes.new('ShaderNodeGroup')
g.node_tree = grp
nt.links.new(sepc.outputs['Red'], g.inputs['Occlusion'])
for o in baked:
    o.data.materials.clear()
    o.data.materials.append(atlas)
    o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32))

# ---------- 계층·내보내기 ----------
bpy.data.objects.remove(ground)
root = bpy.data.objects.new('CNC', None)
scene.collection.objects.link(root)
for name, o in nodes.items():
    o.hide_render = False
    o.parent = root
bpy.context.view_layer.update()
for child, parent in (('DoorLGlass', 'DoorL'), ('DoorRGlass', 'DoorR'), ('Tool', 'Spindle')):
    nodes[child].parent = nodes[parent]
    nodes[child].matrix_parent_inverse = nodes[parent].matrix_world.inverted()
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in nodes.values())
out = ROOT / 'public' / 'models' / 'cnc.glb'
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_yup=True, export_image_format='WEBP', export_image_quality=88, export_extras=False)
print(f'RESULT tris={tris} bytes={out.stat().st_size} nodes={sorted(nodes)}')

if args.preview:
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 2.5
    sun.angle = 0.2
    so = bpy.data.objects.new('sun', sun)
    so.rotation_euler = (0.6, 0.3, 0.4)
    scene.collection.objects.link(so)
    world.use_nodes = True
    env = world.node_tree.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(str(ROOT / 'public' / 'env' / 'factory_1k.hdr'))
    world.node_tree.links.new(env.outputs[0], world.node_tree.nodes['Background'].inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=30)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 45
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    for i, pos in enumerate([(2.6, 3.2, 5.6), (-3.6, 4.2, -5.0)]):
        cam.location = P(*pos)
        cam.rotation_euler = (P(0, 1.25, 0) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = args.preview.replace('.png', f'{i}.png')
        bpy.ops.render.render(write_still=True)
