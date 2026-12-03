"""Огонь-маяк луга, незажжённый вид (02 В3, Т4): каменная пирамидка, из неё торчит толстый кол с пучком бересты.
Концепт: Concepts/Props/beacon_base_variants.png, вариант 3 (выбор автора 2026-11-30); кроп — beacon_base/concept.jpg.

Пирамидка — плотный конус из уложенных камней (не россыпь: чтобы не сливалась с валунами луга), камни тёмные, мох сверху.
Кол толще, чем на концепте, и пучок бересты крупнее: тонкий шест контур с камеры не прочитает.
Огонь (Flame) — верх пучка бересты; горит/не горит решает Beacon3D в Unity, вид огня — FX_BeaconFire.
Контур: толстый — спрятанное ядро пирамидки (Core), кол, ядро пучка; камни, берёста, верёвка — тонкий.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402

importlib.reload(L)
importlib.reload(A)

P = dict(
    cairn_r=0.56, cairn_h=0.90,          # пирамидка: радиус основания, высота
    rows=(9, 8, 6, 4, 2),                # камней в рядах снизу вверх
    stone=0.40, stone_amp=0.22,          # размер камня нижнего ряда, неровность
    core_inset=0.14,                     # ядро утоплено под камни (не видно, несёт толстый контур)
    stake_r=(0.075, 0.055), stake_h=1.85, stake_lean=4.0,   # кол: радиус низ/верх, высота, наклон (°)
    bark_z=(1.18, 1.60), bark_r=(0.06, 0.09), bark_n=5,     # пучок бересты: от/до по высоте, радиус свитка, число
    rope_z=(1.36,), rope_r=0.022, rope_R=0.19,
    moss=0.55, seed=7,
    ink=0.05, ink_fine=0.012,
)
STONE = (0.38, 0.40, 0.42)
STONE_DK = (0.29, 0.31, 0.34)
MOSS = (0.42, 0.48, 0.24)
WOOD = (0.52, 0.44, 0.32)
BARK = (0.90, 0.86, 0.76)
BARK_IN = (0.72, 0.52, 0.34)          # изнанка бересты — рыжая
ROPE = (0.45, 0.42, 0.26)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/Concepts/Props/beacon_base"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("BeaconCairn")
    col = sc.collection
    m_st = L.material("BC_Stone", STONE, rough=0.95)
    m_st2 = L.material("BC_StoneDark", STONE_DK, rough=0.95)
    m_moss = L.material("BC_Moss", MOSS)
    m_wood = L.material("BC_Wood", WOOD, tex="T_bark_stump.jpg")
    m_bark = L.material("BC_Bark", BARK, rough=0.7)
    m_bin = L.material("BC_BarkIn", BARK_IN)
    m_rope = L.material("BC_Rope", ROPE)

    R, H = P['cairn_r'], P['cairn_h']
    # --- ядро пирамидки: гладкий конус, утоплен под камни (несёт толстый контур) ---
    bm = bmesh.new()
    ci = P['core_inset']
    A.add_lathe(bm, [(0.0, 0.0), (R - ci, 0.0), (R * 0.62 - ci, H * 0.4), (R * 0.3 - ci * 0.6, H * 0.75),
                     (0.0, H - 0.1)], seg=16, mi=0)
    L.new_object(col, "Core", bm, [m_st2])

    # --- камни рядами по поверхности пирамидки: крупные, внахлёст, ядро не видно ---
    def surf_r(z):   # радиус наружной поверхности пирамидки на высоте z (конус со скруглённым верхом)
        t = min(max(z / H, 0.0), 1.0)
        return R * (1.0 - t) ** 0.85

    bm = bmesh.new()
    bm_moss = bmesh.new()
    rows = P['rows']
    for ri, n in enumerate(rows):
        t = ri / (len(rows) - 1)
        s = P['stone'] * (1.0 - 0.45 * t)
        z = s * 0.28 + (H - s * 0.5) * t * 0.92
        rr = max(surf_r(z) - s * 0.22, 0.0) if n > 1 else 0.0
        for k in range(n):
            a = 2 * math.pi * k / n + ri * 0.37 + rnd.uniform(-0.1, 0.1)
            x, y = math.cos(a) * rr, math.sin(a) * rr
            size = (s * rnd.uniform(1.15, 1.4), s * rnd.uniform(0.9, 1.05), s * rnd.uniform(0.62, 0.78))
            tilt = 0.35 * t   # верхние камни наклонены к оси — кладка «шапкой»
            A.add_rock(bm, size, (x, y, z), seed=ri * 13 + k, amp=P['stone_amp'], subdiv=2,
                       mi=rnd.choice((0, 0, 1)),
                       matrix=L.rot_matrix(rx=rnd.uniform(-0.12, 0.12) + tilt, rz=a + math.pi / 2))
            if rnd.random() < P['moss'] and ri < len(rows) - 1:   # мох — шапочкой на верх камня
                A.add_rock(bm_moss, (size[0] * 0.7, size[1] * 0.6, size[2] * 0.26),
                           (x * 0.98, y * 0.98, z + size[2] * 0.33), seed=200 + ri * 13 + k, amp=0.3, subdiv=1,
                           matrix=L.rot_matrix(rx=tilt, rz=a + math.pi / 2))
    L.new_object(col, "Stones", bm, [m_st, m_st2])
    L.new_object(col, "Moss", bm_moss, [m_moss])

    # --- кол: толстый, чуть наклонён, верх обломан ---
    lean = math.radians(P['stake_lean'])
    top = (math.sin(lean) * P['stake_h'], 0.0, P['stake_h'])
    bm = bmesh.new()
    A.add_tube(bm, [(0.0, 0.0, H * 0.4), (top[0] * 0.5, 0.0, P['stake_h'] * 0.6), top],
               [P['stake_r'][0], (P['stake_r'][0] + P['stake_r'][1]) / 2, P['stake_r'][1]], ring=8, mi=0)
    L.new_object(col, "Stake", bm, [m_wood])

    def at(z):   # точка на оси кола на высоте z
        return (math.sin(lean) * z, 0.0, z)

    # --- пучок бересты: свитки вразнобой, наклонены наружу; ядро — тонкое, лишь держит толстый контур ---
    z0, z1 = P['bark_z']
    bm = bmesh.new()
    c = at((z0 + z1) / 2)
    L.add_cyl(bm, 0.085, 0.10, (z1 - z0) * 0.7, center=c, seg=8, mi=0)
    L.new_object(col, "BarkCore", bm, [m_bark])
    bm = bmesh.new()
    for i in range(P['bark_n']):
        a = 2 * math.pi * i / P['bark_n'] + rnd.uniform(-0.3, 0.3)
        h = (z1 - z0) * rnd.uniform(0.75, 1.0)
        zc = z0 + h / 2 + rnd.uniform(-0.04, 0.06)
        cc = at(zc)
        off = rnd.uniform(0.08, 0.11)
        x, y = cc[0] + math.cos(a) * off, math.sin(a) * off
        r = rnd.uniform(*P['bark_r'])
        tilt = rnd.uniform(0.2, 0.42)          # верх свитка отходит от кола
        m = L.rot_matrix(rx=-math.sin(a) * tilt, ry=math.cos(a) * tilt + lean, loc=(x, y, zc))
        L.add_cyl(bm, r, r * 1.08, h, center=(0, 0, 0), seg=10, mi=0, matrix=m)
        L.add_cyl(bm, r * 0.75, r * 0.8, 0.012, center=(0, 0, h / 2 + 0.003), seg=10, mi=1, matrix=m)   # рыжий торец
    L.new_object(col, "Bark", bm, [m_bark, m_bin])

    # --- верёвка: два витка поверх бересты ---
    bm = bmesh.new()
    for z in P['rope_z']:
        c = at(z)
        L.add_torus(bm, P['rope_R'], P['rope_r'], center=c, seg=18, ring=6, mi=0)
    L.new_object(col, "Rope", bm, [m_rope])

    flame = at(z1 + 0.02)
    return sc, flame


def _render_light(sc, target, dist, views, out_prefix, res=(900, 1100), height=0.35):
    """Копия L.render_views на Workbench (флаг --light): EEVEE падает при нехватке памяти
    (2026-11-30, открыты 3 редактора Unity). furn_lib не меняем."""
    import bpy
    from mathutils import Vector
    col = sc.collection
    cam = bpy.data.objects.get("FL_Cam") or bpy.data.objects.new("FL_Cam", bpy.data.cameras.new("FL_Cam"))
    if cam.name not in col.objects:
        col.objects.link(cam)
    cam.data.lens = 50
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
    sh.show_cavity, sh.show_shadows, sh.background_type = True, True, 'VIEWPORT'
    sh.background_color = (1, 1, 1)
    sh.show_backface_culling = True
    ink = bpy.data.materials.get("FL_InkPreview")
    if ink:
        ink.diffuse_color = (0.02, 0.015, 0.02, 1)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'
    paths = []
    for i, yaw in enumerate(views):
        r = math.radians(yaw)
        cam.location = Vector(target) + Vector((math.sin(r) * dist, -math.cos(r) * dist, dist * height))
        L.look_at(cam, target)
        sc.render.filepath = f"{out_prefix}_{i}.png"
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
        paths.append(sc.render.filepath)
    return paths


if "--light" in sys.argv:
    L.render_views = _render_light

sc, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", A.tri_count(objs))
A.preview_ao(sc)
result = L.finish(sc, "BeaconCairn", P, ("Core", "Stake", "BarkCore"), CONCEPT_DIR, target=(0, 0, 0.85), dist=4.2,
                  views=(-35, 30), height=0.35, version="v3", export=EXPORT,
                  meta={"collider": "box", "sockets": {"Flame": list(flame)}})
print("RESULT", result)
