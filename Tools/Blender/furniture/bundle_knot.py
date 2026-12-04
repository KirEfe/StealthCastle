"""Узелок с добычей (02 В8, §11): платок, завязанный узлом с двумя ушками, лежит на земле там, где героиню забрал
морок. Вид в игре — FX_Bundle: эта модель + тёплая искра Светлячка над ней (видна сквозь туман).

Почему платок, а не мешок: узелок из платка — свой, домашний предмет (не трофей и не сундук); ушки узла дают
силуэт, который не спутать с камнем или грибом. Цвет — выцветшая марена: тёплое пятно среди мха и сланца,
перекликается с искрой, но не светится сам.
Контур: весь тонкий — предмет мелкий (как свеча), толстый съел бы ушки.
Запуск: blender -b --factory-startup --python bundle_knot.py [-- --export]
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402

importlib.reload(L)
importlib.reload(A)

P = dict(
    body_r=0.22, body_h=0.20,             # тело узла: радиус, высота до горловины
    neck_r=0.045, knot=(0.10, 0.08, 0.07),  # горловина и узел
    ear_len=0.19, ear_w=0.085, ear_t=0.025, ear_tilt=58.0,   # ушки: длина, ширина, толщина, наклон от вертикали (°)
    ear2_len=0.12, ear2_tilt=40.0,       # вторая пара концов — короче, поперёк
    folds=0.012, seed=4,
    ink=0.05, ink_fine=0.012,
)
CLOTH = (0.62, 0.30, 0.22)      # выцветшая марена
CLOTH_DK = (0.48, 0.23, 0.18)   # узел, складки в тени
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/Concepts/Props/bundle"


def build():
    sc = L.work_scene("BundleKnot")
    col = sc.collection
    m_cl = L.material("BK_Cloth", CLOTH, rough=0.95)
    m_dk = L.material("BK_ClothDark", CLOTH_DK, rough=0.95)

    R, H, nr = P['body_r'], P['body_h'], P['neck_r']
    # --- тело: приплюснутый ком ткани, к горловине собран складками ---
    bm = bmesh.new()
    prof = [(0.0, 0.0), (R * 0.78, 0.0), (R, H * 0.28), (R * 0.93, H * 0.58), (R * 0.55, H * 0.85), (nr, H), (0.0, H + 0.01)]
    A.add_lathe(bm, prof, seg=20, mi=0, jitter=0.012, seed=P['seed'])
    for v in bm.verts:   # складки: волна по кругу, сильнее у горловины
        a = math.atan2(v.co.y, v.co.x)
        k = min(max(v.co.z / H, 0.0), 1.0)
        rr = math.hypot(v.co.x, v.co.y)
        if rr > 1e-4:
            s = 1.0 + P['folds'] / max(rr, 0.03) * k * math.sin(a * 7 + 0.5)
            v.co.x *= s
            v.co.y *= s
    L.new_object(col, "Body", bm, [m_cl])

    # --- узел и два ушка концов платка ---
    kx, ky, kz = P['knot']
    bm = bmesh.new()
    L.add_blob(bm, (kx, ky, kz), (0.0, 0.0, H + kz * 0.35), mi=0, subdiv=2)
    L.new_object(col, "Knot", bm, [m_dk])
    bm = bmesh.new()
    t = math.radians(P['ear_tilt'])
    for sgn in (1, -1):
        c = (sgn * math.sin(t) * P['ear_len'] * 0.5, 0.0, H + kz * 0.5 + math.cos(t) * P['ear_len'] * 0.5)
        m = L.rot_matrix(ry=sgn * t, rz=sgn * 0.25)
        L.add_blob(bm, (P['ear_w'], P['ear_t'], P['ear_len']), c, mi=0, matrix=m, subdiv=2)
        t2 = math.radians(P['ear2_tilt'])
        c2 = (0.0, sgn * math.sin(t2) * P['ear2_len'] * 0.5, H + kz * 0.4 + math.cos(t2) * P['ear2_len'] * 0.5)
        m2 = L.rot_matrix(rx=-sgn * t2, rz=math.pi / 2 + sgn * 0.3)
        L.add_blob(bm, (P['ear_w'] * 0.8, P['ear_t'], P['ear2_len']), c2, mi=0, matrix=m2, subdiv=2)
    L.new_object(col, "Ears", bm, [m_cl])
    return sc




def _render_light(sc, target, dist, views, out_prefix, res=(900, 1100), height=0.35):
    """Предпросмотр на Workbench с отсечением задних граней (как beacon_cairn --light): EEVEE в фоне
    рисует оболочку контура поверх модели — чёрный силуэт. furn_lib не меняем."""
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


L.render_views = _render_light
sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", A.tri_count(objs))
A.preview_ao(sc)
result = L.finish(sc, "BundleKnot", P, (), CONCEPT_DIR, target=(0, 0, 0.16), dist=1.4,
                  views=(-35, 30), height=0.6, version="v1", export=EXPORT, meta={"collider": "none"})
print("RESULT", result)
