# Промпты для концептов визуала (ведьмин дом)

Статус: 2026-11-19. Задача — получить **игровые концепты**, а не иллюстрации: кадры, похожие на скриншот игры с нашей камеры, в разных стилях, с одной и той же сценой. Тогда варианты можно сравнивать между собой и с прототипом.
Связано: `CONCEPT_WITCH_HOUSE.md` (тон, тема), мудборд v1 (настроение — «сумеречная сказка»; Билибин и кукольный дом отклонены автором).

## Как пользоваться

1. **Одна сцена — разные стили.** Каждый промпт ниже — готовый текст целиком: стиль + общая сцена + время суток (основной — **сумерки**: видно и тёплый свет дома, и холод ночи). Копировать в Gemini или ChatGPT как есть.
2. **По 3–4 картинки на стиль.** Генераторы сильно разбрасывают результат; один кадр — не приговор стилю.
3. **Потом — правкой, а не заново.** Понравился кадр → попросить в том же чате: «keep everything exactly the same, change only the time of day to night» (строки для дня и ночи — в конце каждого стиля). Gemini и ChatGPT умеют править свою же картинку, сцена сохраняется.
4. **Лист персонажей** — отдельным промптом (в конце), со вставкой стиля, который понравился.
5. **В промптах нет названий игр и имён художников** — нарочно: генераторы тогда копируют чужое (и это вопрос прав), а нам нужно своё. Стиль описан признаками.
6. Формат: широкий кадр **16:9**. Если генератор добавляет текст, рамки или интерфейс — повторить с «no text, no UI».

## Чек-лист для разбора результатов

Смотрим вместе по пунктам, а не «нравится / не нравится»:
- **Героиня читается** с такой высоты (силуэт шляпы, светлое пятно), её видно за 1 секунду.
- **Пропы маскировки** (бочки, ящики, мешки, стога) выглядят «своими» в мире — героиня-проп не выдаст себя.
- **Ночь работает:** тёмная, но читаемая; тёплый свет дома — главный ориентир.
- **Тон:** уютно, но не мило; жутко, но печально; не хоррор.
- **Дом** выглядит как родовой дом древнего ведьминого рода — старый, «с характером», а не избушка и не игрушка.
- **Посильно:** можно представить, как это сделать нашими силами (простые модели + свет / нужен художник на каждую текстуру).

---

## Общая сцена (уже вставлена в каждый промпт)

Для справки — что одинаково во всех кадрах:
- **Камера:** изометрия сверху-сбоку, наклон ~50°, кадр как в игре; героиня маленькая (≈ 1/12 высоты кадра).
- **Дом:** старый родовой дом ведьминого рода на краю леса — тёмный брус и камень, крутая покосившаяся крыша с мхом, резные знаки на ставнях, сушёные травы, одно окно светится тёплым, остальные тёмные (дом ещё спит). Огород, низкий плетень с калиткой, каменный круг для обряда во дворе.
- **Героиня:** молодая ведьма, широкополая остроконечная шляпа с заломленным назад концом и моховой лентой, тёмно-бирюзовый плащ, сливовая юбка, янтарный пояс, метла за спиной; над плечом — маленький зелёный светлячок.
- **Мир:** опушка с высокими старыми деревьями, тропинка от калитки в лес, у забора бочки, ящики, мешки, стог.
- **Опасность:** на опушке, полускрытый туманом, — одичавший лесной дух: высокий, исхудалый, из коры, мха и тумана, с тусклыми глазами; жуткий, но печальный.

---

## 1. Сумеречная сказка

Приглушённый живой лес, слои тумана, мягкий свет, тёплые окна против холодной сине-зелёной ночи. Стилизованное 3D с мягкими градиентами. **Лучшее попадание в тон по мудборду; проверить — как это выглядит в игре.**

```
Isometric video game screenshot, high three-quarter top-down camera at about 50 degrees, stylized 3D game art with soft painterly gradients and simple readable shapes, muted moss-green, birch-grey and umber palette, layered ground fog, soft volumetric light shafts, atmospheric depth with distant trees fading into mist. Scene: an ancient ancestral witch house at the edge of an old forest — dark weathered timber and mossy stone foundation, steep crooked roof covered in moss, carved protective symbols on wooden shutters, bundles of drying herbs, one window glowing with warm amber light while the other windows are dark, as if the house is asleep. A small vegetable garden, a low wattle fence with a gate, a ring of old standing stones in the yard for rituals. A dirt path leads from the gate into the forest of tall ancient trees. Barrels, crates, sacks and a haystack stand by the fence. A young witch walks on the path, small in frame: wide-brimmed pointed hat with the tip bent backwards and a moss-green band, dark teal cloak, plum skirt, amber belt, a broom on her back, a tiny green glowing firefly floating above her shoulder. At the forest edge, half-hidden in fog, a tall gaunt forest spirit made of bark, moss and mist with dim pale eyes — eerie but sad, not monstrous. Time: dusk, violet sky fading into teal, warm window light against the cold blue-green shadows. Cozy but not cute, quiet folk-tale mood with a shadow of danger. No text, no UI, 16:9.
```
Не надо (если генератор понимает «negative»): `cute chibi proportions, pastel colors, photorealism, horror gore, text, user interface, frame, watermark`

- **День:** `Keep everything exactly the same, change the time of day to a soft overcast morning: diffuse light, light mist between the trees, the spirit is gone, the window is no longer glowing.`
- **Ночь:** `Keep everything exactly the same, change the time of day to deep night: cold blue-green moonlight, dense ground fog, the warm amber window and the green firefly are the main light sources, the spirit's eyes glow faintly.`

## 2. Гравюра гримуара

Мир, будто напечатанный в старой книге заклинаний: контур тушью, штриховка в тенях, ограниченная палитра с цветными акцентами. Европейская гравюра, не лубок. **Своё лицо и связь с гримуаром; риск — шумно с высокой камеры, дорого в производстве.**

```
Isometric video game screenshot, high three-quarter top-down camera at about 50 degrees, stylized 3D game rendered like an old engraved woodcut from a grimoire: bold ink outlines, cross-hatching in the shadows, aged parchment tones, limited palette of ink black, bone white, faded ochre and deep forest green, with selective colour accents of warm amber light and teal. Scene: an ancient ancestral witch house at the edge of an old forest — dark weathered timber and mossy stone foundation, steep crooked roof covered in moss, carved protective symbols on wooden shutters, bundles of drying herbs, one window glowing with warm amber light while the other windows are dark, as if the house is asleep. A small vegetable garden, a low wattle fence with a gate, a ring of old standing stones in the yard for rituals. A dirt path leads from the gate into the forest of tall ancient trees with twisted roots. Barrels, crates, sacks and a haystack stand by the fence. A young witch walks on the path, small in frame: wide-brimmed pointed hat with the tip bent backwards and a moss-green band, dark teal cloak, plum skirt, amber belt, a broom on her back, a tiny green glowing firefly above her shoulder. At the forest edge, half-hidden in hatched fog, a tall gaunt forest spirit made of bark and moss with dim pale eyes — eerie but sad. Time: dusk. Mysterious, old-world, folk-tale mood, cozy warmth of the lit window against the dark ink forest. No text, no UI, no page borders, 16:9.
```
Не надо: `cute, chibi, pastel, photorealism, Slavic folk ornament, text, letters, frame, UI`

- **День:** `Keep everything exactly the same, change it to daytime: brighter parchment tones, lighter hatching, the spirit is gone, the window is dark.`
- **Ночь:** `Keep everything exactly the same, change it to night: deep ink-blue shadows with dense hatching, only the amber window and the green firefly in colour.`

## 3. Стоп-моушен диорама

Как кадр кукольного анимационного фильма: осязаемые материалы (резное дерево, войлок, воск, мох, ткань), маленькая глубина резкости, практический свет. Тёмная сказка, а не игрушечный домик. **Очень уютно и «рукотворно»; риск — скатиться в мило, а духам не хватит угрозы.**

```
Isometric video game screenshot, high three-quarter top-down camera at about 50 degrees, looking like a dark fairy-tale stop-motion film set: handcrafted miniature with tactile materials — carved and weathered wood, felt, real moss, wax, stitched fabric, sculpted clay — shallow depth of field, practical warm lights, slightly uneven handmade shapes. Scene: an ancient ancestral witch house at the edge of an old forest — dark weathered timber and mossy stone foundation, steep crooked roof covered in moss, carved protective symbols on wooden shutters, bundles of drying herbs, one window glowing with warm amber candlelight while the other windows are dark, as if the house is asleep. A small vegetable garden, a low wattle fence with a gate, a ring of old standing stones in the yard for rituals. A dirt path leads from the gate into a forest of tall gnarled trees. Barrels, crates, sacks and a haystack stand by the fence. A young witch puppet walks on the path, small in frame, realistic slender proportions: wide-brimmed pointed felt hat with the tip bent backwards and a moss band, dark teal wool cloak, plum skirt, amber belt, a broom on her back, a tiny green glowing firefly above her shoulder. At the forest edge, half-hidden in cotton-like fog, a tall gaunt forest spirit puppet made of bark, moss and grey wool with dim glass eyes — eerie but sad. Time: dusk, cold blue fill light against the warm window. Melancholic and cozy, not cute, not a toy. No text, no UI, 16:9.
```
Не надо: `cute toy, big heads, chibi, bright plastic colors, dollhouse cutaway, text, UI`

- **День:** `Keep everything exactly the same, change it to soft daylight through overcast sky, the spirit is gone, the window is dark.`
- **Ночь:** `Keep everything exactly the same, change it to night: cold blue moonlight, the warm candle-lit window and the green firefly are the only warm lights, the spirit's glass eyes catch the light.`

## 4. Гуашь (рисованное 3D)

Графичные крупные формы, мазки гуаши на текстурах, цветные тени, сильные силуэты. Выразительно и «дорого» на вид. **Хорошо читается с высоты; риск — нарисованный в текстуры свет спорит со сменой суток, нужен художник на текстуры.**

```
Isometric video game screenshot, high three-quarter top-down camera at about 50 degrees, hand-painted 3D game art with visible gouache brush strokes on textures, bold graphic shapes, strong silhouettes, coloured shadows (violet and teal shadows, warm amber highlights), slightly exaggerated proportions of architecture. Scene: an ancient ancestral witch house at the edge of an old forest — dark weathered timber and mossy stone foundation, steep crooked roof covered in moss, carved protective symbols on wooden shutters, bundles of drying herbs, one window glowing with warm amber light while the other windows are dark, as if the house is asleep. A small vegetable garden, a low wattle fence with a gate, a ring of old standing stones in the yard for rituals. A dirt path leads from the gate into the forest of tall ancient trees. Barrels, crates, sacks and a haystack stand by the fence. A young witch walks on the path, small in frame: wide-brimmed pointed hat with the tip bent backwards and a moss-green band, dark teal cloak, plum skirt, amber belt, a broom on her back, a tiny green glowing firefly above her shoulder. At the forest edge, half-hidden in painted mist, a tall gaunt forest spirit made of bark, moss and mist with dim pale eyes — eerie but sad. Time: dusk. Rich but controlled colour, cozy but not cute, folk-tale mystery. No text, no UI, 16:9.
```
Не надо: `cute, chibi, pastel candy colors, photorealism, gore, text, UI`

- **День / Ночь:** те же строки, что в стиле 1.

## 5. Атмосферный low-poly

Простая геометрия с плоскими гранями и ровными цветами; всю работу делают свет, туман, тени и цветокоррекция. **Ближе всего к тому, что мы умеем делать сами (Blender-конвейер, паки); риск — выглядеть «как все игры на ассетах», если свет и палитра не сильные.**

```
Isometric video game screenshot, high three-quarter top-down camera at about 50 degrees, atmospheric low-poly 3D game art: faceted simple geometry, flat colours without textures, soft global illumination, strong depth fog and colour grading doing the mood, long soft shadows, a restrained palette of moss green, slate, umber and dusk violet with warm amber light accents. Scene: an ancient ancestral witch house at the edge of an old forest — dark timber and stone foundation, steep crooked roof with moss, carved symbols on wooden shutters, bundles of drying herbs, one window glowing with warm amber light while the other windows are dark, as if the house is asleep. A small vegetable garden, a low wattle fence with a gate, a ring of old standing stones in the yard for rituals. A dirt path leads from the gate into the forest of tall low-poly trees. Barrels, crates, sacks and a haystack stand by the fence. A young witch walks on the path, small in frame: wide-brimmed pointed hat with the tip bent backwards and a moss-green band, dark teal cloak, plum skirt, amber belt, a broom on her back, a tiny green glowing firefly above her shoulder. At the forest edge, half-hidden in fog, a tall gaunt forest spirit of angular bark shapes and mist with dim pale eyes — eerie but sad. Time: dusk. Calm, melancholic, cozy but not cute. No text, no UI, 16:9.
```
Не надо: `cute, chibi, bright saturated toy colors, textures, photorealism, text, UI`

- **День / Ночь:** те же строки, что в стиле 1.

## 6. Театр теней (дикая карта)

Мир из плоских силуэтов-слоёв, как вырезанная бумага на просвет: чёрные силуэты на светящемся небе и тумане, свет сзади. Ночь — главная красота стиля. **Очень своё и ночное; риск — днём и в изометрии может не работать, игровые предметы трудно читать.**

```
Isometric video game screenshot, high three-quarter top-down camera at about 50 degrees, stylized 3D game made of layered paper-cut silhouettes like a shadow puppet theatre: dark flat cut-out shapes of trees, house and fence with delicate cut patterns, backlit by a glowing sky and luminous fog layers, rim light along the edges, only a few elements in colour. Scene: an ancient ancestral witch house at the edge of an old forest — steep crooked roof, carved patterns on shutters cut through as light holes, bundles of herbs, one window glowing with warm amber light while the other windows are dark, as if the house is asleep. A small garden, a low wattle fence with a gate, a ring of old standing stones in the yard. A path leads into the forest of tall cut-paper trees. Barrels, crates, sacks and a haystack by the fence as readable silhouettes. A young witch walks on the path, small in frame, the only figure with subtle colour: wide-brimmed pointed hat with the tip bent backwards, dark teal cloak, plum skirt, amber belt, a broom on her back, a tiny green glowing firefly above her shoulder. At the forest edge, a tall gaunt silhouette of a forest spirit with two dim pale eyes cut through — eerie but sad. Time: dusk, sky glowing from violet to teal behind everything. Poetic, quiet, mysterious. No text, no UI, 16:9.
```
Не надо: `cute, chibi, flat vector clip art, photorealism, text, UI`

- **Ночь:** `Keep everything exactly the same, change it to night: the sky glows deep teal with a large pale moon behind the trees, the amber window and the firefly are the brightest points.`

---

## Выбранный стиль (решение автора 2026-11-19): 4. Гуашь (рисованное 3D)

Рабочее название — **«Гуашь» / hand-painted 3D**. Опорные признаки для любых промптов (вставлять как `[СТИЛЬ]`):

```
hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere
```

Готовый лист персонажей в этом стиле:

```
Character and creature concept sheet for a cozy-dark witch video game, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Model sheet for 3D modeling: each character in a strict T-pose (arms straight out horizontally, palms down, legs slightly apart), shown in orthographic front, side and back views with no perspective, all views aligned on one ground line at the same scale, full body visible head to feet, even flat lighting without dramatic shadows, plain light grey background. Accessories (hat, broom, satchel) also shown separately next to the character. 1) The heroine: a young witch with slender proportions, head-to-body ratio about 1 to 6, not chibi, not childlike; wide-brimmed pointed hat with the tip bent backwards and a moss-green band, dark teal cloak, plum skirt, amber belt with a small satchel, sturdy boots, a broom on her back, a tiny green glowing firefly companion. 2) A feral forest spirit: tall, gaunt, made of twisted bark, moss and mist, branch-like antlers, dim pale eyes, eerie but sad, not monstrous. 3) A quiet ancestor ghost of the witch lineage: pale, translucent, calm, an old woman in a long hooded cloak. No text labels, no UI.
```
Не надо: `chibi, big head, cute childlike face, anime, pastel candy colors, photorealism, text, UI`

