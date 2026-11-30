"""Вариант валуна (Boulder_C): маленький двухлобый камень (~0,7 м), почти без мха.

Две слипшиеся рубленые массы (nat_parts_rocks.chunk_rock) — большая и меньшая сбоку; одна ровная сетка поверх
объединения (resample_union), так что между лобами — перехват-ложбинка, а контур идёт по общему силуэту.
Мох — только крапины лишайника и клочок в ложбинке. Тон — чуть холоднее и светлее базового.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_rocks as R  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(R)

P = dict(
    dims=(0.72, 0.52, 0.46),
    # лобы: размер, центр X/Y, поворот вокруг Z (°), сид
    lobes=[
        dict(size=(0.5, 0.48, 0.5), xy=(-0.1, 0.02), rz=10, seed=31),
        dict(size=(0.38, 0.36, 0.33), xy=(0.2, -0.04), rz=-20, seed=32),
    ],
    union_center=(0.04, 0.0, 0.14), subdiv=3, amp=0.12, freq=1.2, chops=10, chop_depth=(0.78, 0.9), chop_up=0.2,
    chop_max_nz=0.75, boxy=2.3, squash_top=0.2, belly=0.1, belly_at=-0.2, resample=4,
    crease_smooth=(0.09, 3),         # сглаживание ложбинки: полуширина по X (м), проходы
    mottle=(0.08, 3.0),
    moss_crease=(0.07, 0.5),          # клочок мха в ложбинке: полуширина по X (м), порог нормали вверх
    fleck=(9.0, 0.42),                # крапины лишайника: частота, порог шума (выше — реже)
    tex_mix=0.18, uv_scale=0.3,
    crack=(2.4, 0.02, 0.28, 0.2),
    ink=0.05, ink_fine=0.02,
)
# чуть холоднее и светлее базового
STONE_TOP = (0.56, 0.61, 0.68)
STONE_MID = (0.44, 0.49, 0.56)
STONE_LOW = (0.31, 0.35, 0.42)
MOSS_DARK = (0.24, 0.32, 0.13)
MOSS = (0.35, 0.44, 0.19)
MOSS_LIGHT = (0.52, 0.60, 0.36)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/boulder_round"


def build():
    sc = L.work_scene("Boulder_C")
    col = sc.collection
    srcs = []
    for lb in P['lobes']:
        bm = R.chunk_rock(lb['size'], lb['seed'], subdiv=P['subdiv'], amp=P['amp'], freq=P['freq'], chops=P['chops'],
                          depth=P['chop_depth'], up=P['chop_up'], max_nz=P['chop_max_nz'], belly=P['belly'],
                          boxy=P['boxy'], belly_at=P['belly_at'], squash_top=P['squash_top'])
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
        for v in bm.verts:
            for i in range(3):
                c = (lo[i] + hi[i]) / 2 if i < 2 else lo[i]
                v.co[i] = (v.co[i] - c) * lb['size'][i] / (hi[i] - lo[i])
        R.place(bm, (*lb['xy'], 0.0), rz=math.radians(lb['rz']))
        srcs.append(bm)
    bm = R.resample_union(srcs, P['resample'], P['union_center'])
    R.chop(bm, [((0, 0, -1), 0.0)])
    R.finalize(bm)
    # в габарит; центр масс → (0, 0)
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    for v in bm.verts:
        for i in range(3):
            c = (lo[i] + hi[i]) / 2 if i < 2 else lo[i]
            v.co[i] = (v.co[i] - c) * P['dims'][i] / (hi[i] - lo[i])
    n = len(bm.verts)
    cx = sum(v.co.x for v in bm.verts) / n
    cy = sum(v.co.y for v in bm.verts) / n
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
    bm.normal_update()
    H = P['dims'][2]
    # ложбинка между лобами — X середины перехвата (после подгонки)
    xs = [lb['xy'][0] for lb in P['lobes']]
    kx = P['dims'][0] / (hi[0] - lo[0])
    x_crease = ((xs[0] + P['lobes'][0]['size'][0] / 2 * 0.8 + xs[1] - P['lobes'][1]['size'][0] / 2 * 0.8) / 2
                - (lo[0] + hi[0]) / 2) * kx - cx
    # ложбинку чуть сгладить: острый перехват давал «клюв» контура (оболочка вылезала из вогнутости)
    import bmesh
    cv = [v for v in bm.verts if abs(v.co.x - x_crease) < P['crease_smooth'][0]]
    for _ in range(P['crease_smooth'][1]):
        bmesh.ops.smooth_vert(bm, verts=cv, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    ob = L.new_object(col, "Boulder", bm, [R.rock_material("NBC_Stone", tex_mix=P['tex_mix'], crack=P['crack'])])
    L.box_uv(ob, grain=2, scale=P['uv_scale'])

    def paint(p, n, fi, vi):
        t = p.z / H
        base = R.mix(STONE_LOW, STONE_MID, R.smooth(0.0, 0.55, t))
        base = R.mix(base, STONE_TOP, R.smooth(0.5, 0.95, t) * 0.8)
        base = R.scale(base, 1 + P['mottle'][0] * R.n3(p, P['mottle'][1], 3))
        cw, cn = P['moss_crease']
        crease = math.exp(-((p.x - x_crease) / cw) ** 2) * R.smooth(cn - 0.2, cn + 0.2, n.z) * R.smooth(0.4, 0.7, t)
        crease *= R.smooth(-0.2, 0.3, R.n3(p, 12.0, 6) + 0.3)
        ff, ft = P['fleck']
        fleck = R.smooth(ft, ft + 0.06, R.n3(p, ff, 9)) * R.smooth(0.3, 0.7, t) * 0.8
        m = max(crease, fleck)
        mc = R.mix(MOSS_DARK, MOSS, R.smooth(-0.2, 0.9, n.z))
        mc = R.mix(mc, MOSS_LIGHT, 0.35 * max(0.0, R.n3(p, 9.0, 2)))
        return R.mix(base, mc, m), m
    R.paint_corners(ob, paint)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
tris, dims, lo = R.stats(objs)
print("TRIS", tris, "DIMS", dims, "LO", lo)
A.preview_ao(sc)
result = L.finish(sc, "Boulder_C", P, ("Boulder",), CONCEPT_DIR, target=(0, 0, 0.22), dist=2.2,
                  views=(-20, 30), height=0.45, version="C_v3", export=EXPORT,
                  meta={"collider": "capsule", "like": "Boulder", "ink": "nature", "single": "frame",
                        "radius": round(0.45 * min(P['dims'][:2]), 2)})
print("RESULT", result)
