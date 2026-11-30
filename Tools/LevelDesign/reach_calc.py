"""Радиус вылазки (04 §4, Т10): куда героиня дойдёт и вернётся, пока хватает маны.

python -I Tools/LevelDesign/reach_calc.py Tools/LevelDesign/zones/z1_opushka_v2test.json

Числа игры читаются из профилей (`Assets/Prefabs/Isometric3D/Resources/*Profile3D.asset`):
шаг — BalanceProfile3D.walkSpeed, запас — manaMax, расход — FogProfile3D.manaDrainPerStrength × baseStrength,
ночь — nightMultiplier, спасённый Хранитель — savedSpiritFactor.
Числа самого расчёта — в раскладке зоны, блок "reach": wiggle (тропа длиннее прямой), reserve (секунды на дела
в точке: бой, сбор, разговор), from (тёплые места, от которых считаем: калитка и алтари по id точки).

Не учитывается: искры Огня и касания мороков (тоже тратят ману) — поэтому «впритык» = «не дойдёт».
Свеча и Светлячок ману не берегут и не тратят (02 §4), в расчёт не входят.
Алтарь восполняет ману (altarManaRegen), поэтому от зажжённого алтаря радиус считается заново, как от калитки.
"""
import json, math, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PROFILES = os.path.join(ROOT, "Assets", "Prefabs", "Isometric3D", "Resources")


def profile(name, *fields):
    text = open(os.path.join(PROFILES, name + ".asset"), encoding="utf-8").read()
    out = {}
    for f in fields:
        m = re.search(rf"^\s*{f}: ([-\d.e]+)\s*$", text, re.M)
        if not m:
            sys.exit(f"нет поля {name}.{f}")
        out[f] = float(m.group(1))
    return out


def one_way(mana, drain, reserve):
    """Секунды пути в одну сторону: туда, дела, обратно."""
    return max(0.0, (mana / drain - reserve) / 2.0)


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    z = json.load(open(path, encoding="utf-8"))
    cfg = z["reach"]
    bal = profile("BalanceProfile3D", "walkSpeed", "manaMax")
    fog = profile("FogProfile3D", "baseStrength", "manaDrainPerStrength", "nightMultiplier", "savedSpiritFactor")

    walk, mana = bal["walkSpeed"], bal["manaMax"]
    day = fog["baseStrength"] * fog["manaDrainPerStrength"]
    stages = [("Старт", 1.0), ("Леший спасён", fog["savedSpiritFactor"])]

    pois = {p["id"]: p for p in z["pois"]}
    short = lambda label: re.split(r" — |; ", label)[0]
    sources = [("калитка", tuple(z["home"]["gate"]))] + [
        (short(pois[i]["label"]), tuple(pois[i]["pos"])) for i in cfg["from"]]
    t = lambda a, b: math.dist(a, b) * cfg["wiggle"] / walk

    print(f"Профили: шаг {walk} м/с, мана {mana:g}, расход днём {day:g}/с, ночью ×{fog['nightMultiplier']:g}, "
          f"Хранитель ×{fog['savedSpiritFactor']:g}. Тропа ×{cfg['wiggle']}, на дела {cfg['reserve']:g} с.\n")

    print("## Радиус в одну сторону: секунды шагом (≈ метры по прямой)\n")
    print("| Стадия | день | ночь |")
    print("|---|---|---|")
    radius = {}
    for name, k in stages:
        d = one_way(mana, day * k, cfg["reserve"])
        n = one_way(mana, day * k * fog["nightMultiplier"], cfg["reserve"])
        radius[name] = (d, n)
        to_m = lambda s: s * walk / cfg["wiggle"]
        print(f"| {name} | {d:.0f} с (≈{to_m(d):.0f} м) | {n:.0f} с (≈{to_m(n):.0f} м) |")

    d0, n0 = radius["Старт"]
    print("\n## Время шагом до точек, с (✓ — хватает на старте ночью, · — только днём)\n")
    print("| # | Точка | " + " | ".join(f"от: {s}" for s, _ in sources) + " |")
    print("|---|---|" + "---|" * len(sources))
    for p in sorted(z["pois"], key=lambda p: t(sources[0][1], p["pos"])):
        cells = []
        for _, src in sources:
            s = t(src, p["pos"])
            cells.append(f"{s:.0f} {'✓' if s <= n0 else ('·' if s <= d0 else '✗')}")
        print(f"| {p['id']} | {short(p['label'])} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(sys.argv[1])
