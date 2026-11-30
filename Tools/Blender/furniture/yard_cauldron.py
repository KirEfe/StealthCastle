"""Котёл (концепта-картинки нет; ориентир — старая модель генератора, её снимок: ArtSource/Generated/Props/cauldron/concept.jpg).
В Unity — «Cauldron».

Чугунный котёл на трёх коротких ножках: пузатый корпус (тело вращения) с выпуклым поясом рун по середине (руны —
в текстуре, нарисованной кодом), горловина с толстым валиком-кромкой, внутри — тёмная полость. По бокам — ушки
(проушина на приливе), цельная дужка зацеплена крючками за ушки и чуть отклонена назад. Ржавчина и мох — пятнами.
Толстый контур — только корпус (Body); полость, ушки, дужка, ножки — тонкий. Все размеры — в P.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import nat_parts_wood as NW  # noqa: E402
import yard_parts_woven as Y  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(Y)

P = dict(
    # профиль корпуса (r, z) снизу вверх; пояс рун — между band[0] и band[1] (выступ band_out)
    prof=((0.0, 0.112), (0.16, 0.118), (0.27, 0.152), (0.345, 0.21), (0.39, 0.285), (0.404, 0.338),
          (0.404, 0.452), (0.398, 0.492), (0.38, 0.55), (0.356, 0.603), (0.337, 0.643), (0.338, 0.662),
          (0.358, 0.67), (0.372, 0.688), (0.369, 0.711), (0.352, 0.723), (0.33, 0.72)),
    band=(0.345, 0.445), band_out=0.014, runes_around=12,
    inner=((0.33, 0.72), (0.318, 0.70), (0.316, 0.64), (0.35, 0.56), (0.37, 0.45), (0.36, 0.33), (0.31, 0.22),
           (0.2, 0.165), (0.0, 0.15)),
    seg=40,
    ear_z=0.585, ear_x=0.41, ear_R=0.038, ear_r=0.012, lug=(0.07, 0.05, 0.065),
    bail_r=0.0155, bail_top=0.984, bail_lean=0.17,          # дужка: толщина, верх (ось), отклонение верха назад (+Y)
    legs=(90.0, -30.0, -150.0), leg_r=(0.25, 0.29), leg_z=0.2, leg_th=(0.046, 0.03),   # ножки: углы, радиус у корпуса / у земли
    ink=0.05, ink_fine=0.02,
)
IRON = (0.30, 0.30, 0.34)
IRON_IN = (0.15, 0.15, 0.17)
RUST = (0.50, 0.29, 0.17)
MOSS = (0.46, 0.53, 0.27)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/cauldron"
VERSION = "v4"


def lathe_band(bm, prof, seg, band, out, mi_band):
    """Корпус: профиль prof; кольца в полосе band выдвинуты на out, грани полосы — материал mi_band
    с развёрткой «по поясу» (u — доля оборота × число тайлов, v — 0..1 по высоте пояса)."""
    def r_at(z):
        for (ra, za), (rb, zb) in zip(prof, prof[1:]):
            if za <= z <= zb and zb > za:
                return ra + (rb - ra) * (z - za) / (zb - za)
        return prof[-1][0]
    e = 0.005
    full = [(r, z) for r, z in prof if z < band[0]]
    full += [(r_at(band[0]), band[0]), (r_at(band[0] + e) + out, band[0] + e)]
    full += [(r + out, z) for r, z in prof if band[0] + e < z < band[1] - e]
    full += [(r_at(band[1] - e) + out, band[1] - e), (r_at(band[1]), band[1])]
    full += [(r, z) for r, z in prof if z > band[1]]
    band = (band[0] + e, band[1] - e)
    vs = S.lathe(bm, full, seg=seg)
    uvl = S.uv_layer(bm)
    for f in {f for v in vs for f in v.link_faces}:
        f.smooth = True
        zs = [v.co.z for v in f.verts]
        if min(zs) >= band[0] - 1e-4 and max(zs) <= band[1] + 1e-4:
            f.material_index = mi_band
            angs = [math.atan2(v.co.y, v.co.x) / (2 * math.pi) % 1.0 for v in f.verts]
            if max(angs) - min(angs) > 0.5:
                angs = [a + 1.0 if a < 0.5 else a for a in angs]
            for lp, a in zip(f.loops, angs):
                lp[uvl].uv = (a * P['runes_around'] / 4, (lp.vert.co.z - band[0]) / (band[1] - band[0]))
    return vs


def build():
    sc = L.work_scene("Cauldron")
    col = sc.collection
    m_iron = L.material("CA_Iron", IRON, rough=0.7)
    Y.patches(m_iron, [(RUST, 4.5, 0.13, 3), (MOSS, 5.5, 0.06, 8)])
    rtex = Y.rune_tex("T_yard_runes", n=4, base=(0.38, 0.38, 0.42), line_w=0.014)
    m_rune = Y.tex_material("CA_Runes", rtex, rough=0.7)
    m_in = L.material("CA_Inside", IRON_IN, rough=0.8)
    m_bail = L.material("CA_Bail", (0.36, 0.36, 0.39), rough=0.6)
    Y.patches(m_bail, [(RUST, 9.0, 0.15, 5)])

    # --- корпус (толстый контур) ---
    bm = bmesh.new()
    vs = S.lathe(bm, list(P['prof']), seg=P['seg'])
    for f in {f for v in vs for f in v.link_faces}:
        f.smooth = True
    L.new_object(col, "Body", bm, [m_iron])
    # пояс рун — отдельное кольцо поверх корпуса (тонкий контур: ступенька на толстом контуре дала бы «плавник»)
    bm = bmesh.new()
    lathe_band(bm, P['prof'], P['seg'], P['band'], P['band_out'], 1)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != 1 and
                               not (P['band'][0] - 0.001 <= f.calc_center_median().z <= P['band'][1] + 0.001)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    L.new_object(col, "Band", bm, [m_iron, m_rune])

    # --- полость: нормали внутрь котла ---
    bm = bmesh.new()
    vs = S.lathe(bm, list(reversed(P['inner'])), seg=P['seg'])
    fs = list({f for v in vs for f in v.link_faces})
    f0 = max(fs, key=lambda f: f.calc_center_median().z * 0 + f.calc_area())
    c = f0.calc_center_median()
    if f0.normal.dot(Vector((c.x, c.y, 0)).normalized()) > 0:
        for f in fs:
            f.normal_flip()
    for f in fs:
        f.smooth = True
    L.new_object(col, "Inside", bm, [m_in])

    # --- ушки: прилив + кольцо в плоскости XZ ---
    bm = bmesh.new()
    ez, ex, eR, er = P['ear_z'], P['ear_x'], P['ear_R'], P['ear_r']
    for s in (-1, 1):
        L.add_cube(bm, P['lug'], (s * (ex - eR - 0.012), 0, ez))
        L.add_torus(bm, eR, er, (s * ex, 0, ez), seg=14, ring=6, matrix=L.rot_matrix(rx=math.pi / 2))
    # --- ножки: от днища вниз-наружу, расширяются к стопе ---
    for a in P['legs']:
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        r0, r1 = P['leg_r']
        pts = S.spline([d * (r0 - 0.03) + Vector((0, 0, P['leg_z'])), d * r0 + Vector((0, 0, 0.1)), d * r1 + Vector((0, 0, 0.012))], 0.03)
        t0, t1 = P['leg_th']
        S.tube(bm, pts, lambda u: t0 + (t1 - t0) * u, sides=7)
    for v in bm.verts:
        v.co.z = max(0.0, v.co.z)
    ears = L.new_object(col, "Ears", bm, [m_bail])

    # --- дужка: крючки вокруг верхней перекладины ушек, арка через верх, верх отклонён назад ---
    bm = bmesh.new()
    top = ez + eR
    ctrl = []
    for s in (-1, 1):
        x = s * ex
        hook = [(x + s * 0.01, -0.02, top - 0.012), (x, -0.024, top + 0.006), (x - s * 0.004, 0.0, top + 0.026)]
        if s == -1:
            ctrl += hook
            ctrl += [(-0.43, 0.0, 0.72), (-0.39, 0.0, 0.85), (-0.25, 0.0, P['bail_top'] - 0.03), (0.0, 0.0, P['bail_top'])]
        else:
            ctrl += [(0.25, 0.0, P['bail_top'] - 0.03), (0.39, 0.0, 0.85), (0.43, 0.0, 0.72)]
            ctrl += list(reversed(hook))
    pts = S.spline(ctrl, 0.035)
    for p in pts:
        k = max(0.0, (p.z - top - 0.03) / (P['bail_top'] - top))
        p.y += P['bail_lean'] * k
    S.tube(bm, pts, P['bail_r'], sides=7)
    bail = L.new_object(col, "Bail", bm, [m_bail])
    for o in (ears, bail):
        NW.smooth(o)
    return sc


sc = build()
Y.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Body",)   # корпус — толстый контур; полость, ушки, дужка, ножки — тонкий
result = L.finish(sc, "Cauldron", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.45), dist=3.2, views=(-28, 28), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
