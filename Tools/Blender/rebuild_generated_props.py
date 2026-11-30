"""Пересборка пропов из генератора 3D (concept_texture_prop.py) пачкой — обычный Python (не Blender).

    python -I Tools/Blender/rebuild_generated_props.py [имя_папки ...] [--jobs 3] [--out out_auto]

Таблица MODELS — как каждый проп собирался (папка в ArtSource/Generated/Props, имя в Unity, высота, треугольники,
текстура, концепт). Результат — ArtSource/Generated/Props/<папка>/<out>/ (старые сборки не трогаются), в конце —
сводка: число треугольников, IoU силуэта, покрытие текстурой, складки, WARNING. В Unity переносить после сверки снимков:
<Имя>.fbx и <Имя>_BaseColor.png → Assets/Art/Generated/Props/<Имя>/ (префаб подхватит сетку сам).
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
SCRIPT = os.path.join(ROOT, "Tools", "Blender", "concept_texture_prop.py")
PROPS = os.path.join(ROOT, "ArtSource", "Generated", "Props")

# папка, имя, высота м, треугольники, текстура px, концепт, [воксели, сглаживание] (по умолчанию auto, 6).
# "220", "0" — старый способ: у этих моделей он оказался не хуже (2026-11-25, сверка снимков и доли вывернутых граней):
# твёрдые пропы с мелкой деталью (бочка, колодец, поленница, калитка — крупный воксель размывает плетение и торцы),
# дуб (ленты и мох на ветках расплываются), сосна (игольчатые ярусы — складки естественны, auto и 100/3 хуже),
# липа, сухое дерево, груда камней (без разницы или хуже).
MODELS = [
    ("barrel", "Barrel_Hunyuan", 0.9, 3000, 1024, "concept.jpg", "220", "0"),
    ("basket_herbs", "BasketHerbs_Hunyuan", 0.6, 4000, 1024, "concept.jpg"),
    ("bench", "Bench_Hunyuan", 0.45, 3000, 1024, "concept.jpg"),
    ("boulder_round", "Boulder_Hunyuan", 1.3, 6880, 1024, "concept.jpg", "40", "6"),
    ("brushwood", "Brushwood_Hunyuan", 0.6, 4000, 1024, "concept.jpg"),
    ("bush_b", "BushBerry_Hunyuan", 1.1, 5000, 1024, "concept.jpg"),
    ("bush_hazel", "BushHazel_Hunyuan", 2.0, 6574, 1024, "concept.jpg", "45", "6"),
    ("chopping_block", "ChoppingBlock_Hunyuan", 0.95, 3500, 1024, "concept.jpg"),
    ("crate", "Crate_Hunyuan", 1.2, 3000, 1024, "concept2.jpg"),
    ("dead_tree", "DeadTree_Hunyuan", 5.0, 7000, 2048, "concept.jpg", "220", "0"),
    ("fallen_log", "FallenLog_Hunyuan", 0.75, 4000, 1024, "concept.jpg"),
    ("oak_old", "OakOld_Hunyuan", 8.0, 9000, 2048, "concept.jpg", "220", "0"),
    ("rock_cluster", "RockCluster_Hunyuan", 0.6, 3000, 1024, "concept.jpg", "220", "0"),
    ("rock_tall", "RockTall_Hunyuan", 2.2, 3000, 1024, "concept.jpg"),
    ("stump_broken", "StumpBroken_Hunyuan", 1.4, 4000, 1024, "concept.jpg"),
    ("tree_birch", "TreeBirch_Hunyuan", 6.0, 8000, 2048, "concept.jpg"),
    ("tree_linden", "TreeLinden_Hunyuan", 7.0, 8000, 2048, "concept.jpg", "220", "0"),
    ("tree_pine", "TreePine_Hunyuan", 8.0, 8000, 2048, "concept.jpg", "220", "0"),
    ("tree_young", "TreeYoung_Hunyuan", 2.5, 4000, 1024, "concept.jpg", "60", "4"),
    ("wattle_gate", "WattleGate_Hunyuan", 1.4, 6000, 1024, "concept.jpg", "220", "0"),
    ("well", "Well_Hunyuan", 2.3, 6000, 1024, "concept.jpg", "220", "0"),
    ("woodpile", "Woodpile_Hunyuan", 1.2, 5000, 1024, "concept.jpg", "220", "0"),
]
# Не здесь: котёл и пень Hunyuan (пришли с текстурой генератора), грибы (build_mushrooms.py),
# плетень (генератор слепил прутья в 46 тыс. треуг. — делать скриптом), Stump_Concept (опыт).


def build(row, out):
    folder, name, height, tris, tex, concept = row[:6]
    extra = list(row[6:8])
    d = os.path.join(PROPS, folder)
    out_dir = os.path.join(d, out)
    cmd = [BLENDER, "-b", "--factory-startup", "--python", SCRIPT, "--", os.path.join(d, "raw.glb"),
           os.path.join(d, concept), out_dir, name, str(height), str(tris), str(tex)] + extra
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "log.txt"), "w", encoding="utf-8") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    text = open(os.path.join(out_dir, "log.txt"), encoding="utf-8", errors="replace").read()
    rep = next((json.loads(l[len("REPORT_JSON "):]) for l in text.splitlines() if l.startswith("REPORT_JSON ")), None)
    warn = "WARNING" in text
    if rep is None:
        return f"{folder:15} FAILED (см. {out}/log.txt)"
    fit = rep.get("camera_fit", [{}])[0]
    return (f"{folder:15} vox {rep.get('voxels'):>5} remesh {rep.get('remesh_tris'):>6} tris {rep.get('tris'):>5} "
            f"iou {fit.get('iou')} cover {rep.get('covered')} folds {rep.get('folds'):.2%} flipped {rep.get('flipped'):.2%}"
            + ("  WARNING" if warn else ""))


def main():
    argv = sys.argv[1:]
    jobs, out = 3, "out_auto"
    if "--jobs" in argv:
        i = argv.index("--jobs"); jobs = int(argv[i + 1]); del argv[i:i + 2]
    if "--out" in argv:
        i = argv.index("--out"); out = argv[i + 1]; del argv[i:i + 2]
    rows = [r for r in MODELS if not argv or r[0] in argv]
    with ThreadPoolExecutor(jobs) as pool:
        for line in pool.map(lambda r: build(r, out), rows):
            print(line, flush=True)


if __name__ == "__main__":
    main()