Лист — в **Т-позе**, ортогональные виды спереди, сбоку и сзади на одной линии земли, ровный свет: это референс для моделирования. Как персонаж читается с игровой камеры — отдельным запросом после листа (`show this character small, from a high isometric game camera, in the forest scene`).

Селяне и инспектор инквизиции пока не нужны (решение автора 2026-11-19) — их лист позже.

Почему так: на сгенерированных кадрах этого стиля героиня получалась с крупной головой и детской — поэтому в листе явно задано «1 к 6, не чиби, не ребёнок».

---

## Лист персонажей (после выбора стиля)

Вставить вместо `[СТИЛЬ]` первую строку понравившегося стиля (до слова `Scene:`).

```
Character and creature concept sheet for a cozy-dark witch video game, [СТИЛЬ]. Model sheet for 3D modeling: each character in a strict T-pose (arms straight out horizontally, palms down, legs slightly apart), shown in orthographic front, side and back views with no perspective, all views aligned on one ground line at the same scale, full body visible head to feet, even flat lighting without dramatic shadows, plain light grey background. Accessories (hat, broom, satchel) also shown separately next to the character. 1) The heroine: a young witch with slender realistic proportions (not chibi), wide-brimmed pointed hat with the tip bent backwards and a moss-green band, dark teal cloak, plum skirt, amber belt, sturdy boots, a broom on her back, a tiny green glowing firefly companion. 2) A feral forest spirit: tall, gaunt, made of bark, moss and mist, dim pale eyes, eerie but sad. 3) A quiet ancestor ghost of the witch lineage: pale, translucent, calm, an old woman in a long cloak. No text labels, no UI.
```

## Если хочется ещё направлений

Заготовки признаков — подставить вместо описания стиля в любом промпте:
- **Акварельная сказка:** `soft watercolor washes on paper texture, bleeding edges, light ink linework, airy and quiet`.
- **Северный готический:** `desaturated slate and moss palette, sharp gothic shapes, tall narrow roofs, strong rim light, mist, restrained warm accents`.
- **Витраж:** `shapes outlined in dark lead lines like stained glass, glowing jewel colours where light passes, dark surroundings`.

---

## Тест конвейера ассетов (2026-11-22)

Сравниваем три пути на одних и тех же ассетах (`ASSET_LIST_WITCH_HOUSE.md`, «Способы производства»):
**А** — Claude в Blender; **Б** — генерация 3D по картинке (Tripo / Meshy) + чистка; **В** — Claude в Blender + текстура из генератора изображений.
Ассеты: **котёл** (твёрдая форма), **пень с корнями** (органика), **героиня** (персонаж).
Готовые файлы класть сюда: `ArtSource/Generated/<Cauldron|Stump|Heroine>/` (картинки, скачанные GLB/FBX, текстуры).

### Шаг 1. Концепт-картинки (Gemini или ChatGPT) — вход для путей Б и А

Одна картинка на ассет. Требования генераторов 3D: один объект целиком, вид 3/4 чуть сверху, чистый белый фон, ровный свет, без падающих теней.

**Котёл**
```
A single game asset concept: an old witch's cauldron, hand-painted stylized 3D game art, visible gouache brush strokes on the texture, soft dark ink outlines, bold readable shape. Round-bellied black cast-iron pot on three short stubby legs, thick rolled rim, two small loop handles on the sides with a curved iron bail handle over the top, slightly dented, a few rust-brown and moss-green patches, faint carved protective symbols around the belly. Muted palette: charcoal iron, umber rust, moss green accents. Three-quarter view from slightly above, the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no fire, no liquid, no smoke, no text. Size reference: about 0.8 m tall.
```
Не надо: `photorealistic, metallic reflections, glossy highlights, multiple objects, scene, ground, shadow, text`

**Пень с корнями**
```
A single game asset concept: an old tree stump with gnarled roots, hand-painted stylized 3D game art, visible gouache brush strokes on the texture, soft dark ink outlines, bold readable silhouette. Wide oak stump about knee high, cut top with visible growth rings and cracks, thick twisting roots spreading out on the ground like fingers, rough bark with deep vertical grooves, patches of moss on one side, two tiny mushrooms at the base. Muted palette: umber and grey-brown bark, pale ochre cut wood, moss green. Three-quarter view from slightly above, the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no grass, no ground, no text. Size reference: about 0.9 m tall, 1.4 m wide with roots.
```
Не надо: `photorealistic, multiple objects, forest, ground plane, shadow, text`

Сгенерировать 2–3 варианта, выбрать один, сохранить как `concept.png` в папку ассета.

### Шаг 2. Путь Б — генерация 3D (Tripo или Meshy, бесплатные кредиты)

- **Котёл и пень:** загрузить `concept.png` в режиме «изображение → 3D».
- **Героиня:** режим с несколькими видами (multi-view / multi-image), файлы из `Concepts/Characters/heroine_views_tpose/` (Т-поза, лист B: руки отведены от плаща — генератор не склеит их с тканью; метла — отдельным ассетом). Старые виды в А-позе (`heroine_views/`, лист A) — не использовать: руки у плаща срастаются с ним в одну сетку.
  - `1_front.png` — вид спереди;
  - `2_side.png` — **вид справа** (героиня смотрит влево на картинке; руки в Т-позе направлены на зрителя и не видны — это нормально);
  - `3_back.png` — вид сзади.
  Если сервис просит слоты «front / left / back / right» — боковой в слот **right**. Если на модели метла или сумка оказались не на той стороне — поменять слот на left.
  Есть версии на прозрачном фоне (`*.png`) и на белом (`*_white.png`) — брать ту, что сервис принимает.
- Настройки, если есть: число полигонов 3–5 тыс. (героиня — до 15 тыс.), текстура включена, рисованный/стилизованный стиль; авто-риг **не нужен** (риг делаю я на наш скелет).
- Скачать в **GLB** (или FBX) → в папку ассета как `gen_<сервис>.glb`. Записать, сколько ушло времени и кредитов.
- Перед использованием в игре — проверить условия сервиса для коммерческого использования (особенно на бесплатном тарифе).

### Шаг 3. Путь В — текстуры (генератор изображений)

Квадрат, бесшовно, без света; потом я довожу шов и снимаю остатки теней.

**Котёл — чугун**
```
Seamless tileable texture, hand-painted gouache style for a stylized 3D game: old dark cast iron surface, visible brush strokes, subtle hammered dents, small rust-brown and moss-green patches, flat even lighting, no highlights, no shadows, no reflections, top-down orthographic, square.
```
**Пень — кора**
```
Seamless tileable texture, hand-painted gouache style for a stylized 3D game: rough oak bark with deep vertical grooves, umber and grey-brown, soft moss-green patches, visible brush strokes, flat even lighting, no shadows, top-down orthographic, square.
```
**Пень — срез сверху**
```
Hand-painted gouache texture for a stylized 3D game: top of a cut oak stump seen straight from above, concentric growth rings in pale ochre and warm brown, a few radial cracks, darker bark ring at the edge, visible brush strokes, flat even lighting, no shadows, centered circle filling the square.
```

### Шаг 4. Дальше — Claude

Чистка (масштаб, сетка, снятие света, палитра, коллайдер, префаб), путь А и В для тех же ассетов, рендеры в игре днём и ночью, слепое сравнение «А / Б / В», замер времени.

## Пропсы дома и леса → картинка → Hunyuan3D (2026-11-23)

Конвейер, проверенный на пне: **картинка из генератора → ComfyUI + Hunyuan3D turbo (модель без текстуры) → Claude: чистка, упрощение, текстура проекцией с этой же картинки, префаб** (`Tools/Blender/concept_texture_prop.py`, ~45 с на проп).

### Правила (почему промпты такие)

- **Один предмет, белый фон, без тени и земли** — генератор 3D строит всё, что видит: тень становится «блином», трава — шипами.
- **Вид 3/4 сверху, около 30°, у всех одинаковый** — по этому ракурсу Claude находит камеру концепта и проецирует краску; он же близок к игровой камере (38°).
- **Крупные толстые формы, без тонких деталей** — тонкое (прутья, верёвки, ручки) генератор превращает в капли или дыры, а с игровой камеры (15 м) мелочь всё равно не видна. Важны силуэт и большие пятна цвета.
- **Почти симметричные предметы получаются лучше всего**: невидимую сторону Claude закрашивает тем же рисунком (зеркально). У несимметричных (пугало) задняя сторона будет «додумана».
- Сгенерировать 2–3 варианта, взять тот, где силуэт чище и предмет целиком в кадре.
- **Имена файлов** — как в заголовках ниже: `well.png` и `well.glb`. Класть в `ArtSource/Generated/Props/<имя>/` или в Downloads — скажи, куда.
- Палитра — как у героини и пня: приглушённые сумеречные тона (умбра, серо-коричневое дерево, мох, тёмный камень, тёплая охра в акцентах).

Общие «не надо» (если генератор принимает негативный промпт):
```
photorealistic, glossy, metallic reflections, multiple objects, scene, ground, grass, cast shadow, text, watermark, cropped, thin wires, floating particles, blurry
```

Каждый промпт ниже — целиком, копировать как есть (общий хвост про стиль и ракурс уже внутри). ★ — нужно для базовой локации в первую очередь.

### Двор и дом снаружи

**★ well** — колодец
```
A single game asset concept: an old village well, round low wall of rough grey fieldstones with moss in the cracks, two thick wooden posts holding a small steep shingle roof, a thick wooden crank beam with a hanging wooden bucket. Muted palette: dark grey stone, weathered grey-brown wood, moss green accents. Size reference: about 1.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ wattle_fence** — плетень, один пролёт
```
A single game asset concept: one straight section of a rustic wattle fence, three thick wooden stakes with thick woven branches between them forming a dense solid panel, slightly uneven top, a few leaves stuck in the weave. Muted palette: grey-brown and umber wood, a little moss green. Size reference: about 1.8 m long and 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ wattle_gate** — калитка
```
A single game asset concept: a small rustic garden gate, two thick wooden posts with a simple gate panel of thick woven branches, a wooden latch, a small bundle of dried herbs tied to one post. Muted palette: grey-brown wood, umber, dry straw yellow accent. Size reference: about 1.3 m tall, 1.2 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ woodpile** — поленница
```
A single game asset concept: a neat stack of split firewood logs, round log ends facing forward showing pale wood and dark bark, stacked into a compact block, a few logs slightly sticking out. Muted palette: pale ochre log ends, dark umber bark. Size reference: about 1.2 m tall, 1.5 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ haystack** — стог (маскировка)
```
A single game asset concept: a rounded haystack shaped like a soft dome, a wooden pole sticking out of the top, loose straw in big painted clumps, slightly lopsided. Muted palette: dusty straw yellow, ochre, darker brown in the shadows. Size reference: about 2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ barrel** — бочка (нынешние бочки — из другого стиля)
```
A single game asset concept: an old wooden barrel, thick staves, two dark iron hoops, slightly bulging, a worn wooden lid, a patch of moss at the bottom. Muted palette: warm brown wood, dark iron, moss green accent. Size reference: about 0.9 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ crate** — ящик
```
A single game asset concept: a sturdy wooden crate made of thick planks with corner battens, slightly worn edges, a sack of grain leaning on top. Muted palette: grey-brown wood, beige burlap. Size reference: about 0.8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ basket_herbs** — корзина с травами
```
A single game asset concept: a round wicker basket with thick woven sides and a thick handle, filled with bundles of fresh herbs and a few mushrooms, the herbs forming big soft leafy clumps. Muted palette: straw brown basket, sage and moss green herbs, a touch of muted purple flowers. Size reference: about 0.5 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ chopping_block** — колода с топором
```
A single game asset concept: a thick tree-trunk chopping block with an axe stuck in the top, a few split wood chips at its base, growth rings on the cut top. Muted palette: ochre cut wood, dark bark, grey axe head. Size reference: about 0.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ bench** — лавка
```
A single game asset concept: a rustic wooden bench made from a thick split log seat on two chunky log legs, worn smooth on top. Muted palette: grey-brown weathered wood. Size reference: about 1.4 m long, 0.45 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**standing_stone** — камень круга обряда (сделать 2 варианта)
```
A single game asset concept: a tall weathered standing stone, slightly leaning, rough rounded edges, a carved spiral rune on its face, patches of moss and lichen at the base. Muted palette: cool dark grey stone, moss green, faint pale carving. Size reference: about 1.5 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**scarecrow** — пугало (ориентир; несимметричный)
```
A single game asset concept: a crooked scarecrow on a thick wooden cross, a burlap sack head with a stitched face, an old pointed hat, a ragged patched coat hanging in thick heavy folds, straw tufts at the sleeves. Muted palette: burlap beige, faded dark green coat, straw yellow. Size reference: about 1.9 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**clay_pots** — горшки и кувшины группой
```
A single game asset concept: a tight cluster of three clay pots and jugs of different heights standing together, thick rims, one with a cloth tied over the top, simple painted bands. Muted palette: terracotta and dusty orange-brown clay, cream cloth. Size reference: the tallest about 0.6 m. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**bee_skep** — соломенный улей на пне
```
A single game asset concept: a dome-shaped woven straw beehive (skep) sitting on a short thick tree stump, a small dark entrance hole at the bottom, a sprig of wildflowers beside it. Muted palette: warm straw yellow, dark bark brown, a touch of muted lavender. Size reference: about 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**lantern_post** — фонарь на столбе (свет ночью)
```
A single game asset concept: a thick wooden post with a hanging old iron lantern with a chunky frame and warm glowing glass panes, the post slightly crooked, a small roof cap on top of the post. Muted palette: dark weathered wood, dark iron, warm amber glow. Size reference: about 2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

### Дом внутри (база на 1–2 комнаты)

**★ hearth_oven** — печь-очаг (крафт, тёплый свет)
```
A single game asset concept: a rustic clay and stone hearth oven, rounded whitewashed clay body with cracks, a wide arched opening with glowing embers inside, a chunky chimney going up, a small ledge with clay pots on top. Muted palette: cream whitewash, grey stone, soot black, warm ember orange. Size reference: about 2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ table** — стол
```
A single game asset concept: a heavy rustic wooden table with a thick plank top and chunky legs, a few things on it: an open old book, a candle stub, a bowl. Muted palette: warm brown wood, cream pages, warm candle yellow. Size reference: about 1.5 m long, 0.8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ stool** — табурет
```
A single game asset concept: a simple three-legged wooden stool with a thick round seat and chunky legs. Muted palette: warm brown wood. Size reference: about 0.45 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ bed** — кровать
```
A single game asset concept: a small cozy wooden bed with a thick carved headboard, a lumpy straw mattress, a patchwork quilt in faded colors hanging in soft heavy folds, a round pillow. Muted palette: warm brown wood, faded patchwork of muted green, ochre and dusty purple. Size reference: about 2 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ chest** — сундук
```
A single game asset concept: an old wooden chest with a rounded lid, dark iron bands and a big iron lock plate, a faded painted floral pattern on the front. Muted palette: warm brown wood, dark iron, faded ochre and green paint. Size reference: about 0.9 m long, 0.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**shelf_jars** — полка с банками и книгами
```
A single game asset concept: a short sturdy wooden shelf unit with two thick shelves holding chunky glass jars with herbs, a stack of old books and a candle, everything big and simple. Muted palette: brown wood, dusty green and amber jars, faded book covers. Size reference: about 1.2 m tall, 1 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**candles** — свечи группой (знаки духа, свет)
```
A single game asset concept: a cluster of five thick melted candles of different heights on a chunky clay dish, thick wax drips, small warm flames. Muted palette: cream wax, terracotta dish, warm amber flames. Size reference: about 0.3 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

