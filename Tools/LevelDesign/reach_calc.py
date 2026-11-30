"""Радиус вылазки (L7): куда героиня дойдёт и вернётся при данном расходе маны.

python -I Tools/LevelDesign/reach_calc.py Tools/LevelDesign/zones/z1_opushka.json

Расход в секунду = туман × время суток (+ светлячок); половина запаса без «времени на дела» — в одну сторону.
Время пути — по прямой × 1,15 (тропы виляют) шагом. Все числа — стартовые для профиля баланса и тумана.
"""
import json, math, sys

WALK = 2.5          # м/с, шаг (профиль баланса)
WIGGLE = 1.15       # тропа длиннее прямой
RESERVE = 30.0      # с на дела в точке (сбор, обряд, бой)

# Стадии прогресса: (название, запас маны, расход днём, множитель тумана)
STAGES = [
    ("Старт",                         100, 0.6, 1.00),
    ("Спасён дух луга (туман ×0,85)", 100, 0.6, 0.85),
    ("+ 2 сестры дома (+10 маны каждая)", 120, 0.6, 0.85),
    ("+ 4 сестры, 2 духа",            140, 0.6, 0.85 ** 2),
]
NIGHT = 2.0          # ночь — туман ×2
FIREFLY = 0.8        # светлячок, маны/с сверху
CANDLE = 0.5         # свеча с собой — туман вокруг ×0,5


def reach(mana, drain):
    return max(0.0, (mana / drain - RESERVE) / 2.0)


def main(path):
    sys.stdout.reconfigure(encoding="utf-8")
    z = json.load(open(path, encoding="utf-8"))
    gate = tuple(z["home"]["gate"])
    pts = {p["label"].split(" — ")[0]: tuple(p["pos"]) for p in z["pois"]}
    oak_altar = (156.0, 100.0)  # Предложение: первый алтарь у дуба, на перекрёстке
    pts["Алтарь у дуба (новый)"] = oak_altar
    t = lambda a, b: math.dist(a, b) * WIGGLE / WALK

    print("## Время шагом, с: от калитки / от алтаря у дуба\n")
    print("| Точка | от калитки | от алтаря у дуба |")
    print("|---|---|---|")
    for name, p in sorted(pts.items(), key=lambda kv: t(gate, kv[1])):
        print(f"| {name} | {t(gate, p):.0f} | {t(oak_altar, p):.0f} |")

    print("\n## Радиус в одну сторону, с (туда, 30 с на дела, обратно)\n")
    print("| Стадия | день | ночь | ночь + светлячок | ночь + свеча | день + свеча |")
    print("|---|---|---|---|---|---|")
    for name, mana, day, fog in STAGES:
        d, n = day * fog, day * fog * NIGHT
        print(f"| {name} | {reach(mana, d):.0f} | {reach(mana, n):.0f} | {reach(mana, n + FIREFLY):.0f} "
              f"| {reach(mana, n * CANDLE):.0f} | {reach(mana, d * CANDLE):.0f} |")


if __name__ == "__main__":
    main(sys.argv[1])
