"""Гроздь грибов (концепт ArtSource/Generated/Props/mushrooms). Замена Mushrooms_Hunyuan.

Раскладка и пропорции — из Tools/Blender/build_mushrooms.py (SHROOMS): шесть грибов, шляпка и ножка — тела вращения.
Цвет — по углам граней (атрибут "col"): шляпка светлее к макушке и слева-сверху, тёмная кромка, низ с пластинками
светлый, ножка кремовая, темнее у земли и под шляпкой. Крапины на шляпках — узлы материала (Voronoi), маска крапин —
альфа атрибута. Предмет < 0,5 м: frame_prefixes=() — всё тонким контуром.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_rocks as R  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(R)

ORANGE, RED, BROWN = (0.76, 0.40, 0.19), (0.72, 0.33, 0.30), (0.62, 0.33, 0.17)
P = dict(
    dims=(0.42, 0.27, 0.32),          # габарит старой модели X, Y, Z
    # x, y (м; −y — к зрителю), высота гриба, радиус шляпки, высота купола, радиус ножки, наклон (°, + вправо),
    # закрытость шляпки (°, > 90 — кромка подвёрнута), цвет, сегментов по кругу
    shrooms=[
        (0.020, 0.030, 0.300, 0.120, 0.085, 0.050, 0, 100, ORANGE, 16),
        (-0.085, 0.000, 0.240, 0.085, 0.060, 0.036, -16, 102, RED, 14),
        (0.100, 0.000, 0.190, 0.060, 0.042, 0.028, 15, 102, ORANGE, 12),
        (0.045, -0.060, 0.135, 0.058, 0.050, 0.030, -4, 120, RED, 12),
        (-0.030, -0.070, 0.090, 0.040, 0.034, 0.022, 6, 115, BROWN, 10),
        (-0.115, 0.035, 0.065, 0.028, 0.022, 0.016, -8, 110, ORANGE, 10),
    ],
    cap_scale=1.25, dome_scale=1.15, stem_scale=1.4,    # шире и выше шляпки, толще ножки, чем в build_mushrooms (на концепте ножки пухлые)
    cap_rings=6, stem_rings=5,
    stem_flare=(0.15, 0.35),          # ножка толще к низу: линейно и кубом
    spots=(22.0, 0.33),                # крапины: масштаб Voronoi (1/м), радиус в долях ячейки
    strokes=(60.0, 0.07),             # мазки гуашью: масштаб шума, сила
    ink=0.008, ink_fine=0.008,
)
STEM, GILLS, SPOT, RIM = (0.97, 0.91, 0.77), (0.88, 0.80, 0.68), (0.95, 0.86, 0.73), (0.35, 0.18, 0.13)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/mushrooms"


def shroom_material(name):
    """Цвет — атрибут "col"; крапины (Voronoi по Position) там, где альфа атрибута > 0; мазки — шум."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    ln = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = 0.8
    ln(bs.outputs[0], out.inputs[0])
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_type = 'GEOMETRY'
    at.attribute_name = "col"
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = P['spots'][0]
    ln(geo.outputs['Position'], vo.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMapRange')       # 1 внутри крапины, мягкий край
    st.inputs['From Min'].default_value = P['spots'][1]
    st.inputs['From Max'].default_value = P['spots'][1] * 0.75
    ln(vo.outputs['Distance'], st.inputs['Value'])
    mk = nt.nodes.new('ShaderNodeMath')
    mk.operation = 'MULTIPLY'
    ln(st.outputs['Result'], mk.inputs[0])
    ln(at.outputs['Alpha'], mk.inputs[1])
    sp = nt.nodes.new('ShaderNodeMix')
    sp.data_type = 'RGBA'
    ln(mk.outputs[0], sp.inputs['Factor'])
    ln(at.outputs['Color'], sp.inputs[6])
    sp.inputs[7].default_value = (*L.srgb(SPOT), 1)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = P['strokes'][0]
    nz.inputs['Detail'].default_value = 2.0
    ln(geo.outputs['Position'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 1 - P['strokes'][1]
    mr.inputs['To Max'].default_value = 1 + P['strokes'][1]
    ln(nz.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    ln(sp.outputs[2], mul.inputs[6])
    ln(mr.outputs['Result'], mul.inputs[7])
    ln(mul.outputs[2], bs.inputs['Base Color'])
    return m


def build():
    sc = L.work_scene("Mushrooms")
    col = sc.collection
    mat = shroom_material("NM_Shroom")
    items = []
    for i, (x, y, total, Rc, Hc, rs, tilt, close, color, seg) in enumerate(P['shrooms']):
        Rc *= P['cap_scale']
        Hc *= P['dome_scale']
        rs *= P['stem_scale']
        pm = math.radians(close)
        base = total - Hc                              # z основания купола
        rim_z = base + Hc * math.cos(pm)
        under_z = rim_z + Hc * 0.18
        # шляпка: макушка → кромка → низ (пластинки) → к ножке; замкнутое тело
        nr = P['cap_rings']
        prof = [(0.0, base + Hc)]
        for k in range(1, nr + 1):
            t = k / nr
            prof.append((Rc * math.sin(pm * t) * (1 + 0.04 * math.sin(t * 3)), base + Hc * math.cos(pm * t)))
        rim_r = prof[-1][0]
        prof.append((rim_r * 0.82, under_z - Hc * 0.02))
        prof.append((rs * 1.15, under_z))
        prof.append((0.0, under_z + Hc * 0.05))
        bm_cap = bmesh.new()
        A.add_lathe(bm_cap, prof, seg=seg)
        # ножка: от-под шляпки до земли (чуть в землю), толще к низу
        ns = P['stem_rings']
        fl, fc = P['stem_flare']
        top = under_z + Hc * 0.04
        sprof = [(0.0, top)]
        for k in range(ns + 1):
            t = k / ns
            sprof.append((rs * (0.9 + fl * t + fc * t ** 3), top - (top + 0.03) * t))   # ниже земли на 3 см — срез по z = 0 уберёт
        sprof.append((0.0, -0.03))
        bm_stem = bmesh.new()
        A.add_lathe(bm_stem, sprof, seg=seg)
        mw = Matrix.Translation(Vector((x, y, 0))) @ Matrix.Rotation(math.radians(tilt), 4, 'Y')
        items.append(dict(i=i, mw=mw, R=rim_r, base=base, total=total, under=under_z, color=color,
                          bms=(("Cap", bm_cap), ("Stem", bm_stem))))
    for it in items:
        for _, bm in it['bms']:
            bm.transform(it['mw'])
    # габарит → старый
    allv = [v.co for it in items for _, bm in it['bms'] for v in bm.verts]
    lo = [min(c[a] for c in allv) for a in range(3)]
    hi = [max(c[a] for c in allv) for a in range(3)]
    lo[2] = 0.0
    k = [P['dims'][a] / (hi[a] - lo[a]) for a in range(3)]
    print("SCALE", [round(x, 3) for x in k])
    c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.0]
    S = Matrix.Diagonal((*k, 1.0)) @ Matrix.Translation(Vector((-c[0], -c[1], 0)))
    for it in items:
        inv = (S @ it['mw']).inverted()
        for part, bm in it['bms']:
            bm.transform(S)
            R.chop(bm, [(Vector((0, 0, -1)), 0.0)])    # низ ровно на z = 0 (срез с крышкой, без вырожденных граней)
            R.finalize(bm)                              # нормали крышки наружу — иначе контур торчит иглами
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            bm.normal_update()
            ob = L.new_object(col, f"{part}{it['i']}", bm, [mat])
            for p in ob.data.polygons:
                p.use_smooth = True
            L.box_uv(ob, grain=2, scale=4.0)

            def paint(p, n, fi, vi, it=it, part=part, inv=inv):
                q = inv @ p                                   # координаты гриба до наклона и масштаба
                nl = (inv.to_3x3() @ n).normalized()
                if part == "Stem":
                    t = q.z / max(it['under'], 1e-3)          # 0 земля … 1 под шляпкой
                    shade = 0.84 + 0.16 * R.smooth(0.0, 0.35, t) - 0.12 * R.smooth(0.82, 1.0, t)
                    shade *= 1.0 + 0.05 * (-nl.x + nl.z * 0.5 - nl.y * 0.3)
                    return R.scale(STEM, shade), 0.0
                rr = math.hypot(q.x, q.y) / it['R']
                if q.z < it['under'] + 0.004 and nl.z < -0.35:  # низ шляпки — пластинки
                    return R.scale(GILLS, 0.82 + 0.18 * rr), 0.0
                light = 1.1 - 0.18 * min(1.0, rr) ** 1.6 + 0.08 * max(-1.0, min(1.0, -nl.x + nl.z - 0.6))
                cc = R.scale(it['color'], light)
                edge = R.smooth(0.86, 0.98, rr)
                cc = R.mix(cc, RIM, 0.45 * edge)
                return cc, (1.0 - R.smooth(0.7, 0.85, rr)) * R.smooth(-0.1, 0.2, nl.z)
            R.paint_corners(ob, paint)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
tris, dims, lo = R.stats(objs)
print("TRIS", tris, "DIMS", dims, "LO", lo)
A.preview_ao(sc, dist=0.08)
result = L.finish(sc, "Mushrooms", P, (), CONCEPT_DIR, target=(0, 0, 0.15), dist=1.35,
                  views=(-8, 30), height=0.3, version="v5", export=EXPORT,
                  meta={"collider": "box", "ink": "nature"})
print("RESULT", result)
