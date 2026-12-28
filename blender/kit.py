"""3D 모델 스크립트 공용 도구: 재질, 형상, 텍스처 베이크, GLB 내보내기

좌표는 웹 장면과 같은 (x, 위쪽 y, 앞쪽 z), 단위 m.
공통 옵션: blender ... -P blender/<모델>.py -- [--preview 파일.png] [--size 텍스처크기]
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
ap.add_argument('--size', type=int)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
ROOT = Path(__file__).resolve().parent.parent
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
ORANGE = material('Orange', (0.74, 0.17, 0.008), 0, 0.34, wear=0.5, grime=0.3)
COPPER = material('Copper', (0.72, 0.30, 0.16), 1, 0.32, grime=0.4)
CARD = material('Cardboard', (0.44, 0.27, 0.13), 0, 0.82, grime=0.35)
TAPE = material('Tape', (0.52, 0.36, 0.19), 0, 0.28, grime=0.1)
YELLOW = material('Yellow', (0.72, 0.40, 0.010), 0, 0.40, wear=0.4)
GREEN = material('Green', (0.02, 0.32, 0.08), 0, 0.35, grime=0.05)


def wood(name, along):
    """목재. along 축(웹 x 또는 z) 방향으로 결이 흐르고 판재마다 색이 조금씩 다르다."""
    m = material(name, (0.40, 0.255, 0.135), 0, 0.78, grime=0.45)
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    bsdf = n['Principled BSDF']
    base = bsdf.inputs['Base Color'].links[0].from_socket
    geo = n.new('ShaderNodeNewGeometry')
    for scale, detail, low, high in ((90, 3, 0.62, 1.12), (9, 1, 0.70, 1.22)):
        mp = n.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.03, 1, 1) if along == 'x' else (1, 0.03, 1)
        l.new(geo.outputs['Position'], mp.inputs['Vector'])
        t = n.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value = scale
        t.inputs['Detail'].default_value = detail
        l.new(mp.outputs[0], t.inputs['Vector'])
        r = n.new('ShaderNodeMapRange')
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = 0.3, 0.7
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = low, high
        l.new(t.outputs['Factor'], r.inputs['Value'])
        s = n.new('ShaderNodeVectorMath')
        s.operation = 'SCALE'
        l.new(base, s.inputs[0])
        l.new(r.outputs[0], s.inputs['Scale'])
        base = s.outputs[0]
    l.new(base, bsdf.inputs['Base Color'])
    return m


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
SMOKE = simple('SmokeGlass', (0.02, 0.03, 0.04), 0.05, alpha=0.38)
CURTAIN = simple('Curtain', (0.62, 0.10, 0.012), 0.25, alpha=0.55)
WIRE = simple('Wire', (0.09, 0.10, 0.11), 0.45)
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


def _extrude(verts, n, mat, group, bevel):
    me = bpy.data.meshes.new('extrude')
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new('extrude', me)
    scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return add(o, mat, group, bevel)


def prism(x0, x1, outline, mat, group='Body', bevel=0.008):
    """(y, z) 윤곽을 x 방향으로 밀어낸 판"""
    return _extrude([P(x, y, z) for x in (x0, x1) for y, z in outline], len(outline), mat, group, bevel)


def bolts(points, normal, r=0.012, group='Body'):
    n = Vector(normal)
    for p in points:
        q = Vector(p) + n * 0.008
        cyl(p, tuple(q), r, STEEL, group, v=6, bevel=0)


def plate(z0, z1, outline, mat, group='Body', bevel=0.008):
    """(x, y) 윤곽을 z 방향으로 밀어낸 판"""
    n = len(outline)
    verts = [P(x, y, z) for z in (z0, z1) for x, y in outline]
    return _extrude(verts, n, mat, group, bevel)


def slab(y0, y1, outline, mat, group='Body', bevel=0.008):
    """(x, z) 윤곽을 위로 밀어낸 판"""
    return _extrude([P(x, y, z) for y in (y0, y1) for x, z in outline], len(outline), mat, group, bevel)


def taper(a, b, ra, rb, steps=12):
    """크기가 다른 두 원을 감싸는 윤곽(로봇 팔·링크 모양)"""
    d = Vector((b[0] - a[0], b[1] - a[1]))
    base = math.atan2(d.y, d.x)
    open_angle = math.acos((ra - rb) / d.length)
    pts = []
    for (cx, cy), r, start, sweep in ((b, rb, base - open_angle, 2 * open_angle), (a, ra, base + open_angle, math.tau - 2 * open_angle)):
        pts += [(cx + math.cos(start + sweep * i / steps) * r, cy + math.sin(start + sweep * i / steps) * r) for i in range(steps + 1)]
    return pts


def quad(corners, mat, group, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new('quad')
    me.from_pydata([P(*c) for c in corners], [], [(0, 1, 2, 3)])
    layer = me.uv_layers.new(name='UVMap')
    for i, t in enumerate(uv):
        layer.data[i].uv = t
    o = bpy.data.objects.new('quad', me)
    scene.collection.objects.link(o)
    return add(o, mat, group)


# ---------- 라벨 ----------
def decal(name, file):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(ROOT / 'blender' / 'textures' / file))
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = 0.4
    nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], bs.inputs['Alpha'])
    return m


DECAL = decal('Decal', 'cnc_decals.png')
STATION_DECAL = decal('StationDecal', 'station_decals.png')
AGV_DECAL = decal('AgvDecal', 'agv_decals.png')
SITE_DECAL = decal('SiteDecal', 'site_decals.png')
STRIPES = (0, 0.02, 1, 0.48)  # AGV_DECAL의 경고 줄무늬 영역


def label(x, y, w, h, z, uv, group='Decal', mat=DECAL):
    """앞(+z)을 보는 라벨. uv는 라벨 이미지의 (왼쪽, 아래, 오른쪽, 위). 이미지는 make_decals.py 참고"""
    u0, v0, u1, v1 = uv
    quad([(x, y, z), (x + w, y, z), (x + w, y + h, z), (x, y + h, z)], mat, group, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))


def sign(x, y, z, w, h, facing, uv, mat, group='Decal'):
    """(x, y, z)가 중심인 라벨. facing('x+', 'x-', 'z+', 'z-') 쪽에서 볼 때 바로 읽힌다."""
    dx, dz = {'z+': (1, 0), 'z-': (-1, 0), 'x-': (0, 1), 'x+': (0, -1)}[facing]
    u0, v0, u1, v1 = uv
    a, b = (x - dx * w / 2, z - dz * w / 2), (x + dx * w / 2, z + dz * w / 2)
    quad([(a[0], y - h / 2, a[1]), (b[0], y - h / 2, b[1]), (b[0], y + h / 2, b[1]), (a[0], y + h / 2, a[1])], mat, group, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))


def fill_gaps(px, covered, size):
    """비어 있는 픽셀을 채워진 이웃의 평균색으로 메운다(축소판을 만들어 거꾸로 채워 올라간다)"""
    img = px.reshape(size, size, 4)
    weight = covered.reshape(size, size, 1)
    levels = [(img * weight, weight)]
    while levels[-1][0].shape[0] > 1:
        c, w = (t[0::2, 0::2] + t[1::2, 0::2] + t[0::2, 1::2] + t[1::2, 1::2] for t in levels[-1])
        levels.append((c, w))
    c, w = levels[-1]
    filled = c / np.maximum(w, 1e-6)
    for c, w in reversed(levels[:-1]):
        up = filled.repeat(2, axis=0).repeat(2, axis=1)
        filled = np.where(w > 0, c / np.maximum(w, 1e-6), up)
    return filled.reshape(-1, 4)


def finish(file_name, root_name, origins, parents=None, size=2048, spread=0.0, views=((2.6, 3.2, 5.6), (-3.6, 4.2, -5.0)), look=(0, 1.25, 0)):
    """부품 결합 → 텍스처 베이크 → GLB 내보내기.

    origins: 움직이는 부품의 회전·이동 기준점(웹 좌표), parents: 자식 노드 → 부모 노드
    spread: 따로 쓰이는 부품끼리 음영이 묻지 않도록 베이크할 때만 벌려 놓는 간격(m)
    """
    # ---------- 부품 결합 ----------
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
        if name in origins:
            p = P(*origins[name])
            o.data.transform(Matrix.Translation(-p))
            o.location = p
        if not any(m in (GLASS, SMOKE, SCREEN, DECAL, STATION_DECAL, AGV_DECAL, SITE_DECAL, CURTAIN) for m in o.data.materials):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
            wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
            wn.keep_sharp = True
            for mod in list(o.modifiers):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        nodes[name] = o

    SIZE = args.size or size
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
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), margin_method='FRACTION', island_margin=6 / SIZE, area_weight=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    ground = bpy.context.object
    for name, o in nodes.items():
        if any(m in (GLASS, SMOKE, CURTAIN) for m in o.data.materials):
            o.hide_render = True
    for i, o in enumerate(nodes.values()):
        o.location.x += i * spread
    world = scene.world = bpy.data.worlds.new('World')
    world.light_settings.distance = 0.7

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
        bpy.ops.object.bake(type='EMIT' if socket else 'AO', margin=2)  # 부품별로 차례로 구우므로 여백이 섬 간격의 절반을 넘으면 이웃 부품 색이 번진다
        for nt, em, out in restore:
            nt.links.new(nt.nodes['Principled BSDF'].outputs[0], out.inputs['Surface'])
            nt.nodes.remove(em)
        px = np.empty(SIZE * SIZE * 4, np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(-1, 4)


    col, rgh, met, ao = bake('c', 'Base Color'), bake('r', 'Roughness'), bake('m', 'Metallic'), bake('a')
    # 아틀라스의 빈 곳을 주변 색으로 채운다. 검게 두면 멀리서 텍스처가 축소될 때 섞여 어두워진다
    covered = ((col[:, :3].sum(1) + ao[:, 0]) > 0).astype(np.float32)
    col, rgh, met, ao = (fill_gaps(t, covered, SIZE) for t in (col, rgh, met, ao))
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 1e-6, 1) ** (1 / 2.4) - 0.055)


    def save(name, rgb, space):
        img = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
        img.colorspace_settings.name = space
        px = np.ones((SIZE * SIZE, 4), np.float32)
        px[:, :3] = np.clip(rgb, 0, 1)
        img.pixels.foreach_set(px.ravel())
        img.pack()
        return img


    color_img = save('atlas_color', srgb[:, :3], 'sRGB')
    orm_img = save('atlas_orm', np.stack([ao[:, 0], rgh[:, 0], met[:, 0]], 1), 'Non-Color')

    atlas = bpy.data.materials.new('Atlas')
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
    for i, o in enumerate(nodes.values()):
        o.location.x -= i * spread
    root = bpy.data.objects.new(root_name, None)
    scene.collection.objects.link(root)
    for name, o in nodes.items():
        o.hide_render = False
        o.parent = root
    bpy.context.view_layer.update()
    for child, parent in (parents or {}).items():
        nodes[child].parent = nodes[parent]
        nodes[child].matrix_parent_inverse = nodes[parent].matrix_world.inverted()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in nodes.values())
    out = ROOT / 'public' / 'models' / f'{file_name}.glb'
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
        for i, pos in enumerate(views):
            cam.location = P(*pos)
            cam.rotation_euler = (P(*look) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            scene.render.filepath = args.preview.replace('.png', f'{i}.png')
            bpy.ops.render.render(write_still=True)
