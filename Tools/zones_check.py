# A1 (ZONES_MAP.md). Запуск: python -X utf8 Tools/zones_check.py
# Перебор схемы связей: все порядки сбора даров, проверка тупиков и самых ранних позиций
from itertools import permutations

# Вход в зону: любой из наборов (ИЛИ из И)
zones = {
    'Z1': [set()],
    'Z2': [{'Земля'}],
    'Z3': [{'Вода'}],
    'Z4': [{'Воздух'}],
    'Z5': [{'Психокинез'}, {'Превращение'}],
    'Z6': [{'Исцеление'}],
}
# Могила: зона + доп. условие (ИЛИ из И); 'COVEN11' — дома 11 сестёр
graves = {
    'Огонь':        ('HOME', [set()]),
    'Земля':        ('Z1', [set()]),
    'Превращение':  ('Z1', [{'Воздух'}]),
    'Вода':         ('Z2', [set()]),
    'Зельеварение': ('Z2', [{'Психокинез'}]),
    'Воздух':       ('Z3', [set()]),
    'Исцеление':    ('Z3', [{'Некромантия'}]),
    'Психокинез':   ('Z4', [set()]),
    'Ментальность': ('Z4', [{'Превращение'}]),
    'Телепортация': ('Z5', [{'Психокинез', 'Превращение'}]),
    'Некромантия':  ('Z5', [{'Ментальность'}, {'Превращение'}]),
    'Сотворение':   ('Z6', [{'COVEN11'}]),
}

def ok(have, alts):
    return any(a <= have for a in alts)

def reachable(have):
    zones_open = {'HOME'} | {z for z, alts in zones.items() if ok(have, alts)}
    res = []
    for g, (z, alts) in graves.items():
        if g in have or z not in zones_open:
            continue
        h = set(have)
        if len(have) >= 11:
            h.add('COVEN11')
        if ok(h, alts):
            res.append(g)
    return res

# Перебор всех жадных порядков (на каждом шаге — любая доступная могила)
orders = 0
dead = 0
earliest = {g: 99 for g in graves}
latest = {g: 0 for g in graves}
def walk(have, seq):
    global orders, dead
    nxt = reachable(have)
    if not nxt:
        if len(have) < len(graves):
            dead += 1
        else:
            orders += 1
            for i, g in enumerate(seq):
                earliest[g] = min(earliest[g], i + 1)
                latest[g] = max(latest[g], i + 1)
        return
    for g in nxt:
        walk(have | {g}, seq + [g])

walk({'Огонь'}, ['Огонь'])  # Огонь — пролог, всегда первый
print('полных порядков:', orders, ' тупиков:', dead)
for g in graves:
    print(f'{g:13s} самое раннее {earliest[g]:2d}, самое позднее {latest[g]:2d}')