### Лес

**★ fallen_log** — поваленный ствол (маскировка, укрытие)
```
A single game asset concept: a thick fallen tree trunk lying on its side, broken jagged end, rough bark with deep grooves, big patches of moss on top, a cluster of small mushrooms growing from the side, one stubby broken branch. Muted palette: umber and grey-brown bark, pale broken wood, moss green, cream mushrooms. Size reference: about 3 m long, 0.7 m thick. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ boulder_round** — валун
```
A single game asset concept: a large rounded mossy boulder, smooth weathered shape with a few big cracks, a thick moss cap on top. Muted palette: cool dark grey stone, moss green on top. Size reference: about 1.3 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ rock_tall** — высокая скала
```
A single game asset concept: a tall angular rock outcrop made of three chunky stacked slabs, sharp but slightly worn edges, moss in the gaps, a small fern tuft at the base. Muted palette: blue-grey and warm grey stone, moss green. Size reference: about 2.2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ rock_cluster** — россыпь камней
```
A single game asset concept: a low cluster of four mossy rocks of different sizes huddled together, rounded shapes, moss on the tops. Muted palette: dark grey stone, moss green. Size reference: about 1.5 m wide, 0.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ dead_tree** — сухое узловатое дерево
```
A single game asset concept: a gnarled dead tree, a thick twisted trunk with a dark hollow, a few thick crooked branches without leaves reaching up like claws, roots gripping the ground. Muted palette: grey-brown and ash grey bark, dark hollow, a bit of moss green. Size reference: about 4 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ oak_old** — старый дуб (ассет-герой, место силы)
```
A single game asset concept: an ancient oak tree with a massive gnarled trunk and thick spreading roots, a wide rounded canopy made of a few big soft cloud-like foliage clumps, a hollow in the trunk, moss on one side. Muted palette: umber bark, deep olive and sage green foliage, moss green. Size reference: about 7 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ forest_tree** — обычное дерево леса (2–3 варианта: дописать в начало «pine-like», «birch-like» или «linden-like»)
```
A single game asset concept: a stylized forest tree, a straight thick trunk, a tall canopy made of three or four big soft rounded foliage clumps stacked on each other, no individual leaves. Muted palette: grey-brown bark, deep olive and dark teal-green foliage. Size reference: about 6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ bush** — куст (укрытие)
```
A single game asset concept: a dense round bush made of a few big soft foliage clumps, a few small dark berries, no individual leaves. Muted palette: sage and olive green, darker teal in the shadows, a few deep red berries. Size reference: about 1.1 m tall, 1.5 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ mushrooms** — грибы группой (ресурс)
```
A single game asset concept: a cluster of five plump forest mushrooms of different sizes growing together, big rounded caps with a few pale spots, thick stems. Muted palette: warm rust-brown and muted red caps, cream stems and spots. Size reference: the tallest about 0.3 m. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**stump_broken** — второй пень, высокий, сломанный
```
A single game asset concept: a tall broken tree stump with a jagged splintered top, deep bark grooves, thick roots spreading at the base, a shelf fungus on the side, moss patches. Muted palette: umber and grey-brown bark, pale broken wood, moss green, cream fungus. Size reference: about 1.4 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**root_arch** — арка из корней (проход)
```
A single game asset concept: a natural arch formed by thick twisted tree roots arching over a passage, big gnarled roots braided together, moss hanging in thick clumps. Muted palette: dark umber roots, moss green. Size reference: about 2.5 m tall, 3 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**forest_shrine** — лесное святилище (подношения духу)
```
A single game asset concept: a small wooden forest shrine on a thick post, a tiny steep shingle roof, a carved spirit face, offerings in front: a bowl of berries, a candle stub and a bundle of herbs, moss on the roof. Muted palette: weathered grey-brown wood, moss green, warm candle yellow, deep red berries. Size reference: about 1.3 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**brushwood** — куча хвороста (маскировка)
```
A single game asset concept: a low pile of thick dry branches and sticks heaped together, chunky branches only, a few dry leaves on top. Muted palette: grey-brown wood, dry ochre leaves. Size reference: about 1.4 m wide, 0.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

### Что лучше не через генерацию 3D

- **Сам дом, стены, крыша, грядки, тропинки, мостки** — большие плоские и модульные вещи: генератор даёт кривые стены и неровные крыши, а дому нужны точные размеры под коллайдер, двери и срез крыши. Их делаю в Blender скриптом (как кит руин), текстуры — 2D-генерацией.
- **Трава, папоротники, цветы, листва крупным планом** — тонкие листья генератор лепит в комки; дешевле и красивее карточки с рисованной листвой (2D-промпты — по запросу).
- Деревья выше даны «облаками листвы» — это проверка: если кроны выйдут комками, переходим на ствол из генератора + крону карточками.


### Автоматизация генерации картинок (проверено 2026-11-24)

- **Веб-приложение Gemini и AI Studio**: пакетной отправки промптов нет; у бесплатного Gemini — дневной лимит картинок, Google его часто меняет.
- **Gemini API**: **картинки на бесплатном уровне недоступны** — по странице цен вывод изображений платный у всех моделей Nano Banana (`gemini-nano-banana-2.1` — ≈ $0,034 за картинку 1K; Imagen закрыт). Нужен ключ AI Studio с подключённой оплатой. 40 пропсов ≈ $1,4. Пакетный режим API (−50 %, до 24 ч) на 40 картинках экономит копейки — не нужен. Все картинки с невидимым водяным знаком SynthID.
- **ComfyUI**: официальные узлы Google (Partner Nodes) работают **только за кредиты Comfy**, свой ключ Google туда не подключить. Есть самодельные узлы со своим ключом (например `comfy_nanobanana`) — небольшие проекты без гарантий поддержки, перед установкой смотреть, жив ли репозиторий.
- **Простейший путь:** короткий Python-скрипт: читает промпты из этого файла (блоки с именами `well`, `barrel`…), по одному запросу на промпт, сохраняет `<имя>.png` в папку, откуда ComfyUI берёт картинки для Hunyuan3D; пауза между запросами — под лимит в минуту. Ключ — только в переменной окружения `GEMINI_API_KEY` на машине автора.
- **Бесплатная альтернатива:** генерировать картинки в самом ComfyUI локальной моделью (SDXL / Flux) с LoRA под стиль «Гуашь» — бесплатно и пакетно, но стиль нужно настроить и он будет слабее Gemini.
- Источники: aistudio.google.com/docs/pricing, …/rate-limits, …/batch-api, docs.comfy.org/tutorials/partner-nodes/overview. Названия моделей и цены меняются — сверять в AI Studio перед запуском.


## Природа: деревья, трава для террейна, земля (2026-11-24)

**Деревья — свои модели.** Генератор 3D держит ствол и крупные «облака» кроны, но не отдельные листья — поэтому кроны в промптах из 3–5 больших мягких комков (так и выглядит гуашь). Если крона выйдет комком без формы — ствол оставляем из генерации, крону собираю карточками.

**Трава — через детали террейна Unity**, не моделями: террейн рисует тысячи пучков одной текстурой-карточкой с колыханием от ветра, это в разы дешевле отдельных моделей. Поэтому для травы — **2D-картинки пучков** (вид сбоку, на белом; фон Claude вырежет в прозрачность), для земли — **бесшовные текстуры** (слои террейна). Цвета травы естественные: оттенки по месту террейн подмешивает сам (здоровая / сухая трава).

Порядок генерации: ★ деревья → камни и коряги → трава-карточки → земля. Имена файлов — как в заголовках.

### Деревья (3D)

**★ tree_pine** — сосна (бор)
```
A single game asset concept: a stylized tall pine tree, a straight thick reddish-brown trunk, a narrow pointed canopy made of four stacked layers of big soft dark green foliage clumps, no individual needles. Muted palette: rusty brown bark, deep teal and dark olive green. Size reference: about 8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ tree_birch** — берёза (опушка)
```
A single game asset concept: a stylized birch tree, a slightly leaning white trunk with dark patches and stripes, an airy rounded canopy made of four big soft light green foliage clumps, no individual leaves. Muted palette: chalk white and charcoal bark, sage and yellow-green foliage. Size reference: about 6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ tree_linden** — липа / лиственное (основа леса)
```
A single game asset concept: a stylized broadleaf forest tree, a thick slightly twisted grey-brown trunk splitting into two main limbs, a wide round canopy made of five big soft cloud-like foliage clumps, no individual leaves. Muted palette: grey-brown bark, deep olive and moss green foliage. Size reference: about 7 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ tree_young** — молодое деревце (подлесок, опушка)
```
A single game asset concept: a stylized young sapling tree, a thin but sturdy straight trunk, a small round canopy of two soft foliage clumps. Muted palette: grey-brown bark, fresh sage green foliage. Size reference: about 2.5 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ oak_old** — старый дуб — ориентир Z1 (ленты и обереги)
```
A single game asset concept: an ancient oak tree on a small mossy rise, a massive gnarled trunk with thick spreading roots, a wide rounded canopy made of a few big soft cloud-like foliage clumps, a hollow in the trunk, a few faded cloth ribbons and small charms tied to the lowest branch. Muted palette: umber bark, deep olive and sage green foliage, faded red and ochre ribbons. Size reference: about 8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ dead_tree** — сухое дерево (с вороньим гнездом — примета)
```
A single game asset concept: a gnarled dead tree, a thick twisted trunk with a dark hollow, a few thick crooked bare branches reaching up like claws, a round crow nest of thick twigs in the fork. Muted palette: ash grey and grey-brown bark, dark nest. Size reference: about 5 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ bush** — куст (укрытие)
```
A single game asset concept: a dense round bush made of a few big soft foliage clumps, a few small dark berries, no individual leaves. Muted palette: sage and olive green, darker teal in the shadows, deep red berries. Size reference: about 1.1 m tall, 1.5 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**bush_hazel** — куст орешника (высокий, опушка)
```
A single game asset concept: a tall loose hazel shrub, several thick stems growing from one base, three big soft foliage clumps at the top. Muted palette: grey-brown stems, olive and yellow-green foliage. Size reference: about 2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

Камни, коряги, грибы, пень, хворост, арка из корней, святилище — промпты выше, раздел «Лес» (`boulder_round`, `rock_tall`, `rock_cluster`, `fallen_log`, `stump_broken`, `mushrooms`, `brushwood`, `root_arch`, `forest_shrine`).

### Трава и цветы — карточки для деталей террейна (2D)

**★ grass_short** — короткая луговая трава
```
A single tuft of short meadow grass: about twenty soft blades fanning up from a narrow base at the bottom edge, rounded painterly blade tips, slightly uneven heights. Muted palette: sage green with yellow-green tips and darker green at the base. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

**★ grass_tall** — высокая трава (опушка, укрытие)
```
A single tuft of tall wild grass with a few seed heads: long soft blades fanning up from a narrow base at the bottom edge, some blades bending to the side. Muted palette: olive green, dry straw yellow tips. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

**★ grass_dry** — сухая трава (глубже в лес, к туману)
```
A single tuft of dry withered grass: thin blades fanning up from a narrow base at the bottom edge, some broken and drooping. Muted palette: straw yellow, pale ochre and grey-brown. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

**★ flowers_meadow** — луговые цветы (белые и жёлтые)
```
A single small cluster of wildflowers: a few stems from one base at the bottom edge with small white daisy-like and yellow flowers on top, a few leaves at the base. Muted palette: sage green stems, cream white and soft yellow petals. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

**flowers_purple** — лиловые цветы (цвет сумерек)
```
A single small cluster of wildflowers: a few stems from one base at the bottom edge with small bell-shaped lavender and purple flowers. Muted palette: sage green stems, dusty lavender and violet petals. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

**★ fern** — папоротник (под деревьями)
```
A single fern plant: six to eight arching fronds spreading up and out from one base at the bottom edge, fronds as soft painted shapes with simple leaflet edges. Muted palette: deep green and teal-green, lighter tips. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

**clover_patch** — клевер и мелкая зелень (низкое покрытие)
```
A single low patch of clover and small leafy ground plants spreading from the bottom edge, a few tiny pink-white clover flowers. Muted palette: deep green, sage, soft pink. Hand-painted gouache game sprite, soft dark ink outlines, flat side view at eye level with no perspective, isolated on a plain pure white background, no shadow, no ground line, no text, only one element, it fills most of the frame width.
```

### Земля — слои террейна (бесшовные текстуры)

**★ ground_grass** — луг
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, flat even lighting, no shadows, no highlights, no objects sticking out, square, edges must tile seamlessly. Short meadow grass seen from above, soft painterly strokes, small clover patches and a few tiny flowers. Muted palette: sage and olive green with yellow-green highlights.
```

**★ ground_moss** — мох (лес, у камней)
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, flat even lighting, no shadows, no highlights, no objects sticking out, square, edges must tile seamlessly. Thick forest moss seen from above, soft cushiony clumps, a few small twigs. Muted palette: deep moss green, teal-green shadows, a little yellow-green.
```

**★ ground_leaves** — лесная подстилка (под кронами)
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, flat even lighting, no shadows, no highlights, no objects sticking out, square, edges must tile seamlessly. Forest floor of fallen leaves and needles seen from above, a few small twigs, brush strokes. Muted palette: umber, rust, ochre and dark brown, a little moss green.
```

**★ ground_path** — тропа (утоптанная, светлее земли)
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, flat even lighting, no shadows, no highlights, no objects sticking out, square, edges must tile seamlessly. Packed dirt footpath seen from above, a few small embedded pebbles, worn smooth. Muted palette: warm light ochre and beige-brown, slightly lighter than forest soil.
```

**ground_mud** — грязь у воды
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, flat even lighting, no shadows, no highlights, no objects sticking out, square, edges must tile seamlessly. Wet dark mud at a stream bank seen from above, flat painted puddle shapes, small reed stubs. Muted palette: dark umber, grey-brown, a little green.
```

