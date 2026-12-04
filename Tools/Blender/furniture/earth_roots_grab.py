"""Дар Земля в лесу — «кольцо + лозы» (В5; решение автора 2026-12-03, концепты Concepts/FX/earth/earth_roots_grab_carpet.png
(кольцо) и earth_roots_grab_single.png (лозы)). Две модели для префабов FX:

EarthRootVine — лоза на одного пойманного морока: гладкий корень из земли, у высоты морока (MorokiProfile3D hoverHeight,
сейчас 0,9 м) мягко обвивает его полутора витками, кончик завит наружу; на стебле лист земляники, на кончике белый
цветок, по стеблю — земляничная прожилка. Точка — у земли, под мороком.
EarthSprout — росток земляники (стебелёк + лист-тройчатка): ими прорастает светящееся кольцо по краю круга хватки
и вздрагивают корни при отказе (мало маны).

Мягко, не агрессивно (автор отклонил «клетку»): круглые формы, без шипов.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import altar_parts as A  # noqa: E402
import bmesh  # noqa: E402
import earth_roots_parts as E  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_wood as W  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(E)

P = dict(
    hold_z=0.9, coil_r=0.3, coil_turns=2.0, coil_h=0.6,      # петля: центр по высоте морока, радиус, витков, высота петли
    stem_r=(0.045, 0.016),                                   # толщина у земли → у кончика (концепт: тонкий светящийся стебель)
    leaf=0.2, flower=0.1,
    sprout_h=0.26, sprout_leaf=0.13,
    seed=3,
    ink=0.012, ink_fine=0.012,
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/earth_roots_grab"
VERSION = "v3"


def vine_path():
    hz, cr, turns, ch = P['hold_z'], P['coil_r'], P['coil_turns'], P['coil_h']
    pts = [Vector((0.0, 0.0, -0.3)), Vector((0.0, 0.0, -0.1)), Vector((0.03, 0.02, 0.15)), Vector((0.1, 0.0, 0.38))]
    z0 = hz - ch * 0.45
    n = 18
    for i in range(n + 1):
        t = i / n
        a = -math.pi * 0.15 + t * turns * 2 * math.pi
        r = cr * (0.85 + 0.25 * math.sin(t * math.pi))
        pts.append(Vector((math.cos(a) * r, math.sin(a) * r, z0 + ch * t)))
    last = pts[-1]
    out = Vector((last.x, last.y, 0)).normalized()
    pts.append(last + out * 0.12 + Vector((0, 0, 0.1)))
    pts.append(last + out * 0.16 + Vector((0, 0, 0.2)))
    return E.path(pts, 0.06)


def build_vine():
    rnd = E.rng(P['seed'])
    sc = L.work_scene("EarthRootVine")
    col = sc.collection
    mats, m_glow = E.materials("ERV")
    # стебель целиком светится (концепт: лоза — земляничный свет, не кора); гаснет вместе со свечением в FX
    glow_bm = bmesh.new()
    pts = vine_path()
    E.root(glow_bm, pts, P['stem_r'][0], P['stem_r'][1], seg=7, seed=1, fat_end=0.6, tip_pow=0.7)
    E.finish_bm(glow_bm)
    stem = L.new_object(col, "GlowVeins", glow_bm, [m_glow])
    W.smooth(stem)
    bm = bmesh.new()
    for t, side, sz in ((0.14, -1, 1.0), (0.3, 1, 0.85), (0.62, -1, 0.6)):   # листья на черешках, как на концепте
        j = int(len(pts) * t)
        p = pts[j]
        tan = (pts[j + 1] - pts[j - 1]).normalized()
        out = tan.cross(Vector((0, 0, 1))).normalized() * side
        tip = p + out * 0.16 + Vector((0, 0, 0.05))
        E.root(bm, E.path([p, p + out * 0.08 + Vector((0, 0, 0.04)), tip], 0.04), 0.012, 0.009, seg=5, mi=2, seed=20 + j)
        E.leaf3(bm, tip, yaw=math.atan2(out.y, out.x), size=P['leaf'] * sz)
    E.flower(bm, pts[-1] + Vector((0, 0, 0.02)), size=P['flower'], yaw=0.3)
    E.finish_bm(bm)
    L.new_object(col, "Deco", bm, mats)
    _ = rnd
    return sc


def build_sprout():
    sc = L.work_scene("EarthSprout")
    col = sc.collection
    mats, _ = E.materials("ESP")
    bm = bmesh.new()
    h = P['sprout_h']
    pts = E.path([(0, 0, -0.3), (0, 0, -0.05), (0.02, 0, h * 0.5), (0.05, 0.02, h)], 0.04)   # под землю: на склоне не висит
    E.root(bm, pts, 0.022, 0.012, seg=5, mi=2, seed=2)
    E.finish_bm(bm)
    L.new_object(col, "Stem", bm, mats)
    bm = bmesh.new()
    E.leaf3(bm, pts[-1], yaw=0.4, size=P['sprout_leaf'])
    E.leaf3(bm, (-0.04, 0.0, h * 0.45), yaw=2.6, size=P['sprout_leaf'] * 0.7)
    E.finish_bm(bm)
    L.new_object(col, "Leaf", bm, mats)
    return sc


L.render_views = E.render_light
EXPORT = globals().get("EXPORT") or L.want_export()
out = {}
sc = build_vine()
W.report(sc)
A.preview_ao(sc)
out["vine"] = L.finish(sc, "EarthRootVine", P, (), CONCEPT_DIR, target=(0.0, 0.0, 0.65), dist=3.2, views=(-30, 40),
                       height=0.35, version="vine_" + VERSION, export=EXPORT, meta={"collider": "none"},
                       glow_prefixes=("GlowVeins",))
sc = build_sprout()
W.report(sc)
out["sprout"] = L.finish(sc, "EarthSprout", P, (), CONCEPT_DIR, target=(0.0, 0.0, 0.15), dist=1.0, views=(-30,),
                         height=0.5, version="sprout_" + VERSION, export=EXPORT, meta={"collider": "none"})
print("RESULT", out)
