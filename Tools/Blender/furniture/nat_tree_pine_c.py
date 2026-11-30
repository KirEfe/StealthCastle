"""Вариант ели TreePine_C: высокая старая (≈ 3 × 3 × 10 м). Нижние ярусы обломаны — голый ствол до ~4 м
с короткими сухими сучками, выше редкие лапы (в ярусах пропуски, сквозь них виден ствол), вершина чуть изогнута.
Тон чуть темнее и холоднее базового. Сборка — nat_parts_variants.pine (как nat_tree_pine.py). Все размеры — в P.
"""
import importlib
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import furn_lib as L  # noqa: E402
import nat_parts_trees as T  # noqa: E402
import nat_parts_crown as C  # noqa: E402
import nat_parts_variants as V  # noqa: E402

for _m in (L, T, C, V):
    importlib.reload(_m)

P = dict(
    H=10.0,
    trunk=((0.0, 0.47), (0.4, 0.38), (1.5, 0.35), (3.5, 0.29), (6.0, 0.19), (8.6, 0.07)),   # (z, радиус)
    trunk_n=20,
    trunk_ridges=7, trunk_ridge_amp=0.08, trunk_twist=0.2,
    bend=0.9, bend_z=5.5,          # вершина уходит по X на bend м (квадратично от bend_z)
    # сухие сучки на голом стволе: (z, угол от +X°, длина, радиус у ствола, подъём конца)
    stubs=((1.9, 200, 0.35, 0.11, 0.04), (2.6, 35, 0.55, 0.1, 0.1), (3.2, 140, 0.3, 0.09, -0.03),
           (3.6, -65, 0.6, 0.1, 0.08), (3.85, 250, 0.45, 0.08, 0.12)),
    # ярусы: (низ кончиков лап z, радиус до кончиков, число лап); tier_skip — сколько лап выпало в ярусе
    tiers=((4.0, 1.6, 8), (5.2, 1.4, 8), (6.35, 1.15, 7), (7.4, 0.9, 6), (8.3, 0.64, 5), (8.95, 0.42, 4)),
    tier_skip=(3, 2, 2, 1, 0, 0),
    lobe_a=0.58, lobe_b=0.44, lobe_c=0.24, lobe_tilt=0.62, lobe_droop=0.2, lobe_amp=0.14, lobe_taper=0.55,  # доли R
    lobe_len_jit=(0.8, 1.1),
    core=0.3,                       # сердцевина тоньше — между лапами виден ствол
    apex=(9.1, 0.32),
    y_scale=0.95,
    seed=7,
    ink=0.05, ink_fine=0.02,
)
BARK = (0.50, 0.26, 0.16)
NEEDLE_DARK = (0.11, 0.22, 0.23)
NEEDLE_MID = (0.17, 0.32, 0.33)
NEEDLE_ALT = (0.30, 0.37, 0.24)
NEEDLE_LIGHT = (0.41, 0.48, 0.33)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_pine"
VERSION = "C_v3"

sc = L.work_scene("TreePine_C")
V.pine(sc, P, BARK, NEEDLE_DARK, NEEDLE_MID, NEEDLE_ALT, NEEDLE_LIGHT, "TPC")
importlib.import_module("altar_parts").preview_ao(sc, 1.2)
EXPORT = globals().get("EXPORT") or L.want_export()
ST = T.stats(sc)
ST["trunk_r"] = C.radius_at([sc.collection.objects["Trunk"]], 0.05, 0.4)
result = L.finish(sc, "TreePine_C", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0, 5.0), dist=20.0, views=(-20, 30),
                  height=0.18, version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreePine", "ink": "nature"})
print("RESULT", result, "STATS", ST)