**ground_rock** — каменистая земля (склоны, овраг)
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, flat even lighting, no shadows, no highlights, no objects sticking out, square, edges must tile seamlessly. Rocky soil with flat stones and gravel seen from above, moss in the cracks. Muted palette: slate grey, warm grey, moss green.
```


## Дом: пролог и места сестёр (2026-11-25)

По пересчёту среза: дом открыт целиком, 12 мест сестёр стоят пустыми с начала. **Мебель под тканью отклонена автором (2026-11-26): читается как тела под простынями — `covered_*` не моделировать.** **«Пусто и заброшено» — не промптом** (паутина и пыль у генератора 3D превращаются в «суп»), а мебелью под тканью (одна модель на много мест), приглушённым светом и 2D-декалями; предметы генерируются целыми. Живое состояние в срезе нужно двум: Рябина (огонь — эффект) и Земляника (ящик рассады).
Уже есть в игре: котёл, лавка, корзина, бочка, ящик. Промпты выше, тоже для дома: `table` (стол с дневником), `bed`, `stool`, `chest`, `shelf_jars`, `candles`, `clay_pots`, `bee_skep` (улей — пролог).

### Пролог и общая мебель

**★ spinning_wheel** — старая прялка (пролог P2, мансарда)
```
A single game asset concept: an old wooden spinning wheel with a big chunky wheel, thick spokes and a sturdy three-legged base, a hank of pale wool thread wound on it, a thick grey cloth draped over one side. Muted palette: weathered grey-brown wood, cream wool, dusty grey cloth. Size reference: about 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ grimoire_casket** — сундучок-тайник гримуара (P4)
```
A single game asset concept: a small sturdy wooden casket bound with dark iron bands, a heavy round iron lock with a carved moon symbol, a faint pale glowing rune on the lid. Muted palette: dark brown wood, dark iron, faint cold blue glow. Size reference: about 0.5 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ grimoire** — гримуар (предмет в руках и в мире)
```
A single game asset concept: a thick old leather-bound spellbook lying closed, a chunky metal clasp, a carved tree-of-roots emblem on the cover, a few thick bookmark ribbons. Muted palette: deep umber leather, dull brass, faded red and green ribbons. Size reference: about 0.35 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ medallion** — медальон рода
```
A single game asset concept: a round old pendant medallion with a thick rim, a carved twelve-petal flower with a small amber stone in the centre, lying flat with a short thick chain loop. Muted palette: dull aged silver, warm amber stone. Size reference: about 8 cm wide, shown big in the frame. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ candle_single** — одна свеча в подсвечнике (первая свеча, P3)
```
A single game asset concept: a single thick beeswax candle in a chunky clay candle holder with a round handle, thick wax drips, unlit. Muted palette: warm honey wax, terracotta holder. Size reference: about 0.25 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ covered_chair** — стул под пыльной тканью (дом пуст)
```
A single game asset concept: a chair completely covered by a big dusty cloth sheet hanging in soft heavy folds down to the floor, the chair shape readable under the cloth. Muted palette: dusty grey-beige cloth, soft blue-grey shadows. Size reference: about 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ covered_wardrobe** — шкаф под пыльной тканью
```
A single game asset concept: a tall wardrobe completely covered by a big dusty cloth sheet hanging in soft heavy folds, the boxy shape readable under the cloth. Muted palette: dusty grey-beige cloth, soft blue-grey shadows. Size reference: about 2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ covered_table** — стол под пыльной тканью
```
A single game asset concept: a table completely covered by a big dusty cloth sheet hanging in soft heavy folds to the floor, a few small lumpy objects under the cloth on top. Muted palette: dusty grey-beige cloth, soft blue-grey shadows. Size reference: about 1.4 m long, 0.8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**wardrobe** — шкаф (без ткани)
```
A single game asset concept: an old tall wooden wardrobe with two doors, simple carved floral corners, thick cornice on top, chunky feet. Muted palette: warm brown wood, faded ochre carving. Size reference: about 2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**books_stack** — стопка книг (мелочь гроздьями)
```
A single game asset concept: a leaning stack of six thick old books of different sizes, worn leather covers, one open book on top. Muted palette: umber, dusty red, faded green covers, cream pages. Size reference: about 0.4 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**jars_cluster** — банки гроздью
```
A single game asset concept: a tight cluster of five chunky glass jars of different sizes with cork lids, dried herbs and berries inside, one jar tied with cloth. Muted palette: dusty green and amber glass, cream cloth, dark berries. Size reference: the tallest about 0.35 m. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

### Места сестёр (по WITCHES.md)

**★ fireplace_cold** — 1 Рябина — камин остывший (огонь — эффект, отдельно)
```
A single game asset concept: a stone fireplace with a wide arched opening, cold grey ashes and a few charred logs inside, no fire, a thick wooden mantel shelf with candle stubs, soot stains above the opening. Muted palette: warm grey stone, soot black, brown wood, cream wax. Size reference: about 1.6 m tall, 1.6 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ candlestick** — 1 Рябина — подсвечник напольный
```
A single game asset concept: a tall standing iron candlestick on three chunky curled feet with a thick candle on top, unlit, thick wax drips. Muted palette: dark iron, cream wax. Size reference: about 1.3 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ seedling_box_empty** — 2 Земляника — ящик рассады пустой
```
A single game asset concept: a long wooden window planter box filled with dry cracked soil and a few withered brown sprout stalks. Muted palette: grey-brown wood, dry umber soil, dead brown stalks. Size reference: about 0.8 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**★ seedling_box_alive** — 2 Земляника — ящик рассады живой
```
A single game asset concept: a long wooden window planter box overflowing with healthy seedlings, big soft leafy clumps, a few tiny flowers, dark moist soil. Muted palette: brown wood, fresh sage and spring green, a touch of white flowers. Size reference: about 0.8 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**washstand** — 3 Купава — рукомойник с кувшином
```
A single game asset concept: a rustic wooden washstand with a round clay basin set in the top and a big clay water jug beside it, a folded linen towel hanging on the side. Muted palette: brown wood, blue-grey glazed clay, cream linen. Size reference: about 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**herb_drying_rack** — 4 Ветреница — рама-сушилка трав
```
A single game asset concept: a freestanding wooden drying rack frame with two thick crossbars, many thick bundles of dried herbs hanging upside down tied with string. Muted palette: grey-brown wood, dry sage green, straw and dusty lavender bundles. Size reference: about 1.5 m tall, 1.2 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**workbench** — 5 Чемерица — верстак с инструментами
```
A single game asset concept: a heavy wooden workbench with thick legs and a chunky vise, a few big hand tools on top: a mallet, a hand plane, a saw, wood shavings. Muted palette: warm brown wood, dark iron, pale shavings. Size reference: about 1.6 m long, 0.9 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**mirror_covered** — 6 Белена — зеркало обличий под тканью
```
A single game asset concept: a tall standing mirror in a heavy carved wooden frame shaped like twisting animals, mostly covered by a dark velvet cloth, only the top of the frame and a sliver of glass visible. Muted palette: dark brown wood, deep plum cloth, cold silver glass. Size reference: about 1.9 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**kitchen_stove** — 7 Душица — печь-плита на кухне
```
A single game asset concept: a squat whitewashed clay kitchen stove with a flat iron cooking top, a small arched firebox door, a big pot on top, a shelf with ladles above. Muted palette: cream whitewash, soot black, dark iron, copper pot. Size reference: about 1.2 m tall, 1.4 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**kitchen_table** — 7 Душица — кухонный стол
```
A single game asset concept: a long sturdy kitchen table with a scrubbed thick plank top, a wooden cutting board with a knife, a bunch of onions and a clay bowl on top. Muted palette: pale worn wood, golden onion skins, terracotta bowl. Size reference: about 1.8 m long, 0.85 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**armchair** — 8 Фиалка — кресло у окна
```
A single game asset concept: a deep cozy old armchair with a high back and rounded arms, faded violet upholstery, a knitted blanket folded over one arm, chunky wooden feet. Muted palette: dusty violet, warm brown wood, cream blanket. Size reference: about 1.1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**bookcase** — 8 Фиалка — книжный шкаф
```
A single game asset concept: a tall wooden bookcase with four thick shelves packed with chunky old books leaning in groups, a candle and a small skull-shaped jar on one shelf. Muted palette: brown wood, umber, dusty red and green book spines. Size reference: about 2 m tall, 1.2 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**memory_altar** — 9 Калина — алтарь памяти в погребе
```
A single game asset concept: a low stone altar block with a thick slab top, twelve small niches carved in the front with candle stubs, dried rowan berries and a black feather on top, ash-grey cloth runner. Muted palette: dark grey stone, cream wax, deep red berries, black feather. Size reference: about 1 m tall, 1.3 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**cot_bed** — 10 Медуница — койка лечебницы
```
A single game asset concept: a narrow simple wooden cot with a thin straw mattress, a folded grey blanket and a round pillow, a small bundle of bandages at the foot. Muted palette: light worn wood, grey and cream linen. Size reference: about 1.9 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**herb_table** — 10 Медуница — стол с травами
```
A single game asset concept: a small wooden table covered with healing supplies: a stone mortar with pestle, bundles of herbs, small clay bottles and rolled bandages. Muted palette: brown wood, grey stone, sage green herbs, cream bandages. Size reference: about 1 m long, 0.8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**bird_box** — 10 Медуница — коробка с раненой птицей
```
A single game asset concept: a small open wooden box lined with straw and a soft cloth, a little round bird with a bandaged wing sitting inside. Muted palette: brown wood, straw yellow, cream cloth, brown and grey bird. Size reference: about 0.35 m long. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**travel_bundle** — 11 Подорожница — узелок на палке
```
A single game asset concept: a cloth travel bundle tied in a knot hanging on a short thick walking stick leaning upright, a small tin cup tied to it. Muted palette: faded blue checkered cloth, grey-brown wood, dull tin. Size reference: about 1.2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**writing_desk** — 12 Омела — письменный стол
```
A single game asset concept: a sturdy old writing desk with thick legs and a slanted top, piles of papers and scrolls, a big inkwell with a quill, an open notebook, ink stains. Muted palette: dark brown wood, cream paper, black ink, faded red wax seal. Size reference: about 1.3 m long, 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, no thin or floating parts. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

### Плоское

**forest_map** — 11 Подорожница — карта леса на стену (2D, не модель)
```
Generate an image. A hand-drawn old map of a forest valley pinned to a wall board, top-down illustrated: a small house with a garden in the middle, forest areas drawn as clusters of round trees, a river, a ravine, a ruined stone circle, dotted paths between places, small painted symbols, no readable text. Hand-painted gouache on aged parchment, soft dark ink lines. Muted palette: parchment beige, sage green, umber, faded blue river. Flat front view, the whole map in frame, plain pure white background around it.
```


## Туман и материалы дома (2026-11-25)

**Туман.** Шейдер клочка (`FogParticle3D`) берёт у текстуры **только прозрачность**, цвет — от оттенка тумана дня/ночи. Поэтому генерируем **белое на чёрном**: Claude переводит яркость в альфу. Четыре формы в одной картинке → атлас 2×2, каждый клочок берёт случайную — туман не повторяется.

**★ fog_wisps** — клочья тумана — 4 формы (атлас 2×2 для частиц)
```
Four separate soft drifting wisps of fog arranged in a 2x2 grid, each wisp fully inside its own quarter with plenty of empty black space around it, irregular cloud-like shapes, painted in white and pale grey gouache with a few visible soft brush strokes, soft feathered edges, denser in the middle and fading out, pure black background, no other objects, no text, square image.
```

**fog_ribbons** — низкие полосы тумана — 4 вытянутые формы (стелется по земле)
```
Four separate long low ribbons of ground mist arranged one above another, each stretched horizontally with empty black space between them, wavy soft shapes, painted in white and pale grey gouache with a few visible soft brush strokes, soft feathered edges, denser in the middle and fading out, pure black background, no other objects, no text, square image.
```

**fog_mist_tile** — бесшовный туман сверху (слой у земли, прокрутка)
```
Seamless tileable texture: drifting fog and mist seen from directly above, white and pale grey wisps of varying density with dark gaps between them, hand-painted gouache with soft brush strokes, no hard edges, pure black where there is no fog, square, edges must tile seamlessly.
```

**Дом — бесшовные материалы** для кита стен (скрипт Б): стены, пол, крыша, балки. Claude сшивает края (Gemini «бесшовное» не держит), в скобках — сколько метров стены на один повтор.

