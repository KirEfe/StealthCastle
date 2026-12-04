# Сверочный рендер вещей героини v2 (Workbench, орто). Запуск:
#   blender.exe --background <blend> --python heroine_v2_render_views.py -- <папка> <объекты,через,запятую> <имя> [front,side,back] [поза|-] [орто 1.9] [центр z 0.84]
#   RV_RES=420,760 — размер одного вида; RV_CX — сдвиг центра по X. Позы — POSES в heroine_v2_outfit_lib.py
import sys
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())
S=ARGV[0]; objs=ARGV[1].split(","); tag=ARGV[2]; views=tuple(ARGV[3].split(",")) if len(ARGV)>3 else ("front","side","back")
pose=(ARGV[4] or None) if len(ARGV)>4 and ARGV[4]!="-" else None
ortho=float(ARGV[5]) if len(ARGV)>5 else 1.9
cz=float(ARGV[6]) if len(ARGV)>6 else 0.84
import os
res=tuple(int(x) for x in os.environ.get("RV_RES","420,760").split(","))
cx=float(os.environ.get("RV_CX","0"))
render_views(S+"/"+tag+".png",objs,views=views,pose=pose,ortho=ortho,center=(cx,0,cz),res=res)
