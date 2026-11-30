"""Вариант ели TreePine_B: ниже и полнее базовой (≈ 4 × 4 × 6 м против 3,4 × 2,9 × 8 м), пять ярусов с крупным уступом,
нижний почти у земли — ствола почти не видно, силуэт — широкий «колокол», а не высокий конус.
Тон чуть теплее и светлее базового. Сборка — nat_parts_variants.pine (как nat_tree_pine.py). Все размеры — в P.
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
    H=6.0,
    trunk=((0.0, 0.48), (0.35, 0.39), (1.2, 0.34), (2.4, 0.29), (3.8, 0.18), (5.0, 0.07)),   # (z, радиус)
    trunk_ridges=7, trunk_ridge_amp=0.07, trunk_twist=0.25,
    # ярусы: (низ кончиков лап z, радиус до кончиков, число лап)
    tiers=((0.45, 2.05, 11), (1.75, 1.7, 10), (2.95, 1.32, 9), (4.0, 0.95, 7), (4.8, 0.62, 5)),
    lobe_a=0.55, lobe_b=0.4, lobe_c=0.25, lobe_tilt=0.74, lobe_droop=0.2, lobe_amp=0.12, lobe_taper=0.5,  # доли R
    lobe_nu=13, lobe_nv=7,         # сетка лапы грубее базовой: лап больше, бюджет 9 тыс.
    core=0.42,
    apex=(5.1, 0.4),
    y_scale=0.95,
    seed=11,
    ink=0.05, ink_fine=0.02,
)
BARK = (0.57, 0.28, 0.15)
NEEDLE_DARK = (0.14, 0.27, 0.23)
NEEDLE_MID = (0.21, 0.38, 0.33)
NEEDLE_ALT = (0.37, 0.44, 0.24)
NEEDLE_LIGHT = (0.49, 0.56, 0.33)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_pine"
VERSION = "B_v2"

sc = L.work_scene("TreePine_B")
V.pine(sc, P, BARK, NEEDLE_DARK, NEEDLE_MID, NEEDLE_ALT, NEEDLE_LIGHT, "TPB")
importlib.import_module("altar_parts").preview_ao(sc, 1.2)
EXPORT = globals().get("EXPORT") or L.want_export()
ST = T.stats(sc)
ST["trunk_r"] = C.radius_at([sc.collection.objects["Trunk"]], 0.05, 0.4)
result = L.finish(sc, "TreePine_B", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0, 3.0), dist=14.0, views=(-20, 30),
                  height=0.18, version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreePine", "ink": "nature"})
print("RESULT", result, "STATS", ST)