**★ wall_plaster** — стены внутри: побелка (тайл ~2 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Old whitewashed lime plaster wall, soft uneven surface, a few hairline cracks and small patches where grey stones show through, faint water stains near the bottom. Muted palette: warm off-white, pale grey, a little ochre.
```

**★ wall_planks** — стены внутри: вертикальные доски (~2 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Interior wall of wide vertical wooden planks with thin dark gaps, worn smooth, a few knots and nail heads. Muted palette: warm honey brown and umber.
```

**wallpaper_faded** — стены комнат: выцветшие обои (~1,5 м) — дом рода, не изба
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Old faded wallpaper with a simple repeating pattern of small leafy sprigs and crescent moons, slightly stained and worn. Muted palette: dusty sage green background, faded cream and ochre pattern.
```

**★ wall_boards_ext** — стены снаружи: горизонтальная обшивка (~2 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Exterior wall of weathered horizontal overlapping wooden clapboards, silvered grey wood with darker seams, a few small moss spots. Muted palette: silver grey-brown wood, dark umber seams, a little moss green.
```

**★ wall_stone** — цоколь, погреб, печь: бутовый камень (~2 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Wall of rough rounded fieldstones of different sizes set in pale mortar, moss in a few joints. Muted palette: cool grey and warm grey stones, pale mortar, moss green.
```

**★ floor_planks** — пол: широкие половицы (~2 м)
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no objects, square, edges must tile seamlessly. Wooden floor of long wide worn floorboards running in one direction, staggered joints, a few knots and scuffs. Muted palette: warm medium brown, darker umber gaps.
```

**floor_flagstone** — пол кухни, сеней, погреба: плиты (~2 м)
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no objects, square, edges must tile seamlessly. Floor of large flat irregular flagstones with narrow dark joints, worn smooth. Muted palette: warm grey and slate grey stones, dark joints.
```

**★ roof_shingles** — крыша: дранка с мхом (~2 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Roof covered with rows of overlapping rounded wooden shingles, weathered and slightly uneven, patches of thick green moss. Muted palette: grey-brown wood, dark umber shadows between rows, moss green.
```

**★ wood_beam** — балки, столбы, рамы окон: тёмное дерево (~1 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Dark aged wood grain of a thick timber beam, long straight grain running horizontally, a few deep cracks and knots. Muted palette: dark umber and warm brown.
```


## Арт дома: снаружи и изнутри (2026-11-26)

Цель — визуальная цель для левел-дизайнерской версии дома и сборки. Снаружи — 4 направления силуэта (дом не должен быть «сараем»: ломаем коробку башенкой, пристройками, нависающим этажом, кривизной); внутри — разрез как в игре (крыша и передние стены сняты). Ограничения левел-дизайна в промптах: 2 этажа + чердак, широкий прямоугольник, вход посередине фасада под крыльцом, окна на фасаде и левой стене.

**house_ext_terem** — Терем ведьмы: резной дом с башенкой
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the whole building in frame with a bit of yard around it, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A large old ancestral witch manor, two storeys plus a steep attic, wide rectangular footprint, the main door in the middle of the front facade under a carved porch, many windows on the front and left facades. Style of a carved Russian wooden terem: dark log and plank walls, a small octagonal corner turret with a tall pointed shingle roof and a crow weathervane, a covered gallery balcony under the main gable, richly carved window frames (nalichniki), carved barge boards and a hanging carved towel board under the roof peak, all trim painted faded teal with ochre suns and rosettes, a mossy shingle roof with two dormer windows, two crooked stone chimneys with smoke. Witchy details everywhere: bundles of herbs and garlic under the eaves, glass bottles hanging from a tree, lanterns with candles, potted plants on window sills, a big black cauldron on a fire pit in the yard, a broom by the door, a black cat on the porch rail. Around it: a vegetable garden, a stone well, a ring of old standing stones for rituals, a low wattle fence with a gate and a path leading into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in some windows. Cozy, lived-in and magical, not cute, not a plain barn. No text, no UI, 16:9.
```

**house_ext_grown** — Разросшийся дом рода: пристройки, теплица, дерево
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the whole building in frame with a bit of yard around it, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A large old ancestral witch manor, two storeys plus a steep attic, wide rectangular footprint, the main door in the middle of the front facade under a carved porch, many windows on the front and left facades. The manor grew over generations: a two-storey timber main house with mossy steep roof, a lower stone kitchen wing on one side with a huge leaning chimney, a crooked glass greenhouse lean-to full of plants on the other side, a small round tower room added on top of one corner, roofs of different heights and angles, dormer windows, a giant old oak growing right against the house with roots wrapping the stone foundation and branches over the roof. Witchy clutter: drying herbs on lines, jars and bottles on window sills, wind chimes of bones and crystals, a cauldron steaming by the kitchen door, stacked firewood, baskets of mushrooms. Around it: a vegetable garden, a stone well, a ring of old standing stones for rituals, a low wattle fence with a gate and a path leading into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in some windows. Cozy, lived-in and magical, not cute, not a plain barn. No text, no UI, 16:9.
```

**house_ext_stone_timber** — Каменный низ, деревянный верх, эркер
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the whole building in frame with a bit of yard around it, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A large old ancestral witch manor, two storeys plus a steep attic, wide rectangular footprint, the main door in the middle of the front facade under a carved porch, many windows on the front and left facades. A mossy fieldstone ground floor and a dark timber upper floor that overhangs the ground floor, a steep crooked roof with three pointed dormers and a slightly twisted spire, a round bay window (oriel) bulging from the upper floor corner, deep-set small-paned windows with carved shutters painted faded teal, ivy and flowering vines climbing the stones, a stone chimney with a smoking clay pot. Witchy details: a bottle tree, hanging lanterns, herb bundles, a raven on the roof, a cauldron on tripod legs in the garden, protective symbols carved over the door. Around it: a vegetable garden, a stone well, a ring of old standing stones for rituals, a low wattle fence with a gate and a path leading into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in some windows. Cozy, lived-in and magical, not cute, not a plain barn. No text, no UI, 16:9.
```

**house_ext_crooked** — Кривой сказочный дом: покосившиеся крыши и трубы
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the whole building in frame with a bit of yard around it, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A large old ancestral witch manor, two storeys plus a steep attic, wide rectangular footprint, the main door in the middle of the front facade under a carved porch, many windows on the front and left facades. A fairy-tale crooked witch house: walls slightly leaning, a very steep roof that sags and twists, overlapping roof layers of mossy shingles, three crooked chimneys of different heights each puffing coloured smoke, mismatched windows of different sizes and shapes (round, pointed, square), a tiny balcony with a telescope, wooden stairs on the outside to the attic door, carved trim painted teal and ochre. Witchy clutter: hanging herbs, jars, candles in windows, a big bubbling cauldron by the porch, pumpkins and mushrooms, a scarecrow wearing a witch hat. Around it: a vegetable garden, a stone well, a ring of old standing stones for rituals, a low wattle fence with a gate and a path leading into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in some windows. Cozy, lived-in and magical, not cute, not a plain barn. No text, no UI, 16:9.
```

**house_int_floor1** — 1-й этаж в разрезе: сени, горница, кухня, мастерская
```
Isometric video game screenshot of a cutaway interior like a dollhouse: the roof and the two front walls removed, high three-quarter top-down camera at about 50 degrees, walls cut at waist height on the near sides, rooms clearly separated by walls with open doorways, readable floor space to walk on. hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. Ground floor of an ancestral witch manor: an entrance hall with a big hand-drawn forest map on the wall and a wooden staircase going up; a great room with a stone fireplace burning and a wall of twelve old framed portraits of witch ancestors; a kitchen with a huge black cauldron bubbling green over a hearth, herb bundles hanging from ceiling beams, shelves crowded with jars and bottles; a workshop with a workbench and tools; plank floors, whitewashed walls with wooden wainscot, small rugs, candles everywhere, cobwebs in corners, a black cat, piles of books. Lots of small props along the walls, open walkable space in the middle of each room. Warm amber candle and fire light, cool teal moonlight from windows. Cozy, magical, lived-in. No text, no UI, 16:9.
```

**house_int_kitchen** — Кухня с котлом (крупно)
```
Isometric video game screenshot of a cutaway interior like a dollhouse: the roof and the two front walls removed, high three-quarter top-down camera at about 50 degrees, walls cut at waist height on the near sides, rooms clearly separated by walls with open doorways, readable floor space to walk on. hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A witch's kitchen room: a huge black iron cauldron bubbling with glowing green potion over a stone hearth, a whitewashed clay stove, bundles of herbs, garlic and dried mushrooms hanging from wooden beams, shelves crowded with jars of strange ingredients, a long table with a mortar and pestle, chopped roots, open spell book and candles, baskets of apples and mushrooms on the floor, copper pots, a broom in the corner, a cat sleeping by the warm hearth. Lots of small props along the walls, open floor in the middle. Warm firelight, steam. No text, no UI, 16:9.
```

**house_int_floor2** — 2-й этаж в разрезе: библиотека, кабинет, светлица
```
Isometric video game screenshot of a cutaway interior like a dollhouse: the roof and the two front walls removed, high three-quarter top-down camera at about 50 degrees, walls cut at waist height on the near sides, rooms clearly separated by walls with open doorways, readable floor space to walk on. hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. Upper floor of an ancestral witch manor: a library with tall crowded bookshelves and a deep violet armchair by the window with a knitted blanket; a study with a big writing desk covered in papers, scrolls, an inkwell and a ritual circle drawn on the floor; a bright healing room with herbs drying on racks, a narrow bed, and a small bird with a bandaged wing in a wooden box; faded wallpaper with leaf patterns, wooden wainscot, rugs, candles, plants, a staircase landing in the middle. Lots of small props along the walls, open walkable floor. Soft moonlight and candle light. No text, no UI, 16:9.
```

**house_int_attic** — Чердак: сушильня трав, прялка, зеркало
```
Isometric video game screenshot of a cutaway interior like a dollhouse: the roof and the two front walls removed, high three-quarter top-down camera at about 50 degrees, walls cut at waist height on the near sides, rooms clearly separated by walls with open doorways, readable floor space to walk on. hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. The attic of a witch manor under a steep roof with exposed rafters (roof removed for the view): long ropes of drying herbs and flowers, an old spinning wheel draped with cloth, a tall mirror covered with a dark velvet cloth, old trunks and chests, stacked crates, a rocking chair, dusty sheets over forgotten furniture, small dormer windows with moonlight, cobwebs, a few candles. Lots of clutter along the low walls, open floor in the middle under the ridge. Mysterious and cozy. No text, no UI, 16:9.
```


## Маленький дом на одну ведьму (2026-11-26, решение автора)

Дом — на одну ведьму, 1–2 комнаты, возможно круглый, больше дерева. **Дом не растёт:** сёстры возвращаются **духами**, а не жильцами — с каждой в доме больше жизни (свет, огонь, призрак за своим делом, оживший станок), планировка остаётся той же.

**small_ext_round** — Круглый сруб с шатровой крышей
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the small house in the centre of the frame with its yard around it, the house takes about one third of the frame, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A small witch house for one witch, only one or two rooms, built almost entirely of wood: logs, carved planks, shingles, wooden pegs; a stone base only under the hearth. The house feels alive, as if it could grow new rooms. A round log house: walls of horizontal curved logs, a tall conical shingle roof with moss and a small lantern turret on top, a crooked stone chimney rising through the roof, a carved wooden porch with two posts and a little gable over the round door, small round and arched windows with carved frames painted faded teal, a wraparound wooden deck with herb pots, bundles of herbs and garlic under the eaves, a big cauldron on a fire pit by the door, a broom, a black cat. Around it: a small vegetable garden, a well, a few old standing stones, a low wattle fence with a gate and a path into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in the windows. Cozy, magical, folk-tale, not cute. No text, no UI, 16:9.
```

**small_ext_izba** — Изба на одну ведьму: комната и полати
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the small house in the centre of the frame with its yard around it, the house takes about one third of the frame, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A small witch house for one witch, only one or two rooms, built almost entirely of wood: logs, carved planks, shingles, wooden pegs; a stone base only under the hearth. The house feels alive, as if it could grow new rooms. A small log izba: one main room and a tiny sleeping loft under a very steep shingle roof with moss, a carved gable with barge boards and a sun rosette, richly carved window frames painted faded teal and ochre, a big carved porch with steps, a fat clay-and-stone oven chimney, a small lean-to woodshed on the side, herbs drying on a line, jars on window sills, a cauldron on a tripod in the yard, a crow on the roof ridge. Around it: a small vegetable garden, a well, a few old standing stones, a low wattle fence with a gate and a path into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in the windows. Cozy, magical, folk-tale, not cute. No text, no UI, 16:9.
```

**small_ext_tower** — Круглая башенка в два яруса
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the small house in the centre of the frame with its yard around it, the house takes about one third of the frame, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A small witch house for one witch, only one or two rooms, built almost entirely of wood: logs, carved planks, shingles, wooden pegs; a stone base only under the hearth. The house feels alive, as if it could grow new rooms. A narrow round wooden tower-house of two levels: a round log room below and a smaller round room above with a little balcony, a tall slightly crooked conical roof with a weathervane, wooden shingles with moss, an outside wooden stair spiralling up to the upper door, round windows with teal carved frames, a stone hearth chimney on one side, lanterns, wind chimes of bones and crystals, herbs and mushrooms drying, a cauldron by the door. Around it: a small vegetable garden, a well, a few old standing stones, a low wattle fence with a gate and a path into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in the windows. Cozy, magical, folk-tale, not cute. No text, no UI, 16:9.
```

**small_ext_stump** — Дом, вросший в огромный старый пень
```
Isometric video game screenshot, high three-quarter top-down camera at about 45 degrees looking from the south-west, the small house in the centre of the frame with its yard around it, the house takes about one third of the frame, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A small witch house for one witch, only one or two rooms, built almost entirely of wood: logs, carved planks, shingles, wooden pegs; a stone base only under the hearth. The house feels alive, as if it could grow new rooms. A round house built into a giant hollow tree stump: thick bark walls with carved wooden windows and a round wooden door, a conical shingle roof with moss growing from the stump top, huge roots spreading around and forming steps and a porch, a small wooden lean-to room added on one side as if it grew there, a crooked chimney, mushrooms on the bark, hanging lanterns, herb bundles, a cauldron in a root hollow by the door. Around it: a small vegetable garden, a well, a few old standing stones, a low wattle fence with a gate and a path into a forest of tall ancient trees fading into mist. Time: dusk, warm amber light in the windows. Cozy, magical, folk-tale, not cute. No text, no UI, 16:9.
```

**small_int_round** — Изнутри: круглая комната с очагом
```
Isometric video game screenshot of a cutaway interior like a dollhouse: the roof and the near walls removed, walls cut at waist height on the near sides with a thick dark cut edge, high three-quarter top-down camera at about 50 degrees, readable open floor to walk on. hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A single round wooden room of a witch's small house: log walls curving around, a stone hearth with a bubbling cauldron at the centre under a hanging chimney hood, a bed in an alcove with a patchwork quilt, curved shelves crowded with jars, books and candles, herbs and garlic hanging from radial roof beams, a small table with a spell book and a candle, a ladder up to a little loft, a rug, a black cat, a broom by the round door. Lots of small props along the curved walls, open floor around the hearth. Warm firelight. No text, no UI, 16:9.
```

**small_int_two** — Изнутри: две комнаты (горница и кухонька)
```
Isometric video game screenshot of a cutaway interior like a dollhouse: the roof and the near walls removed, walls cut at waist height on the near sides with a thick dark cut edge, high three-quarter top-down camera at about 50 degrees, readable open floor to walk on. hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights, misty teal forest atmosphere. A small wooden witch house of two rooms: a main room with a bed under the window, a big clay stove, a table with a spell book, shelves of jars and books, a wall of small framed portraits of ancestor witches; and a tiny kitchen nook with a bubbling cauldron, herbs hanging from beams and baskets of mushrooms; plank floor and log walls, rugs, candles, a ladder to the loft, a black cat. Lots of small props along the walls, open floor in the middle. Warm firelight and cool moonlight. No text, no UI, 16:9.
```

**small_alive** — Та же комната: дом спит → дом ожил (духи сестёр)
```
Concept sheet for a video game, hand-painted stylized 3D game art, visible gouache brush strokes on textures, soft dark ink outlines, bold graphic shapes and strong silhouettes, warm wood palette of honey, umber and weathered silver-grey timber with moss green, coloured shadows (violet and teal) with warm amber highlights. Two views side by side of the same small round wooden witch room as a dollhouse cutaway from the same high isometric camera, same layout and furniture in both: left — the house asleep: cold hearth, dust and cobwebs, sheets over furniture, dark windows, cold blue moonlight, a single candle; right — the house alive: fire in the hearth and a bubbling cauldron, candles everywhere, herbs fresh, and four translucent glowing ghost witches of the family doing chores (one stirs the cauldron, one waters seedlings on the window sill, one reads in a chair, one tends the fire), warm amber light. No text, no UI, 16:9.
```


## Дом в пне — материалы (2026-11-26)

Под `HOUSE_STUMP_BRIEF.md`: больше дерева, тёплая гамма как на арте `small_ext_stump` / `stump_int_round_v2`. Камень, балки, резьба — уже есть (`wall_stone`, `wood_beam`, `M_trim_*`).

**bark_stump** — кора пня (стены снаружи, корни; тайл ~2 м)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Bark of a giant ancient tree trunk: thick deep vertical grooves and ridges, big plates of bark, a few small lichen spots. Muted palette: warm umber, dark brown, grey-brown ridges, a little moss green.
```

**bark_moss** — кора у земли с мхом (низ пня, корни)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Bark of a giant ancient tree near the ground covered with thick patches of soft green moss and a few tiny mushrooms, deep vertical grooves. Muted palette: dark brown bark, moss green, ochre.
```

**end_grain** — срез пня — годичные кольца (не тайл; обломанный край, торцы)
```
A single square game texture: the flat cut top of a huge tree stump seen straight from above, concentric growth rings, a few radial cracks, a darker ring of bark around the edge, pale honey and amber wood, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, the circle fills the whole square frame, no objects, no background.
```

**wall_logs_warm** — стены внутри — брёвна (обшивка пня изнутри)
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Interior wall of horizontal rounded logs stacked on top of each other, warm honey and amber wood with darker gaps between logs, a few knots, smooth worn surface.
```

**wall_board_batten** — пристройка снаружи — вертикальная доска с нащельником
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Exterior wall of wide vertical weathered planks with narrow battens over the seams, warm honey-brown wood with silver-grey weathering, a few nail heads.
```

**roof_shingles_warm** — крыша — тёплая дранка
```
Seamless tileable texture for a stylized 3D game, flat front orthographic view of the surface, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no perspective, no objects in front, square, edges must tile seamlessly. Roof covered with rows of overlapping wooden shingles with slightly rounded ends, warm brown and honey wood, weathered, small patches of moss.
```

**floor_planks_warm** — пол, полати, крыльцо — тёплые половицы
```
Seamless tileable texture for a stylized 3D game, top-down orthographic view, hand-painted gouache with visible brush strokes, soft dark ink lines, flat even lighting, no shadows, no objects, square, edges must tile seamlessly. Wooden floor of long wide boards running in one direction, warm honey and amber wood, staggered joints, a few knots, worn and polished.
```


## Огонь, алтари, мороки, нить светлячка (2026-11-26)

Эффекты (огонь, нить, искры) — **на чёрном**: Claude переводит в атлас с прозрачностью (свет складывается — additive). Алтари — две версии на одной картинке (погасший / горит), для генерации 3D брать погасший. Мороки — лист: крупно + как читается с игровой камеры (по `SPIRITS.md`: бесплотные порождения тумана, боятся света).

**fx_fire_flames** — огонь: 16 языков пламени (атлас 4×4 для частиц алтаря и костра)
```
Sixteen separate stylized flames arranged in a 4 by 4 grid, each flame fully inside its own cell with empty black space around it, tall tongues of fire of slightly different shapes and sizes, white-yellow hot core, orange body, deep red tips, painted in hand-painted gouache with visible soft brush strokes, glowing, pure black background, no other objects, no text, square image.
```

**fx_candle_flames** — огонь свечи: 4 маленьких пламени (атлас 2×2)
```
Four separate small candle flames arranged in a 2 by 2 grid, each flame fully inside its own quarter with empty black space around it, soft teardrop shapes, white-yellow core, warm amber edge, a faint orange glow halo around each, painted in hand-painted gouache with visible soft brush strokes, glowing, pure black background, no other objects, no text, square image.
```

**fx_guide_thread** — нить светлячка — дорога домой (тайл по длине)
```
Seamless horizontally tileable texture strip: a single glowing magical thread of soft green-gold light running straight from the left edge to the right edge through the middle of the image, slightly wavy, with a soft glow around it and a few tiny sparkles along it, the left and right edges must connect seamlessly, painted in hand-painted gouache with visible soft brush strokes, glowing, pure black background, no other objects, no text, square image.
```

**fx_guide_motes** — искорки нити (атлас 4×4: светлячковые искры)
```
Sixteen separate tiny glowing firefly motes and sparkles arranged in a 4 by 4 grid, each inside its own cell with empty black space around it: round glowing dots, four-point stars, small soft blobs, in soft green-gold and pale yellow light, painted in hand-painted gouache with visible soft brush strokes, glowing, pure black background, no other objects, no text, square image.
```

**altar_stone_bowl** — алтарь: каменная чаша на ножке (без свечи и со свечой)
```
A single game asset concept shown twice side by side, the same object: a forest witch altar, a squat carved stone pillar with a wide shallow stone bowl on top, spiral runes, moss at the base, a few small offerings (pebbles, a feather, dried flowers); left - unlit, cold grey, empty candle holder in the bowl; right - a thick candle burning in the bowl with a warm glow on the stone. hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Size reference: about 1.1 m tall. Chunky readable silhouette. Three-quarter view from slightly above (about 30 degrees), plain pure white background, even soft lighting, no cast shadow, no ground, no text.
```

**altar_wood_shrine** — алтарь: деревянный столбик-божница с нишей для свечи
```
A single game asset concept shown twice side by side, the same object: a forest witch shrine made of a thick carved wooden post with a small pitched shingle roof, a niche for a candle under the roof, carved suns and protective signs painted faded teal and ochre, ribbons tied around the post, moss at the base; left - unlit, empty niche, dark; right - a candle burning in the niche with a warm glow. hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Size reference: about 1.6 m tall. Chunky readable silhouette. Three-quarter view from slightly above (about 30 degrees), plain pure white background, even soft lighting, no cast shadow, no ground, no text.
```

**altar_root_slab** — алтарь: плита между корнями старого дерева
```
A single game asset concept shown twice side by side, the same object: a forest witch altar, a flat old stone slab resting on twisted tree roots, a carved circle with twelve marks on the slab, a small clay candle cup in the centre, moss and tiny mushrooms; left - unlit and cold; right - the candle burning, warm light on the roots. hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Size reference: about 0.8 m tall, 1.4 m wide. Chunky readable silhouette. Three-quarter view from slightly above (about 30 degrees), plain pure white background, even soft lighting, no cast shadow, no ground, no text.
```

**moroki_anchutki** — морок: анчутки (мелкая стая, обучение)
```
Creature concept sheet for a cozy-dark witch video game, hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Left two thirds: the creature large, full body, clear silhouette, front three-quarter view, plain light grey background. Right third: the same creature small, seen from a high isometric game camera at night in a misty forest clearing next to a small witch with a candle for scale, to show how it reads in the game. No text, no UI, 16:9. The creature: Anchutki, small mischievous fog imps the size of a cat that come in swarms of five or six: bodies of dark swirling mist, bent twig-like horns, long thin arms, no legs (they float and hop), two glowing ember-orange eyes and a wide grin, wisps of fog trailing behind. Spooky but a bit funny, readable as a group of small glowing-eyed shapes.
```

**moroki_yrka** — морок: Ырка (ночной, выпивает ману)
```
Creature concept sheet for a cozy-dark witch video game, hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Left two thirds: the creature large, full body, clear silhouette, front three-quarter view, plain light grey background. Right third: the same creature small, seen from a high isometric game camera at night in a misty forest clearing next to a small witch with a candle for scale, to show how it reads in the game. No text, no UI, 16:9. The creature: Yrka, a tall gaunt night spirit made of pale mist, twice the height of the witch, long arms with very long thin fingers, a hollow chest with a cold teal glow inside, a narrow face with dark empty eyes and a faint glowing mouth, a ragged misty shroud dragging on the ground; it drinks the witch's magic, thin streams of light flowing from the air into its chest. Eerie and sad, not gory.
```

**moroki_likho** — морок: Лихо одноглазое (видит узким лучом)
```
Creature concept sheet for a cozy-dark witch video game, hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes and strong silhouettes, muted moss-green, umber and slate palette, coloured shadows (violet and teal) with warm amber highlights. Left two thirds: the creature large, full body, clear silhouette, front three-quarter view, plain light grey background. Right third: the same creature small, seen from a high isometric game camera at night in a misty forest clearing next to a small witch with a candle for scale, to show how it reads in the game. No text, no UI, 16:9. The creature: Likho the One-Eyed, a huge hunched spirit of dark fog and old rags, long dangling arms, a single large round glowing eye in the middle of its face that casts a narrow cone of cold white light on the ground in front of it, like a searchlight - everything outside the beam stays in darkness; it moves slowly and turns its head to sweep the beam. Menacing, folk-tale, not gory.
```


## Свечи и мебель для дома в пне (2026-11-27)

Под `HOUSE_STUMP_BRIEF.md`: тёплое дерево, округлые чуть кривые формы, часть мебели — по дуге стены. Свечи — по концепту: первая самодельная (воск улья + нить прялки), уровни по рецептам, потом фонарь. Без мебели под тканью.

**candle_first** — первая свеча (пролог): самодельная, в глиняном держателе — в руке героини
```
A single game asset concept: a rough handmade beeswax candle with a thick spun-thread wick, uneven drips, a bit of string tied around it, standing in a small clay candle holder with a round finger handle and a wide drip dish, lit with a small warm flame. Size reference: about 0.2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**candle_tiers** — уровни свечей (крафт, интерфейс): 4 вида в ряд
```
A single game asset concept: four different witch candles standing in a row from weakest to strongest, all the same height: 1) a plain lumpy yellow-white tallow candle; 2) a smooth golden beeswax candle wrapped in a ribbon; 3) a green herbal candle with pressed leaves and flowers in the wax; 4) a deep rowan-red witch candle with carved runes and a small glowing amber charm, the strongest flame. Each lit with a warm flame that is larger for stronger candles. Size reference: each about 0.25 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**lantern_hand** — ручной фонарь (поздний уровень)
```
A single game asset concept: an old hand lantern with a chunky dark iron frame and a ring handle on top, warm glowing glass panes, a thick candle inside, a small carved sun on the cap, a few herb sprigs tied to the handle. Size reference: about 0.35 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**candle_sconce** — настенный подсвечник (круглые стены дома)
```
A single game asset concept: a carved wooden wall sconce shaped like a curling branch with a small leaf-shaped back plate, holding a thick melted candle with long wax drips, lit with a warm flame. Size reference: about 0.4 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_fireplace** — камин у стены с котлом (Рябина)
```
A single game asset concept: a stone fireplace built against a curved wooden wall, rounded fieldstones, a wide arched opening with a black iron cauldron hanging on a hook over glowing embers, a thick wooden mantel shelf with candles and jars, a stone chimney going up. Size reference: about 2.2 m tall, 1.6 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_box_bed** — кровать в нише (героиня)
```
A single game asset concept: a cozy box bed built into a wooden alcove with a low roof-like canopy, a patchwork quilt in faded colors, two round pillows, a curtain tied to one side, a little shelf with a candle and a book inside the alcove. Size reference: about 2 m long, 1.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_loft_ladder** — лестница на полати с перилами
```
A single game asset concept: a short wooden loft ladder with thick crooked rails and round rungs, leaning on a small piece of loft railing made of carved branches, a hanging bundle of herbs. Size reference: about 2.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_curved_shelves** — полки по дуге стены
```
A single game asset concept: a wide shelving unit curved to fit a round wall, three thick wooden shelves crowded with jars of herbs, bottles, books, candles and a small skull, carved posts at the ends. Size reference: about 1.8 m tall, 2 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_spell_table** — столик с книгой заклинаний
```
A single game asset concept: a small round wooden table on a thick carved root-like leg, an open spell book, two melted candles, a quill and inkpot, a crystal and a few dried flowers on top. Size reference: about 0.8 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_root_stool** — табурет из корня
```
A single game asset concept: a stool made from a gnarled tree root, three twisted root legs, a round polished seat with growth rings, a little moss on the legs. Size reference: about 0.45 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_branch_armchair** — кресло из ветвей (Фиалка)
```
A single game asset concept: a deep armchair woven from curved branches and roots, a soft faded violet cushion and a knitted blanket over one arm, a small round back like a nest. Size reference: about 1.1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_chest** — сундук
```
A single game asset concept: a sturdy wooden chest with a rounded lid, dark iron bands and a big iron lock, carved suns and leaves painted faded teal and ochre, a folded cloth on top. Size reference: about 0.9 m long, 0.6 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_dresser** — буфет с посудой
```
A single game asset concept: a tall wooden kitchen dresser: open shelves on top with clay plates, cups and jars, two carved doors below, a crooked cornice, a bundle of garlic hanging from the side. Size reference: about 1.9 m tall, 1.2 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_potion_bench** — верстак зельевара с колбами
```
A single game asset concept: a heavy wooden workbench covered with alchemy glassware: a glass alembic over a small burner, round flasks with coloured potions, a mortar and pestle, scales, scattered herbs, a vise on one end. Size reference: about 1.6 m long, 0.9 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_cauldron_station** — котёл: станция зельевара в пристройке (2026-11-30, Gemini; `Concepts/Furniture/furn_cauldron_station.jpg`)
```
Generate an image. A single game asset concept: a witch's brewing station, the heart of a cozy potion-making corner: a big round-bellied black cast-iron cauldron on three stubby legs, standing on a low round hearth of stacked rounded fieldstones with glowing orange embers and two short split logs under its belly; a thick rolled rim with two heavy ring handles and a band of simple carved runes around the belly; inside, a glowing moss-green brew with a few large bubbles; a long wooden stirring paddle leaning out of the pot; behind it a sturdy crooked wrought-iron crane post rising from the hearth with a bent arm, bundles of dried herbs and a ladle hanging from the arm. Size reference: cauldron about 0.9 m wide, the whole station about 1.7 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts, no steam. Warm palette: honey, amber and umber wood, dark iron with warm rust, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_barrel_washstand** — рукомойник-бочка (Купава)
```
A single game asset concept: a washstand made from a small barrel cut in half with a wooden ladle, a hanging clay water jug with a spout on a carved stand, a linen towel on a peg, a bar of herbal soap. Size reference: about 1.2 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_crooked_bookcase** — кривой книжный шкаф
```
A single game asset concept: a tall crooked bookcase leaning slightly, overstuffed with old books stacked in every direction, scrolls, a candle and a small potted plant on top. Size reference: about 2 m tall, 1 m wide. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_writing_desk** — письменный стол (Омела)
```
A single game asset concept: an old slanted writing desk on carved legs, piles of papers and scrolls, a big inkwell with a quill, an open notebook, a candle, small drawers. Size reference: about 1.2 m long, 1 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_mirror** — зеркало обличий (Белена) — без ткани
```
A single game asset concept: a tall standing mirror in a heavy carved wooden frame of twisting animal shapes (fox, owl, cat, raven), the glass dark and smoky with a faint violet shimmer, small candles at the base. Size reference: about 1.9 m tall. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

**furn_round_rug** — круглый плетёный ковёр (середина комнаты)
```
A single game asset concept: a round braided rag rug lying flat, concentric rings of faded green, ochre, rust and cream fabric, a simple sun pattern in the centre. Seen from above at a steep angle. Size reference: about 3 m across. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold simple readable silhouette, chunky sturdy proportions, slightly crooked folk-tale shapes, no thin or floating parts. Warm palette: honey, amber and umber wood, a little moss green, faded teal and ochre painted details. Three-quarter view from slightly above (about 30 degrees), the whole object visible and centered, plain pure white background, even soft lighting, no cast shadow, no ground, no text, only one object.
```

---

## Героиня v2: тело и одежда отдельно (2026-11-30)

Зачем: модель собираем из **тела** и **одежды отдельными сетками на одном скелете** — тогда героиню можно переодевать (правило — 07_PIPELINE §9.1). Для этого концепт тоже разделён: сначала лист голого «базового тела» в облегающем белье, потом каждая часть одежды — на этом же теле и отдельно развёрткой, чтобы было видно крой, толщину ткани и что лежит поверх чего.
Результаты — `Concepts/Characters/heroine_v2/`. Облик — 06_ART §5.1.

Как генерировать (почему так): **всё в одном чате Gemini.** Сначала лист тела (H2-0). Потом каждую одежду просим правкой этой же картинки («оставь тело как есть, надень…») — так тело и пропорции не «плывут» между листами. Развёртку каждой вещи — следующим сообщением в том же чате.
Возраст героини в 03_WORLD открыт, поэтому в промптах «young woman, late teens»: взрослые пропорции 1:6 и не ребёнок — генератор иначе тянет в чиби.

**H2-0 — базовое тело (Т-поза, бельё)**
```
Character model sheet for 3D modeling: the BASE BODY of a game heroine, to be dressed later with separate clothing pieces. Hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes, muted moss-green, umber and slate palette, warm amber highlights. A young witch, young woman in her late teens, slender, natural adult proportions, head-to-body ratio 1 to 6, not chibi, not childlike, small calm face with a determined look, shoulder-length chestnut-brown hair kept close to the head as one compact mass. She wears only a plain neutral close-fitting base layer: a simple matte dark-grey bodysuit with short sleeves ending at mid-thigh, over plain dark leggings, bare feet. No folds, no seams, no details, so the body shape is clearly readable. Strict T-pose: arms straight out horizontally, palms down, fingers together, legs slightly apart, feet pointing forward. Orthographic front, left side and back views with no perspective, side by side, all on one ground line at the same scale and height, full body from head to feet. Even flat lighting without shadows, plain light grey background, faint thin horizontal guide lines at the top of the head, chin, shoulders, waist, hips, knees and ankles. No text, no labels, no UI, no clothes, no hat, no accessories.
```

**H2-1 — шляпа** (правкой листа тела, затем развёртка)
```
Keep the same body, pose, three views, scale, lighting and background exactly the same. Now add only one clothing piece: a wide-brimmed pointed witch hat of thick felt, the tall cone tip bent backwards, a moss-green fabric band around the crown, the brim slightly wavy and drooping at the sides. The hat sits on the hair, the hair is pressed under it. Nothing else changes.
```
```
Now show only the hat alone, no body: orthographic front view, side view, top view and underside view, plus a cut-away cross-section showing the felt thickness, the brim edge and the inner headband. Same style, same flat lighting, plain light grey background, no text.
```

**H2-2 — рубаха и чулки** (нижний слой одежды)
```
Keep the same body, pose, three views, scale, lighting and background exactly the same. Now dress her only in the under-layer: a simple long-sleeved moss-green linen blouse, slightly loose, tucked in at the waist, cuffs at the wrists, a small round neckline; and dark olive woollen stockings up to above the knee. Nothing else.
```
```
Now show the blouse and the stockings alone, no body, laid out flat like a sewing pattern (front and back panels, sleeves) and also hanging on a simple hanger, showing seams, cuffs and fabric thickness. Same style, flat lighting, plain light grey background, no text.
```

**H2-3 — юбка**
```
Keep the same body with the blouse and stockings, same pose, views, scale, lighting and background. Now add only a plum-coloured woollen skirt: high waistband over the tucked blouse, gathered at the waist, falls in a few big soft folds to mid-shin, a slightly darker hem band. Nothing else.
```
```
Now show the skirt alone, no body: laid flat as a sewing pattern (waistband and one wide gathered panel) and standing as if on an invisible body from the front and side, showing the thickness of the wool, the waistband and the hem. Same style, flat lighting, plain light grey background, no text.
```

**H2-4 — сапоги**
```
Keep the same dressed body, same pose, views, scale, lighting and background. Now add only sturdy worn brown leather boots to just below the knee, thick soles, a folded cuff at the top, laced at the front; the stockings go inside the boots, the skirt hem hangs over the boot tops. Nothing else.
```
```
Now show one pair of boots alone, no body: orthographic front, side, back and sole views, plus a cut-away showing the leather thickness and the sole. Same style, flat lighting, plain light grey background, no text.
```

**H2-5 — пояс с сумкой**
```
Keep the same dressed body, same pose, views, scale, lighting and background. Now add only a wide amber-brown leather belt over the skirt waistband with a simple brass buckle, and a small amber leather satchel hanging from the belt on her right hip, with a flap and a button. Nothing else.
```
```
Now show the belt and the satchel alone, no body: the belt laid flat and also closed in a ring, the satchel from the front, side and open from above, showing the leather thickness, the flap and how the satchel hangs on the belt loops. Same style, flat lighting, plain light grey background, no text.
```

**H2-6 — плащ с пелериной и капюшоном** (верхний слой)
```
Keep the same dressed body, same pose, views, scale, lighting and background. Now add only the outer layer: a dark teal woollen cloak hanging from the shoulders down to the calves, open at the front, with a short shoulder cape (capelet) on top of it covering the shoulders and upper arms, a hood lying down on the back, fastened at the neck with an amber button. In the T-pose the arms come out between the capelet and the cloak; the cloak does not cover the arms. Nothing else.
```
```
Now show the cloak alone, no body: laid flat and unfolded as a sewing pattern (the long half-circle cloak, the round capelet, the hood) and also hanging on a hanger from the front and from the side, showing the wool thickness, the layering of the capelet over the cloak and the hood seam. Same style, flat lighting, plain light grey background, no text.
```

**H2-7 — метла**
```
Now show only the broom alone, no body: an old witch broom about as tall as the heroine's shoulder, a slightly crooked dark wooden handle, a thick bundle of twigs tied with leather straps, a leather carrying strap so it can hang diagonally on the back. Orthographic side view and front view, plus a small view of it worn diagonally on the back of the fully dressed heroine over the cloak. Same style, flat lighting, plain light grey background, no text.
```

**H2-8 — «взрыв» слоёв** (проверка порядка, по желанию)
```
Same heroine, fully dressed with all pieces, front view. Next to it show an exploded view: the same outfit pieces floating apart in front of the body in layering order, from the body outwards: blouse and stockings, skirt, boots, belt with satchel, cloak with capelet, hat, broom. Same style, flat lighting, plain light grey background, no text.
```

Не надо (во всех): `chibi, big head, cute childlike face, anime, pastel candy colors, photorealism, dynamic pose, perspective, text, labels, UI`.

**Как сделано на самом деле (2026-11-30, один чат Gemini «Witch Base Body Model Sheet»).** Надевали **накопительно**: H2-0 → шляпа → рубаха+чулки → юбка → сапоги → пояс+сумка → плащ (промпты H2-1…H2-6, первая строка каждого, с перечнем уже надетого в «Keep everything exactly the same (…)»). Так получилось 7 листов одного и того же тела, по которым видно и вещь, и порядок слоёв. Развёртки вместо шести запросов — тремя общими листами (меньше запросов, а генератор всё равно держит стиль внутри одного чата):

**H2-9 — развёртка плаща**
```
Now a separate costume breakdown sheet of the same outfit, no body: show the cloak alone laid flat and unfolded like a sewing pattern (the long half-circle cloak, the round capelet, the hood as separate flat pieces), and next to it the assembled cloak hanging on a simple wooden hanger seen from the front and from the side, so the wool thickness, the capelet layered over the cloak and the hood seam are clearly visible. Same hand-painted style and colours, flat even lighting, plain light grey background, no text, no labels.
```
**H2-10 — развёртка рубахи, чулок, юбки**
```
Now another costume breakdown sheet of the same outfit, no body: the moss-green linen blouse, the dark olive woollen stockings and the plum woollen skirt. Show each laid flat like a sewing pattern (blouse front and back panels and sleeves; skirt waistband and one wide gathered panel; one stocking), and next to them the blouse and the skirt as if worn on an invisible body, front and side, so the seams, cuffs, the waistband, the hem band and the fabric thickness are clearly visible. Same hand-painted style and colours, flat even lighting, plain light grey background, no text, no labels.
```
**H2-11 — шляпа, сапоги, пояс с сумкой, метла**
```
Now a third costume breakdown sheet of the same outfit, no body, accessories only: 1) the felt hat in front view, side view, top view and underside view, plus a cut-away cross-section showing the felt thickness, the brim edge and the inner headband; 2) one pair of the leather boots in front, side, back and sole views, plus a cut-away showing the leather thickness and the sole; 3) the leather belt laid flat and also closed in a ring, the satchel from the front, side and open from above, showing how it hangs on the belt loops; 4) an old witch broom about as tall as the heroine's shoulder, slightly crooked dark wooden handle, a thick bundle of twigs tied with leather straps, a leather carrying strap so it can hang diagonally on the back, in side and front view. Same hand-painted style and colours, flat even lighting, plain light grey background, no text, no labels.
```
Уроки: (1) включать инструмент «Изображения» и 16:9 в меню «+»; (2) в этом чате Gemini через раз «молча» откатывает запрос (текст возвращается в поле) — помогает перезагрузка страницы и повторная отправка; (3) на листе из многих вещей генератор всё равно пишет подписи, несмотря на «no text».

---

## HUD среза: 3 варианта макета (2026-11-30)

Содержимое (пока нет «Срез: требования» в 02): мана, запас свечей, время суток, несённое, подсказки мороков, нить Светлячка к дому, выбор дара (Огонь / Земля), открытый слот «задание Лешего» (цель + прогресс). Сверить с 02, когда раздел появится.
Как делаем (почему): сначала **один чистый кадр** игры с нашей камеры, потом в том же чате **три правки «добавь интерфейс»** — фон одинаковый, поэтому сравниваем только интерфейс. Генератор пишет слова плохо (особенно по-русски), поэтому просим **значки и цифры, без слов**; места под текст — пустые плашки или неразборчивая рукописная строка.

**HUD-0 — чистый кадр**
```
A gameplay screenshot of a cozy-dark witch video game, hand-painted stylized 3D game art, visible gouache brush strokes, soft dark ink outlines, bold graphic shapes, muted moss-green, umber and slate palette, coloured shadows violet and teal, warm amber highlights. Camera: high three-quarter top-down game view looking down at about 38 degrees from about 15 metres, like a real isometric game frame. Scene at dusk: a forest edge clearing with a dirt path, patches of cold teal mist drifting low over the ground, a few crooked trees and bushes. In the centre a small young witch (about one twelfth of the frame height) with a wide-brimmed pointed hat, dark teal cloak and plum skirt, holding a lit candle that makes a small warm amber circle of clear ground around her. A tiny warm firefly companion near her, and a faint glowing thread trailing from it toward the bottom left edge of the frame (the way home). At the edge of the mist two small smoky imps with ember eyes lurk. A small stone altar with an unlit candle nearby. No interface, no text. Wide 16:9.
```

**HUD-A — «медальон в углу»** (всё важное в одном взгляде)
```
Keep the game scene exactly the same. Add a hand-painted game HUD in the same gouache style, icons and small numbers only, no words: bottom-left corner a round amber-framed medallion; inside it a glass vial of glowing teal liquid half full (mana); around the medallion a small bundle of three wax candles with a small number (candle supply); next to it two round rune slots, a flame rune glowing and selected, an earth rune dim (choosing between two gifts). Top centre a small arc dial with a sun sinking and a moon rising (time of day). Bottom-right a small woven basket with three tiny item icons (herb, mushroom, moon-flower) with small numbers (carried items). Top-right a small curled parchment note with a tiny mossy forest-spirit face icon and three small tick marks, one filled (quest goal and progress). Just above the medallion a single short line of illegible faded handwritten script on a soft dark smudge (a hint about the imps). Everything small, semi-transparent dark parchment backing, ink outlines, the scene stays clearly visible.
```

**HUD-B — «на героине»** (минимум рамок, всё в мире)
```
Keep the game scene exactly the same. Add a minimal diegetic hand-painted HUD in the same gouache style, icons and numbers only, no words: a thin glowing teal ring on the ground around the witch, partly drained like a clock arc (mana); three tiny candle pips floating just above her hat (candle supply); a small flame rune and a dim earth rune hovering near the mouse cursor (selected gift). The screen edges have only a soft vignette tinted toward night blue on the right (time of day) and a tiny sun-moon icon in the top-left corner. A small basket icon with one number appears briefly next to the witch (carried items). A tiny parchment tab with a mossy forest-spirit face and two of three ticks sits at the top-left under the sun-moon icon (quest). One short line of illegible faded handwritten script floats near the imps (hint). Very clean frame, almost no panels.
```

**HUD-C — «пояс ведьмы»** (всё внизу одной полосой)
```
Keep the game scene exactly the same. Add a hand-painted game HUD in the same gouache style, icons and numbers only, no words: along the bottom edge a slim dark leather strap like a witch's belt, slightly curved, with items hanging on it from left to right: a tall glass vial of glowing teal liquid half full (mana), a bundle of wax candles with a small number (candle supply), two round rune buckles, a flame rune glowing and selected and an earth rune dim (gifts), and on the right a small leather satchel with three tiny item icons and numbers above it (carried items). Top centre a small painted wheel showing sun and moon halves, turned toward dusk (time of day). Top-left a small parchment scrap pinned with a twig, a mossy forest-spirit face icon and three ticks, one filled (quest). Just above the strap in the middle one short line of illegible faded handwritten script (a hint about the imps). Small, unobtrusive, the scene stays clearly visible.
```

**Как сделано на самом деле (2026-11-30, чат Gemini «Cozy-Dark Witch Game Screenshot Generation»).** Длинный HUD-0 Gemini трижды молча не принял; прошёл короткий:
```
Generate an image: hand-painted gouache-style 3D game screenshot, high top-down isometric camera, dusk forest clearing with teal mist, a tiny witch in a pointed hat holding a candle in the centre, warm amber light circle around her, a small glowing firefly with a faint thread to the bottom-left, two smoky imps with ember eyes at the mist edge, a small stone altar. No interface, no text. 16:9.
```
HUD-A/B/C отправлены укороченными (суть та же, ≈ 600 знаков); для B и C — с началом `Start again from the FIRST clean scene image (no interface).`, чтобы правка шла от чистого кадра, а не от предыдущего HUD. Урок: **промпты держать до ≈ 700 знаков** — длиннее Gemini чаще откатывает. Героиня на кадре крупнее игровой (≈ 1/6 высоты вместо 1/12) — для макета HUD не важно.

**Итог HUD (утверждён автором 2026-11-30)** — тот же чат, правка от чистого кадра:
```
Start again from the FIRST clean scene image (no interface). Keep the scene the same. Add a small gouache HUD, icons and numbers only, no words: bottom-left a round mirror-like glass orb of glowing teal liquid in a brass frame (mana); right of it two round medallion slots, flame rune glowing, earth rune dim; above them a bundle of candles with a number. Top centre a round sun-and-moon disc. Top-left a parchment with a mossy forest-spirit face and 3 ticks, one filled. Bottom-right a leather satchel with item icons and numbers. Top-right a small round family medallion with a branching tree. Small, scene visible.
```
**Колесо даров** — правка итога:
```
Keep this last image with its HUD exactly the same. Now show the gift wheel open: the whole game scene behind is dimmed and desaturated (time slowed). Out of the two rune medallions at the bottom-left a large ring of 8 round rune slots opens, centred above them in the lower left of the screen: only 2 slots are filled (flame rune glowing and selected, earth rune), each with small teal cost dots; the other 6 slots are empty dark grey sockets. Icons only, no words.
```
(Приглушение фона Gemini не нарисовал — в игре его делает код.)

## Дар Земля: корни-хватка и мост из корней (2026-12-03, В5, В6)

Решения автора 2026-12-03: цвет Земли — **земляничный** (малиново-розовые светящиеся прожилки, на мосту — листья, белые цветки и ягоды земляники); сначала концепт в Gemini, потом Blender. **Итог:** мост — первая картинка `earth_bridge_states` (плетёная арка из корней; вид сверху отклонён); хватка — **«кольцо + лозы»**: «клетка» отклонена как агрессивная (`earth_roots_grab_v2.png` — смягчённая, тоже отклонена), из «ковра» (`_carpet.png`) берём светящееся кольцо — оно показывает радиус и начало, из «лоз» (`_single.png`) — по лозе на каждого пойманного морока. Картинки — `Concepts/FX/earth/` (снимки экрана из Gemini). Чаты Gemini: «Root Bridge Triptych», «Witch and Imps», «Cozy Witch Clearing», «Witch's Gentle Spell». Почему земляничный: не путается с янтарём Огня, бирюзой маны, зеленью мха и Светлячка; ночью контрастен бирюзовому туману; без слов говорит «Земляника». Промпты короткие (урок HUD: до ≈ 700 знаков).

**earth_bridge_states** — мост: до дара → рост → готов
```
Generate an image: hand-painted gouache-style 3D game art, soft dark ink outlines, muted moss and umber palette, teal mist. High isometric game camera. Three panels side by side of the same forest ravine 7 m wide and 2 m deep, a tiny witch in a pointed hat for scale: 1) thick old tree roots hang from the far edge down into the ravine, faint strawberry-pink glowing veins in the bark; 2) the roots grow out across the gap, glowing brighter, crumbs of earth falling; 3) a finished walkway of braided thick roots, 2 m wide, low root railings, strawberry leaves, small white flowers and red berries on it. No text, 16:9.
```

**earth_roots_grab** — хватка: вырываются → держат → предупреждают → отпускают
```
Generate an image: hand-painted gouache-style 3D game art, soft dark ink outlines, muted moss and umber palette, teal mist, night. High isometric game camera. Four panels left to right, the same forest clearing, a tiny witch with a candle at the side: 1) a ring of cracked earth bursts with strawberry-pink light; 2) six thick roots shoot up from the ring and close above it like a cage, holding three small smoky imps with ember eyes; 3) the roots still hold, their pink glowing veins flicker and fade; 4) the roots crumble back into the earth in clods of soil, the imps are free. No text, 16:9.
```

---

## Рябина v2: дух матери «Осенняя ведьма» (2026-12-03)

Зачем: старый концепт («бабка в платке», весь в янтаре) автору не нравился. Нужна ведьма — красивая женщина 40+, без платка. Облик и решения — 06_ART §5.3. Файлы — `Concepts/Characters/rjabina_v2/`.
Как: **один чат Gemini «Rjabina Concept Sheet»**, инструмент «Изображения», 16:9. К первому промпту приложен лист героини `heroine_v2/06_cloak_on.png` — ради родства лица и того же стиля. Следующие листы — правкой в том же чате, чтобы лицо и платье не «плыли».

**R2-A — три направления** (`A_directions_3.jpg`, выбран вариант 2)
```
Character concept sheet for a cozy-dark witch video game, in the same hand-painted style as the attached image: visible gouache brush strokes, soft dark ink outlines, bold graphic shapes, strong silhouettes, muted palette, coloured shadows (violet and teal) with warm amber highlights. The attached girl is the heroine. Draw her MOTHER, Rjabina, the autumn witch of the family, keeper of the hearth (fire and healing), now returned as a gentle ancestor ghost. Three different design options side by side, full body, front view, standing, same scale, a little taller than the heroine. In all three: a beautiful mature woman in her mid-forties, graceful, warm and slightly stern, NOT an old woman, no wrinkles of old age, NO headscarf, no kerchief; the same face shape, brown eyes and chestnut hair as the heroine but with auburn tones and one or two silver streaks; autumn palette of rowan red, rust, ochre and deep burgundy with a little moss green; she is translucent and softly glowing at the edges, her own colours still clearly visible, the hem of her dress dissolves into warm smoke and tiny embers, a few rowan leaves drift around her. Option 1: thick braid coiled into a crown with rowan sprigs, practical hearth-keeper dress with sleeves rolled to the elbows, embroidered apron-belt with keys and herb pouches. Option 2: elegant tall autumn witch, long burgundy dress with high collar, wide long sleeves trailing into smoke, loose wavy hair with rowan berries. Option 3: a rust-red cloak of the same cut as the heroine's (short capelet, hood down, amber button), plain long dress, low thick braid over the shoulder. No hats. Plain dark warm background, even lighting. No text, no labels, no UI.
```

**R2-B — лист для модели** (`B_model_sheet_tpose.jpg`)
```
Great, we choose Option 2 (the middle one, the elegant autumn witch). Keep her face, hair, dress, colours and style exactly the same. Now make a character model sheet of ONLY her for 3D modeling: strict T-pose (arms straight out horizontally, palms down, fingers together, legs slightly apart), orthographic front view, left side view and back view with no perspective, side by side, all on one ground line at the same scale and height, full body from head to feet. Show the long wide sleeves hanging down from the outstretched arms. The long wavy auburn hair with the silver streak and rowan berries is shaped as a few big clear wavy locks, one compact readable mass, the back view shows how long it is. Show the whole dress with its full hem and her feet in simple dark soft shoes; no smoke, no embers, no leaves, not translucent, so the shapes and colours are clear. Even flat lighting without shadows, plain light grey background, faint thin horizontal guide lines at the top of the head, chin, shoulders, waist, hips, knees and ankles. No text, no labels, no UI.
```

**R2-C — вид призрака** (`C_ghost_hearth.jpg`)
```
Now one illustration of the same woman as a ghost, same face, hair and dress, same hand-painted gouache style with soft dark ink outlines. Inside a cozy round wooden witch room at night, seen from slightly above. She stands by a stone hearth with a cauldron, straightening a candle with a gentle touch. She is a warm ancestor ghost: translucent so the hearth stones are faintly visible through her, softly glowing with warm amber light at the edges, her own burgundy, olive and auburn colours still clearly visible, the long wide sleeves and the hem of the dress dissolve into warm smoke with tiny embers, a few rowan leaves drift in the air. Next to her stands the heroine from the first attached image (the young witch with the teal cloak, plum skirt and pointed hat), a head shorter, looking up at her mother. Cozy but a little sad mood, warm amber light against cool blue moonlight from the window. No text, no labels, no UI.
```
Уроки: (1) «mid-forties» Gemini рисует лет на 35–40 — для ведьмы это и нужно; (2) на кадре R2-C героиня вышла младше и мультяшнее v2 — канон героини только `heroine_v2`; (3) R2-B первый раз молча откатился — помогла перезагрузка чата и повторная отправка; (4) скачивание: клик «Скачать» → полный файл `rd-gg-dl …=s0` из `performance` страницы → `fetch` → ссылка-скачивание; Chrome кладёт в `Downloads/concept/Props/`, копию Gemini `*.jfif` удалять после побайтной сверки.

## Леший: груда и поднялся (2026-12-03)

Gemini, инструмент «Изображения», 16:9, образец — вырезка Лешего с листа `Concepts/Characters/sheet_D_spirit_upright.jpg`. Результат — `leshy_v1_A.png`, `leshy_v1_B.png` (теперь в `Concepts/_OldConcepts/leshy_v1/`), сравнение `Concepts/Characters/leshy/_compare_AB.jpg`; выбран B → `leshy_concept.png`.

Лист (вариант A):

    Character concept sheet, hand-painted gouache 3D game style: visible gouache brushstrokes, soft dark ink outline, chunky bold shapes, muted moss / umber / slate palette, violet and teal shadows, plain misty teal background. Same creature as the attached image: Leshy, a forest guardian of bark, moss and deadwood with branching antlers. Show TWO states side by side at the same scale. LEFT, "heap": he has collapsed into a low mound of fallen dead branches, broken logs and thick moss, knee-high and about two meters wide; antler tips and one gnarled wooden hand poke out of the pile; two pale cold blue-white glowing eyes peer from a dark gap in the mound. Eerie and sad, not a monster. RIGHT, "risen": he has stood up out of the pile, stocky and hunched, shorter and much thicker than the reference: chunky trunk-like limbs, thick bark plates, heavy moss on shoulders and back, dead twigs still clinging, same antlers; his eyes now glow warm amber; tired and kind. Below each, a small view of the same state from a high isometric game camera. Flat even light, no text, no labels.

Правка в том же чате (вариант B — выбран автором):

    Keep the left "heap" exactly as it is. Redraw only the right "risen" Leshy: he has only just got up and is still weak, so make him smaller and leaner, about as tall as a man, hunched like an old crooked tree, not a muscular golem. Long knotted arms hanging low, thin gnarled legs like roots, a cloak of thick moss over shoulders and back, dead twigs and fallen branches from the heap still clinging to him, same antlers, same tired kind face with warm amber glowing eyes. Same style, background and layout, small isometric views below. No text.

Урок: «stocky / thicker» даёт гориллу-голема (читается врагом); слабость и доброту лучше просить через «only just got up, still weak, hunched like an old tree». Картинка сохранена снимком из полноэкранного просмотра (≈1460 × 810), без скачивания.

**earth_roots_grab_carpet** — вариант «ковёр» (взято кольцо)
```
Generate an image: hand-painted gouache-style 3D game art, soft dark ink outlines, muted moss and umber palette, teal mist, night. High isometric game camera. Four panels, the same forest clearing, a tiny witch with a candle at the side, gentle cozy folk-tale magic, not violent: 1) a soft pink glow spreads over the ground in a circle; 2) a low carpet of thin roots weaves across the circle like lace, a few strawberry leaves; 3) thin roots softly tangle the misty tails of three small smoky imps with ember eyes and hold them low over the root carpet; 4) the root lace fades back into the moss, the imps drift away. No text, 16:9.
```

**earth_roots_grab_single** — вариант «по лозе на каждого» (взяты лозы)
```
Generate an image: hand-painted gouache-style 3D game art, soft dark ink outlines, muted moss and umber palette, teal mist, night. High isometric game camera. Four panels, the same forest clearing, a tiny witch with a candle at the side, gentle cozy folk-tale magic, not violent: 1) three small pink glowing spots appear on the ground under three small smoky imps with ember eyes; 2) from each spot one smooth slender root rises like a vine, with a strawberry leaf and a white flower; 3) each root loosely coils around one imp like a soft lasso and holds it in place, pink veins glowing; 4) the roots uncoil and sink back into the soil, the imps drift away. No text, 16:9.
```

## Леший: уютный поднявшийся (2026-12-04)

Тот же чат Gemini, что и груда. Худой Леший (вариант B) в игре вышел жутким, автор попросил «уютнее». Файлы: `Concepts/Characters/leshy/leshy_cozy_v2_1234.png`, `leshy_cozy_v2_5678.png`, `leshy_cozy_v3_9_12.png`, обзор `_cozy_v2_all8.jpg`, `_cozy_v3_9_12.jpg`, лист выбранного `leshy_bearhood_sheet.png`.

Ключ всех запросов (дальше — по 4 варианта в ряд):

    Make him COZY - like a kind old forest grandpa you want to sit next to by a fire. Cozy but NOT cute: no chibi, no big baby eyes, he is old, mossy, a bit sad and tired, but warm and gentle. ... 4 different design variants side by side in one row on a flat light grey-blue background, full body, front 3/4 view, same scale, no text. All variants keep: wood + moss + dry twig antlers, warm amber glowing eyes, painterly gouache style.

Варианты 1–8: дед-пень, моховая кочка, Боровик со шляпкой, старый лось в пледе; дед в лаптях с коробом (5), дупло-очаг, медведь-коряга (7), бревно на ножках. Автору понравились 5 и 7 → смеси 9–12; выбран **10 «Дед в шкуре медведя»**:

    BEAR HOOD ELDER: the folk grandpa from variant 5 wearing a big shaggy moss bear hide as a cloak, the bear head of roots and moss worn as a hood with antlers growing from it, his kind old face under the bear muzzle, bast shoes, staff.

Лист для генератора (затем правка: глаза капюшона тёмные, без теней):

    Character model sheet of exactly this character for image-to-3D generation ... NO staff, NO basket, nothing in the hands. Pose: A-pose, standing straight, arms held about 40 degrees away from the body ... The bear hide hangs from the head and shoulders down the back to the knees and must NOT cover the arms or connect the arms to the body. Three views in one row, same scale, aligned on one ground line: front, left side profile, back. Flat uniform light grey background, no ground shadows, no text, wide empty space between the figures.

Уроки: (1) просьба «Т-поза» у Gemini даёт А-позу — для генератора годится; (2) без «wide empty space between the figures» виды стоят вплотную и `Tools/Art/sheet_slice.py` склеивает их в один; (3) «mix variants» Gemini иногда отвечает копией одного из них (9 = 5) — смесь лучше описывать словами целиком; (4) звериная голова-капюшон получает свои светящиеся глаза — запрещать отдельно.

## Леший: груда v2 «моховой холм со спящей медвежьей головой» (2026-12-04)

Тот же чат Gemini. Груда из кода рядом с генераторным дедом выглядела чужой, автор попросил «милее и по силуэтам». Файлы: варианты `Concepts/Characters/leshy/_heap_v2_variants_1234_preview.jpg` (только снимок экрана), лист `leshy_heap_v2_sheet.png`, нарезка `gen_input_heap/`.

Варианты (4 в ряд, камера сверху ~40°): 1–2 «спящий дед под шкурой» (явно / спрятан), 3–4 «моховой холм» (мягкий / с ветками):

    the same forest spirit in his dormant state ... a low mound about 2.5 m wide and 1.2 m tall ... In the dark gap there are two small pale cold blue-white eyes (the only glow) ... Silhouettes must echo the standing old man: same antlers, same moss bear hide, same palette. Keep shapes big, rounded and simple so they read from 15 meters away.

Выбран 3 с головой из 2 → лист:

    we choose variant 3. Change only one thing: under the twig antlers add ONE half-buried bear head from variant 2 (... its own eyes are dark and closed, NOT glowing) ... clean model sheet for 3D generation: three views - front, left side, back - orthographic, eye level, same scale, same ground line, plain pure white background, very wide empty white space between the views, no shadows, no text.

Уроки: (1) полноэкранный просмотр картинки в Gemini вешает снимки Claude in Chrome — брать кнопкой «Скачать в полном размере»; Chrome кладёт файл в `Downloads/concept/Props` (`.jfif`); (2) без «ONE bear head» вариант 2 дал две медвежьи головы (сверху и мордой в щели) — путаница с 15 м.

## Иконки 9 ресурсов (В11, 2026-12-04)

Решение автора: иконки рисуются отдельно (не рендер с моделей). Одна картинка — все девять сразу: так стиль у иконок один, а не девять разных прогонов. Потом нарезка `Tools/Art/sheet_slice.py` (иконки в ряд с широкими промежутками) → `Assets/Art/UI/Resources/UI_Res_<kind>.png` (папка визуала UI). Формы — как у моделей точек сбора (`ArtSource/Generated/Props/res_points/_sheet_v1.jpg`): игрок узнаёт в сумке то, что видел в лесу. Рамку и подложку даёт окно HUD, в иконке их нет.

    A set of nine inventory item icons for a cozy-dark witch game, hand-painted gouache style, visible brush strokes, soft dark brown ink outline around each icon, muted forest palette with warm amber highlights, bold simple silhouettes readable at 48 pixels, each item seen in three-quarter view from slightly above. One single row of nine icons, all the same size, very wide empty white space between the icons, plain pure white background, no frames, no slots, no shadows, no text, no numbers. Left to right: 1) a chunk of golden honeycomb with wax cells; 2) a bundle of dark green nettle stems tied with twine; 3) three short dry grey-brown sticks tied together; 4) a small bunch of meadow herbs with yellow St John's wort and white chamomile flowers; 5) two brown-capped boletus mushrooms with thick white stems; 6) a glossy amber drop of spruce resin on a small piece of bark; 7) a cluster of bright red forest berries with two green leaves; 8) a curled roll of white birch bark with black marks and orange inner side; 9) a rounded lump of wet reddish-ochre river clay with a finger dent.

Если Gemini склеит ряд — просить «3 rows of 3, very wide white space».

## Звук Бора за порогом (02 В15, 2026-12-04)

Синтез (v1–v4, скрипт удалён) автор забраковал: «белый шум», «ураган». Природу синтезом не сделать — нужна живая запись или генератор звука. Что нужно услышать: **старый сосновый лес издалека, тихо и тепло** — мягкий шелест хвои высоко в кронах, редкие далёкие птицы, может быть дятел или кукушка. Без порывов, без низкого гула, без дождя, людей и машин. Почему: конец среза — обещание «там большой лес», а не угроза.

**ComfyUI — Stable Audio Open 1.0** (встроенный шаблон Audio → Stable Audio; `stable-audio-open-1.0.safetensors` в `checkpoints`, `t5_base.safetensors` в `text_encoders`). Лицензия модели — Stability AI Community License: бесплатно, пока годовой доход меньше $1 млн. Настройки: длительность 47 с (максимум), шаги 100–150, CFG 6–7, сэмплер `dpmpp_3m_sde_gpu`, планировщик `exponential`; 6–8 сидов, выбрать на слух.

Основа (петля):

    Calm ancient pine forest ambience, field recording, soft gentle breeze high in tall pine needles, distant songbirds, a far woodpecker now and then, very quiet, peaceful, spacious, warm summer afternoon, high quality stereo

Вечерний вариант:

    Still old pine forest at dusk, very quiet, faint whisper of wind in the treetops, a single distant cuckoo, soft creak of an old trunk, sparse and spacious, field recording, high quality stereo

Негатив (для обоих):

    loud wind, gusts, storm, rain, thunder, white noise, hiss, static, low rumble, music, melody, voices, people, footsteps, traffic, cars, airplane, insects buzzing close, distortion, low quality

Отдельные звуки (если основа без них): `single distant woodpecker drumming in a pine forest, one burst, quiet background, field recording` (длительность 4 с); `slow creak of an old pine trunk swaying, wooden, close, no wind` (4 с).

**Живые записи CC0 (freesound.org, кандидаты 2026-12-04, лицензию проверить на странице перед загрузкой):** «A Quiet Forest Edge» — newlocknew, тихий сосново-берёзовый лес, птицы (есть комары) — freesound.org/people/newlocknew/sounds/856018/; «Forest Summer Day Quiet Calm Nowind» — Villehardt, Финляндия — …/Villehardt/sounds/613995/; «Pinewood In Memoriam» — klankbeeld, зимний сосняк, тихо (возможен голос автора) — …/klankbeeld/sounds/383506/; «Nature ambience Troodos» — gladkiy, сосняк на рассвете — …/gladkiy/sounds/393693/; «Quiet Spring Woodland Ambience» — ecfike, уже петля — …/ecfike/sounds/160893/.

**Взяты (2026-12-04, решение автора):** 856018 и 613995 → `bor_ambience_edge.wav`, `bor_ambience_finland.wav`. Дальше (Claude): бесшовная петля 30–40 с, уровень около −24 дБ, срез низов ниже 80 Гц → `Assets/Art/Audio/Bor/bor_ambience.wav`; источник — в `Concepts/Audio/bor_src/SOURCES.md` (как у Анчуток).
