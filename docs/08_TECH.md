# 08. Техника

Владелец: код. Сцены, архитектура, профили, редакторные билдеры, правила кода, отладка.
Числа здесь не пишем — они в профилях (см. [README](README.md), правило 2). Термины — [GLOSSARY](GLOSSARY.md).
Код: `Assets/Scripts/Isometric3D` (namespace `StealthCastle.Isometric3D.*`). Файлы `*.md` в этой папке устарели, не читать.

## 1. Движок и рендер

- Unity `6000.3.11f1` (`ProjectSettings/ProjectVersion.txt`).
- URP 17.3.0. Рендерер по умолчанию — `Assets/Settings/UniversalRenderer3D.asset` (индекс 1). 2D-рендерер (индекс 0) остался для старых 2D-сцен.
- Только Input System 1.19.0: старый `Input` бросает исключения.
- UI — uGUI 2.0.0 + TMP. Кириллицу даёт запасной шрифт `LiberationSans SDF - Fallback`.
  Заголовки на ленте карточек (`UI_EndCard`, `UI_PageCard_*` → `Page/Title`) — Lora SemiBold (OFL, `Assets/Art/UI/Fonts`, лицензия `Lora_OFL.txt`), рамка по середине ленты, выравнивание Midline; ставит `Tools/Art/unity_ui_ribbon_title.cs`.
- AI Navigation 2.0.13: NavMesh запекается в редакторе и лежит рядом со сценой.
- Контур («Гуашь») — шейдер `StealthCastle/Outline3D` (вывернутая оболочка); окна в стенах и кронах — шейдер `StealthCastle/OccluderLit`. Подробности вида — [06_ART](06_ART.md), [07_PIPELINE](07_PIPELINE.md).

## 2. Сцены

В Build Settings (`ProjectSettings/EditorBuildSettings.asset`): только `Isometric3D_Home` (индекс 0) и `Isometric3D_Z1_v2test`. Остальных сцен в проекте нет (легаси удалены чисткой 2026-11-30).

| Сцена | Статус |
|---|---|
| `Isometric3D_Home` | Канон. Дом в пне и двор. Собирается `HomeScene3DBuilder` + `HomeStump3D`, дальше доставляется `HomeDressing3D`. Калитка ведёт в v2test |
| `Isometric3D_Z1_v2test` | Канон. Опушка (Z1) 110×110, дом в центре. Правится только руками, **никогда не пересобирается билдером** (память проекта) |

Рядом со сценой лежит папка с данными (`Ground.asset`, `NavMesh.asset`).

### Известные проблемы (ещё открыты)
- Поведение после чистки (ввод, шум, часы вместо «Уровень» в HUD) в Play не проверено — [04_CLEANUP_LOG](_audit/04_CLEANUP_LOG.md), раздел D.
- Модели-остатки стража и сравнений (`GuardModel`, `HeroineTripoModel`, `HeroineHunyuanModel`, FX стража) — решение об удалении за автором, список в разделе C журнала.

## 3. Архитектура рантайма (эпоха ведьмы)

Состояние живёт между сценами в сессии. Компоненты сцены его читают и показывают.

**Состояние и мир**
- `GameSession3D` (World) — состояние между сценами: часы суток, мана, рюкзак, сундук, собранные точки, Светлячок, счётчик спасённых Хранителей (`KeepersSaved`, `SaveKeeper()`). Создаётся при первом обращении. Сохранение: `Save()`, файл `persistentDataPath/world3d.json`, версия 6 (старые версии мигрируют: `spiritsSaved` → `KeepersSaved`, монеты и старые задания отбрасываются; v3 → v4 — ход игры пустой; v5 → v6 — пролог считается пройденным: флаги шагов и Огонь, свечи не меняются).
- **Ход игры (К1, v4):** флаги и счётчики в `GameSession3D` (`SetFlag`, `HasFlag`, `AddCounter`, событие `ProgressChanged`), дары (`GiveGift`, `ActiveGift`). Ключи — только в `SliceKeys3D`. «Морок забирает» ход не трогает. Задание — ассет `QuestDef3D` в `Resources/Quests` (кто дал, условие начала, шаги «флаг или счётчик ≥ N»); текущий шаг не хранится, а вычисляется как первый невыполненный, поэтому строка HUD всегда совпадает с флагами. Строку задания показывает `UI.QuestView3D` (UI_Quest); портрет — `QuestDef3D.giver` или `Step.giver` (leshy, rjabina, zemlyanika, medallion → `HudProfile3D.portraits`). Отладка: F1 → «Задание: следующий шаг».
- **Тексты:** `DialogueSet3D` (Resources) — все тексты среза по ключу, перенос таблицы 03 §5; задания, реплики и подсказки берут текст только отсюда. Ключа нет — в игре видно `[ключ]` и предупреждение в консоли. Перенос — меню `StealthCastle/3D/Texts/Sync DialogueSet from docs (03_WORLD §5)` (`DialogueSync3D`): тексты и подписи из таблицы заменяют ассет, новые ключи добавляются, повторы убираются; «/» в тексте — новая строка. У строки разговора `appendKeys` — ещё тексты следом (дневник). С блока 3 из ключей и подсказки `Altar3D` (горящий алтарь — без подсказки), `Bed3D`, `CellarHatch3D`, `Ladder3D` (вверх/вниз — по высоте цели), пауза `UISetup3D`, «свечей нет» `Candle3D` (`heroine.no_candles`, реплика).
- **Встройка среза:** `SliceProfile3D` (Resources) — какие объекты сцены (по имени метки левелдизайна) кем работают. `World3D.Awake` → `SliceProfile3D.Bind` вешает `Talkable3D` (разговор: первая строка, чьи флаги подходят; по E или сама рядом) и `Keeper3D` (по флагу «спасён»: дочерние `Heap`/`Risen`, один раз `SaveKeeper()`, приют `FogClearing3D` на метке круга). Сцены не пересобираются, компоненты в сценах не хранятся.
- **Контракт имён (срез):** `SliceProfile3D.Bind` ищет объекты сцены по точному имени. Нет объекта — `LogError` с именем (не молчим). Переименовать метку — только вместе с профилем.

  | Сцена | Имя объекта | Что вешает код |
  |---|---|---|
  | `Isometric3D_Home` | `GateTrigger (в лес)` | `Talkable3D`: Рябина у калитки, говорит сама (r 6) |
  | `Isometric3D_Home` | `Место сестры 1: Рябина (Огонь, Исцеление) — камин, котёл, лечебница` | `Talkable3D`: Рябина дома (К6) |
  | `Isometric3D_Home` | `Дневник с медальоном (пролог)` | `Talkable3D`: дневник (К16, ЛД12) |
  | `Isometric3D_Z1_v2test` | `03_keeper` | `Talkable3D` + `Keeper3D` (дочерние `Heap` / `Risen` — модели визуала: `SliceProfile3D.keeper.heapPrefab` = `Props/LeshyHeap`, `risenPrefab` = `Characters/Leshy`); поднявшийся дед бродит по `Places/KeeperWalk` (ниже, «Живой Леший») |
  | `Isometric3D_Z1_v2test` | `14_notch` | `Talkable3D`: зарубка (К5) |
  | `Isometric3D_Z1_v2test` | `KruzhenieCircle` | `LoopCircle3D` (кружение r 8, К2) + приют Хранителя (ЛД10); вид кружения — в центре круга на земле |
  | `Isometric3D_Z1_v2test` | `KruzhenieReturn` | точка возврата кружения (поворот метки = взгляд героини) |
  | `Isometric3D_Z1_v2test` | `16_beacon_NE`, `17_beacon_SE`, `18_beacon_NW` | `Beacon3D`: огонь-маяк, островок без тумана (К3) |
  | `Isometric3D_Z1_v2test` | `04_page` | `Page3D`: страница Земли (К8); дочерние объекты — её вид, прячутся после находки |
  | `Isometric3D_Z1_v2test` | `BridgePlace` | `BridgeSite3D`: мост от дара Земля (К10). Метка посередине, «вперёд» — от ближнего берега к дальнему; берега — ±`halfLength` (4,5 м) по высоте рельефа. Кусок стены `BridgeGate` (вырезан из `Edge_Bound_3` на ширине моста) код выключает, когда мост готов |
  | `Isometric3D_Z1_v2test` | `BridgeGate` | выключается при готовом мосте и при загрузке с флагом `bridge.z1_ravine` |
  | `Isometric3D_Z1_v2test` | `20_medallion` | `MedallionZone3D`: круг r 6 — медальон теплеет (К14) |
  | `Isometric3D_Home` | `Камин (Рябина)` | `Hearth3D`: E — свечи из воска и крапивы (К20); цель искры очага пролога (К26) |
  | `Isometric3D_Home` | `GateInside` | точка старта новой игры (К21) |
  | `Isometric3D_Home` | `GateTrigger (в лес)` | пролог: калитка закрыта до `prologue.done` (`SceneGate3D.SetOpenFlag` + твёрдый коллайдер), реплика `heroine.gate.locked` (К22) |
  | `Isometric3D_Home` | `Разбитый улей (пролог)`, `Крапива у огорода (пролог)` | `ResourceNode3D` (ставит левелдизайн; нет — код добавит с предупреждением); улей — флажок `hive` (К23) |
  | `Isometric3D_Home` | `RitualCircle (круг камней)` | `ActionSpot3D`: E со свечой — призыв Рябины (К24) |
  | `Isometric3D_Home` | `Могила Рябины` → `Место сестры 1: …` | Рябина встаёт у могилы и идёт к месту у камина (NavMesh; в доме сетки нет — 2 с по прямой, потом у места) |
  | `Isometric3D_Home` | `Ниша камина — гримуар (пролог)` | `ActionSpot3D`: E со свечой — чары, карточка страницы Огня, дар Огонь (К25) |
- **Ресурсы, сумка, сундук, свечи (К17–К20):** `ResourceKind3D` — индексы навсегда (0 травы, 1 грибы, 2 лунник — убран, номер не переиспользуется, 3 воск … 9 глина); `ResourcesProfile3D` (Resources) — названия (ключи), порции, сумка 6×10, сундук 24×40, цена свечи (воск 2, крапива 1). `SlotStore3D` — логика ячеек без отрисовки (добавить: к таким же, потом в свободные; перенос целиком/по одной/местами; «выложить всё»; выбросить). Хранилища — `GameSession3D.Bag` / `Chest`, сохранение v5 (раскладка по ячейкам), v4 и раньше мигрируют массивы по видам, лунник отбрасывается. `ResourceNode3D` — сбор по E; вид точки (В11) — дочерние `Full` (полная + блик) и `Empty` (собранная): собрано — `Full` выключен, `Empty` включён; без этих детей (улей, крапива пролога) прячутся все рендереры (`hideWhenEmpty`); пульса нет (решение автора); `Chest3D` — окно сундука; `Hearth3D` — свечи (сумка, потом сундук); `InventoryWindow3D` — состояние и клики окон (сумка по действию `Bag` (Tab), сундук — E), вид — `UI.InventoryWindowView3D`; `Inventory3D.Gathered` / `Refused` — для «+N» и вспышки сумки в HUD. `WitchcraftProfile3D.refillAtHome` выключен.
- **Пролог (К21–К27):** `Prologue3D` (вешает `SliceProfile3D.Bind` в сцене `SliceProfile3D.prologue.scene`) — состояние только во флагах `SliceKeys3D.Prologue*`, вид по флагам (загрузка, шаг, пропуск). Задание — `Resources/Quests/Quest_Prologue` (order −10). Числа — `SliceProfile3D.prologue` (`enabled`, `pauseClock` — часы стоят, пока идёт пролог; калитка `gateSayRadius`, `gateSayCooldown`; Рябина `ghostRiseSeconds`, `ghostRiseDepth`, `ghostLingerSeconds`, `ghostWalkSpeed`, `ghostNoPathWalkSeconds`, `ghostTurnSpeed`, заглушка `ghostPlaceholder`, `ghostFaceObject` — на что Рябина смотрит у места (центр «Floor (пол комнаты)», не поворот метки); `coldWeightAfterSummon` — первое тепло: после призыва вес `Volume` на корне `homeCold` плавно (за `ghostRiseSeconds`) спадает до этого значения, при загрузке ставится сразу; у очага холод выключается; очаг `hearthFlameSocket` (ищется в метке камина, потом в модели `hearthModelObject` = «HD: Камин с котлом (Рябина)»; нет — `hearthFlameOffset` от метки без её масштаба), `hearthHitRadius`, `startCandles` — пусто → `WitchcraftProfile3D.tiers[].startStock`, `candlesDelay`, `refillMana`; `warmOnlyObjects` / `coldOnlyObjects` — объекты сцены по имени, видимые только в тёплом / холодном доме). Улей — `ResourcesProfile3D.hivePortion`. Новая игра с прологом: даров и свечей нет (`GiftsProfile3D.startGifts` — только без пролога). Искра зажигает всё, что `ISparkTarget3D` (`Beacon3D`, `Hearth3D`). Пропуск — F1 «Пропустить пролог» (`Prologue3D.Skip`).
- **Конец среза (К28, В15):** `SliceEnd3D` (вешает `SliceProfile3D.Bind` на метку `sliceEnd.objectName` = `15_threshold`). Звук Бора — 2D-петля `sliceEnd.ambience` (`Art/Audio/Bor/bor_ambience.wav`), громкость по расстоянию героини до порога: тишина дальше `ambienceSilentRadius`, полная ближе `ambienceFullRadius`. Героиня ближе `radius`: `World3D.Hold` (управление выкл., мана не тает), `Medallion3D.Burning`, реплика `voiceKey`, через `beforeFadeSeconds` — затемнение до `fadeAlpha`, флаг `doneFlag` (`slice.done`, сохраняется), карточка `UI.EndCard3D` (пауза). «Вернуться домой» — `GameSession3D.ReturnHome` к `homeSpawn` без потерь; «В меню» — `menuScene`, пусто — выход (в редакторе — стоп Play). С флагом порог говорит `blockedKey` при входе (не чаще `blockedCooldown`). Отладка: F1 «На порог Бора», «Сбросить «срез пройден»».
- **Вид пролога (В13, В14)** — поля `FxLibrary3D`, раздел «Пролог»: `hearthFire` (огонь в очаге, сокет камина; пусто — огонь алтаря), `hearthIgnite` (вспышка от искры, разовая), `candleMaking` (камин сделал свечи, разовая, в той же точке), `homeCold` / `homeWarm` (дом холодный / тёплый; ставятся в начало координат сцены Home — дети в координатах сцены), `rjabinaGhost` (Рябина-призрак; пусто — `prologue.ghostPlaceholder`), `rjabinaRise` (вспышка у камней, разовая), `nicheCharm` (чары на нише; пусто — `guideMote`), `nicheOpen` (чары спадают, разовая). Вид ставится в мировую точку (сокет очага; метки ниши и могилы — их точка и поворот) с масштабом 1 — дочерним к объекту «Пролог (К21–К27)» в начале координат, а не внутрь меток: метки — растянутые коробки. Пусто — предупреждение `[FX] FxLibrary3D.<поле> не задан` один раз за запуск. Медальон, подсказка, подсветка и карточка страницы — HUD на префабах (ниже, «Игрок, камера, ввод»).
- **Несколько «E» рядом** (камин, ниша, Рябина): подсказку и E получает ближний предмет с подсказкой (`WorldInteractable3D.Focused`, читать в LateUpdate; объём предмета — `FocusBounds`: модели и коллайдеры, включая выключенные модели меток); без подсказки (сундук с открытым окном) E работает, только если рядом нет другого.
- **Анчутки (К12):** зона чутья `anchutka.noticeRadius`; при «заметила» — голос стаи (`FxLibrary3D.anchutkaVoice`, 3D-звук со стороны гнезда); бросаются только бесенята в кадре (`dashOnlyOnScreen`, `onScreenMargin`). Замах — звук `FxLibrary3D.anchutkaWindup` дочерним к бесёнку (летит с ним), одновременно не больше `anchutka.windupVoiceMax`; замах сорван корнями или искрой — звук обрывается. Звук подогнан под `anchutka.windup` — меняют замах, говорят визуалу.
- **Кружение (К2, В2):** пока нет флага `offFlag` — `FxLibrary3D.loopWhirl` в центре круга (масштаб `radius / whirlFxBaseRadius`); флаг поставлен (маяки или F1) — вид удаляется, на его месте разовый `loopWhirlStop`. При загрузке со снятым кружением вида нет. Кольцо шума скрыто (`BalanceProfile3D.showNoiseRing`, отладка), шум считается.
- **Живой Леший (блок 3):** `Keeper3D` оставляет на модели `Risen` драйвер анимации (остальные скрипты префаба убирает). Поднявшийся дед после `keeper.walkStartDelay` бродит по точкам `keeper.walkObject` (`Places/KeeperWalk`, формат — 04 §9): следующая точка — случайная другая, путь по NavMesh (нет сетки — прямо), все углы и середины отрезков внутри многоугольника `Border_NN`, иначе другая точка; шаг `walkSpeed`, поворот `walkTurnSpeed`, на земле — луч по слою Ground. На точке — пауза `walkPause` с «делом»: слово точки → `keeper.deeds` → клип 0…5 → `State` = `choreStateBase` + клип (−1 — просто стоит; слова нет — случайный), лицом по повороту точки. Героиня ближе `faceHeroineRadius` — бросает дело и смотрит на неё. Ходит только `Risen` (на метке `03_keeper` — кольцо грибов), разговор за ней: `Talkable3D.Anchor` (расстояние и подсказка от модели).
- **Узелок (К13):** «морок забирает» → `GameSession3D.DropBundle` (старый пропадает, несённое — новым узелком на ближайшей точке NavMesh); `Bundle3D` появляется в своей сцене, E — добыча обратно. Сохранение: `bundleScene`, `bundlePos`, `bundleItems` (поля v4, без смены версии). Вид — `FxLibrary3D.bundle`.
- **Мост (К10):** Земля в точку у линии моста → `BridgeSite3D.TryGrow` (цена 30, рост 2,5 с с дальнего края) → флаг `bridge.z1_ravine`; готовый мост — пол `BoxCollider` на слое Ground и `NavMeshLink` между берегами (сетка не перепекается). Вид — `FxLibrary3D.rootBridge` / `rootBridgeHanging` (визуал), числа — `SliceProfile3D.bridges`. Подсказка С7: пока Земля в руке и курсор над местом моста (`EarthGift3D.Update` → `BridgeSite3D.SetHint`), у корней над оврагом включён ребёнок `hintChild` («Hint»). Пыль роста — `FxLibrary3D.rootBridgeGrow`, только при живом росте (при загрузке готового моста её нет); снята под `bridges.growFxBaseSeconds` — другой `growSeconds` подгоняет темп через `FxLibrary3D.Fit`.
- **Дары (К9, К11):** `GiftsProfile3D` (Resources) — порядок даров на колесе, стартовые дары (пока пролога нет — Огонь), удержание Q, замедление времени при открытом колесе. `Gifts3D` (на `World3D`) разводит ЛКМ в активный дар (`IGift3D`: `FireSpell3D`, `EarthGift3D`), короткая Q — предыдущий дар, зажатая — колесо (`UI.GiftWheelView3D`, выбор — ближайшее по углу гнездо полученного дара). Числа даров — `WitchcraftProfile3D` (`fire*`, `earth*`), вид корней — `FxLibrary3D.earthRoots` / `earthRootsFizzle`. Корни: `Morok3D.Hold(t)` — держимый не двигается и не бросается; под каждым пойманным — лоза `EarthVine3D` (`FxLibrary3D.earthRootsVine` на земле под мороком); морок развеян раньше срока — клип `earthVineReleaseClip`. Вид хватки снят под `earthFxBaseHold` / `earthFxBaseRadius`: другой `earthRootsHold` / `earthRootsRadius` — `FxLibrary3D.Fit` подгоняет темп (Animation, частицы, самоудаление) и размер (частицы — масштаб по иерархии). Карточка страницы — `UI.PageCard3D.Show(giftId, …)` (пауза до E/ЛКМ; `BlocksInput` — клик закрытия не применяет дар).
- `World3D` (World) — постоянный мир: хаб-дом и зоны; возврат домой (`ReturnHome`), единственный проигрыш «морок забирает» (`MorokTakes`), затемнение переходов.
- **Участок дома — `World3D.IsSafe`** (с 2026-12-04; было — прямоугольник `safeZone` в сцене, его углы выходили за круглую ограду, и мана копилась снаружи): одно место — `FogProfile3D.homePlots`, по сцене: круг (`centerObject` по точному имени + `radius` по внутреннему краю ограды; в Z1 и Home — `Fence (плетень по кругу)`, с блока 3 Home — тоже круг, не вся сцена) или `wholeScene`. Сцены нет в списке — участка нет. `IsHome(p)` — на участке по геометрии; `IsSafe(p)` — на участке и туман оттуда ушёл. Читают мана (`manaRegenHome`), сила тумана (`homeFactor`), туман-шейдер (`_FogHome`: центр, радиус, круг ясности; край `homeEdge` — снаружи круга, во двор не заходит), свеча, мороки, светлячок. Старое поле `safeZone` в сценах игнорируется.
- **Пробуждение дома (К29, К26, 02 §3):** `World3D.HomeAwake` — флаг `prologue.hearth` (искра в очаг) или `prologue.done` (пройден, пропущен F1, миграция v5→v6), или пролог выключен. Пока дом спит, на участке `FogProfile3D.asleepFactor` (сила и вид, ~треть лесной), расход маны — `asleepManaDrain` (доля лесного), мана не растёт, свеча горит, мана на нуле → «морок забирает» с `fade.morok_takes_home`, героиня у `wakePoint` (кровать). Пробуждение: `World3D.AwakenProgress` 0→1 за `awakenSeconds` — круг ясности растёт от центра участка до ограды (механика и шейдер вместе), затем событие `home_awake`. Загрузка с пробуждённым домом — сразу 1.
- `SceneGate3D` — калитка между сценами: триггер, затемнение, загрузка сцены, появление героини у метки `targetSpawn`.
- `DayNight3D` — свет суток. Само время идёт в `GameSession3D`; в HUD — диск `UI.DayDialView3D` (часов текстом нет, 02 §16).
- `NightLook3D` — постобработка ночи (пресеты «лунная» и «тёмная»). `WindowGlow3D` — окна светятся ночью.
- `Bed3D` — сон до утра / ожидание ночи. `Chest3D` — сундук (сложить несённое). `Inventory3D` — «несу» и «в сундуке». `ResourceNode3D` — точка сбора по фазе суток (`ResourceKind3D`: травы, грибы, лунник). `WorldInteractable3D` — «подойди и нажми E».
- `LevelMarker3D` — метка места на сцене (алтарь, место сестры `GhostPlace`, гнездо и т. п.). Используется в `Home`, `Z1_v2test`, `World3D`, `Altar3D` и валидаторах — **не legacy**.
- `CellarHatch3D`, `Ladder3D` — люк в погреб и стремянка дома. `HouseFloors3D` — этажи дома (скрытие верхних, пока героиня внутри).
- `WallCutaway3D` + `CutawayOccluder3D` — прозрачное «окно» в стене, доме и кроне над героиней.

**Мана, туман, свет**
- `Mana3D` — мана героини; расход от силы тумана, восстановление сном и у алтаря.
- `Fog3D` — сила тумана в точке: общая × ночь × местные круги; общая слабеет в `savedKeeperFactor` раз за каждого спасённого Хранителя. Читают мана, HUD, отладка.
- `FogClearing3D` — местный круг тумана (алтарь: слабее; гнездо морока: гуще). Свеча круг не ставит: её островок — пузырь обзора, мана от неё не меняется.
- `FogField3D`, `FogPatch3D`, `FogParticles3D` — вид тумана: поле клочьев вокруг кадра, ручные пятна, общая частица.
- `Candle3D` — свеча героини (клавиша F): островок без тумана, догорает.
- `Altar3D` — алтарь (E): ставит свечу, островок и медленное восстановление маны.
- `Firefly3D` + `FireflyRig3D` — Светлячок: кружит рядом, светит ночью, ману не ест. Клавиша G включает нить домой.
- `GuideThread3D` — нить к дому по NavMesh.
- `FireSpell3D` — дар Огонь (ЛКМ): искра в точку под курсором (`CursorAim3D`: цель на луче → цель в `fireAimStickRadius` от точки на земле → точка на земле, слой Ground; летит с высоты пояса `fireHeight` (над ступнями — низом коллайдера героини, не над её центром) параллельно земле до цели, первой преграды (и склона Ground) или края экрана `fireScreenMargin` — всегда со вспышкой; `fireRange` — запасной предел), стоит маны, развеивает мороков. Корни Земли берут ту же точку на земле (`CursorAim3D.GroundPoint`). При запуске героиня сразу поворачивается к цели (`PlayerController3D.FaceFor`, `fireFaceSeconds`), вспышка запуска — `FxLibrary3D.fireCast`. Цели (морок, алтарь, `ISparkTarget3D`) ловятся широким `WitchcraftProfile3D.fireHitRadius` и важнее преград в том же шаге; гаснет искра о преграду только у самого огонька (`fireObstacleRadius`) — иначе в доме она гасла о кресло и столбы полатей.
- `FxLibrary3D` + префабы в `Prefabs/Isometric3D/FX` — все эффекты; код ставит префабы, вид не собирает. `FxLibrary3D.Fit(go, scale, speed)` — подогнать эффект, снятый под другие числа профиля.

**Мороки**
- `Morok3D` — общее: развеивание, касание отнимает ману. `Anchutka3D`, `AnchutkaRig3D`, `AnchutkaFlock3D` — Анчутки и их гнездо. Строк о мороках на экране нет (02 §16).

**Игрок, камера, ввод**
- `PlayerController3D` — движение героини (ходьба, бег, крадучись). `HeroineVisual3D` (Player) — создаёт модель героини из `defaultPlayerModel` (бывший `PlayerDisguiseVisual3D`, тот же GUID; маскировки в нём нет). `PlayerNoise3D` + `NoiseRing3D` — шум шагов и его кольцо; `NoiseEmitter3D` (Mechanics) — источник шума. **Врагов, слышащих шум, пока нет.** `GroundFollow3D` — шаг по рельефу.
- `CharacterAnimDriver3D` — режим героини/NPC (`Kind.Npc`) → состояние аниматора; `ForcedState` (≥ 0) — состояние задаёт хозяин (дела деда), `MatchSpeedWithoutBody` — подгонять темп шага NPC, которого двигают по transform. `ClothSpring3D` — пружинные кости ткани (профиль задаёт вещь через `SetProfile`; поза привязки ведущих костей — из той сетки, где кость есть).
- **Героиня v2 и одежда (07 §9.1, с 2026-12-04):** `PlayerModel.prefab` → `Characters/HeroineV2Model.prefab`: корень (`CharacterAnimDriver3D`, `HeroineOutfit3D`) → тело `Heroine_Body.fbx` (аниматор `Heroine.controller`, аватар Mixamo, поворот 180°, рост 1,8 м). `HeroineOutfit3D` в Awake одевает комплект `Outfit` (`Resources/Outfit/Outfit_Heroine`): копия FBX вещи (`OutfitItem.model`, витрина — `showcaseModel` при `SetShowcase(true)`) → её кости ищутся на теле по имени, свои кости вещи (`cloak_*`, `skirt_*`, `hat_*`, `bag_0`) переезжают к кости-родителю с тем же именем и уходят, когда на них не висит ни одна вещь. `Wear(item)` / `TakeOff(slot)`: в слоте одна вещь. После смены — зоны тела по `hidesZones` (конец имени материала зоны; спрятанная получает `hiddenZoneMaterial`, шейдер `HiddenZone3D` — не рисуется ни в одном проходе, в силуэт сквозь стены тоже не попадает) и волосы `hairHat`, если на ком-то `hatHair`, иначе `hairFree`. Пружины — `ClothSpring3D` на корне по `OutfitItem.springs`. Контур — `Outfit.outline` (пусто — без контура): дочерний «Outline (контур)» на той же сетке и костях, у тела — без спрятанных зон. Перекраска — `OutfitItem.tint` (× цвет материала). Обе рубахи — отдельные вещи слота Upper; в стартовом комплекте рубаха генератора.
- `CameraSystem3D` — камера; вид берёт из `CameraProfile3D` по полю Place (лес / дом).
- `InputSystem3D` — обёртка над Input System. `HUDController` — пауза (uGUI, собирает `Setup/UISetup3D`, холст 100).
- **HUD на префабах (02 §16, 06 §7.1, 07 §12):** `UI.Hud3D` (вешает `World3D`, в каждой сцене) — холст «HUD (префабы)» (Overlay, `HudProfile3D.sortingOrder`, CanvasScaler по `referenceResolution`, GraphicRaycaster) и элементы из `HudProfile3D`; OnGUI в игре нет (только отладка F1). Префабы блока 3 собирает скрипт визуала и пересохраняет целиком, поэтому кода на них нет: `Hud3D.Spawn<T>` вешает вид, вид (`HudView3D`) находит части **по именам детей из таблицы 07 §12** — это контракт с визуалом; нет части — предупреждение `[HUD]`, вид работает без неё. Старые префабы (`PromptPlate3D`, `Medallion3D`, `PageCard3D`) — со своим компонентом и ссылками-полями. Слои снизу вверх: `LowManaFogView3D` (альфа по мане ниже `FogProfile3D.lowManaFraction`, до `lowManaFogMax`), `DayDialView3D` (Disc под стрелкой рамки: полдень — `dayDialNoonAngle` −90° (на спрайте солнце слева), дальше по часовой — `dayDialDirection`), `QuestView3D`, `ManaView3D` (вне дома и на участке спящего дома; в пробуждённом — `manaHomeShowSeconds` после входа), `CandlesView3D` (запас, горящая тает), `GiftsView3D` (полученные дары по порядку колеса; `_Off` — маны не хватает, вместо строки «Не хватает маны»; точки цены — `costDotThresholds`), `BagHudView3D` («занято/всего», «+N» — `pickupTimes`, отказ — `Flash`; без рисунка содержимого), `Medallion3D` (`Bloom`, `Warm`, `Burn` — конец среза), `SpeechView3D` (`Say` — откуда угодно, реплика переживает смену сцены), плашки `PromptPlates3D`, колесо `GiftWheelView3D`. По вызову: окна `InventoryWindowView3D` + `SlotView3D` (ячеек меньше, чем в `ResourcesProfile3D`, — добавляются из `slot`), `PageCard3D` (`cardSortingOrder`), `EndCard3D` (`endCardSortingOrder`, поверх затемнения). Наборы спрайтов — `giftIcons` (on/off по id дара), `portraits` (по дающему), `resourceIcons` (по `ResourceKind3D`). Элементы вылазки (мана, свечи, дары, сумка) прячутся «дома» (`World3D.IsSafe`) и под карточками. Затемнение (сон, «морок забирает», калитка, конец среза) — `UI.ScreenFade3D`: свой холст `fadeSortingOrder`, живёт между сценами; хозяева (`World3D`, `GameSession3D`, `SliceEnd3D`) пишут `Set(this, alpha, text)`, показан самый тёмный. Подсветка предмета — `World.InteractGlint3D` (`FxLibrary3D.interactGlint`, у низа `FocusBounds`, масштаб — `glint*`). **Новый элемент HUD:** поле префаба в `HudProfile3D` + вид `HudView3D` (имена частей — 07 §12) + строка в `Hud3D.Build` (или `Spawn<T>` по вызову, как окна и карточки). `Telemetry3D` — события (имена по-английски; `BeginSession`/`EndSession`, событие `keeper_saved`). `GameManager3D` — состояние сцены `Loading/Playing/Paused`.

**Стража и маскировки в коде нет:** стелс-страж и старая маскировка удалены по решениям автора Р12/Р13. Маскировка будет собрана заново как дар Превращение ([02](02_GAME_DESIGN.md) §6).

**Редакторный помощник:** `Editor/EditorUtil3D.cs` — пути канон-сцен, слои, `RequireActiveScene`, `IsCanonScene`, папка данных сцены, `AddSceneToBuildSettings`, `EnsureFolder`, `Lit`.

## 4. Профили (ScriptableObject)

Папка: `Assets/Prefabs/Isometric3D/Resources/`. Правило автора (2026-11-22): каждое настраиваемое число — в профиле/инспекторе, не в константе кода. Визуал — в префабах, поведение — в профилях (PIPELINE_RULES → [07_PIPELINE](07_PIPELINE.md)). Профили «живые»: правки в Play mode применяются сразу и остаются (кроме `BalanceProfile3D`, там рабочая копия).

| Ассет | Что управляет |
|---|---|
| `CameraProfile3D` | Вид леса и дома: наклон, дистанция, сдвиг кадра, поворот |
| `FogProfile3D` | Сила тумана, расход маны, зависимость от ночи, `savedKeeperFactor`, участок дома по сценам (`homePlots`) |
| `WitchcraftProfile3D` | Свеча, алтари, Светлячок, искра (Огонь) |
| `MorokiProfile3D` | Мороки (сейчас Анчутки): скорость, радиусы, касание |
| `LightingProfile3D` | Свет и постобработка дня и ночи |
| `CutawayProfile3D` | «Окно» в стенах, домах, кронах |
| `FxLibrary3D` | Только ссылки на FX-префабы (вид — в префабах) |
| `HudProfile3D` | HUD на префабах: ссылки на UI-префабы, холст, плашка подсказки (подъём, сдвиг, клавиша-значок), подсветка предмета, медальон (цветение, тепло), карточки страниц по дару |
| `ClothSpringProfile3D`, `_Capelet`, `_Skirt` | Пружины ткани старой героини: плащ, накидка, юбка |
| `ClothSpringProfile3D_HeroineCloak`, `_HeroineSkirt` | Пружины героини v2: плащ (`cloak_`, свисает в приседе — `hangDown`, бёдра уводят назад) и юбка (`skirt_`, бёдра ведут перед, капсулы ног по реальной ноге) |
| `Outfit/Outfit_Heroine`, `Outfit/Heroine_*` | Комплект и вещи героини v2 (`Outfit`, `OutfitItem`): модели, материалы, зоны, волосы, пружины; `Heroine_ZoneHidden.mat`, `Heroine_Ink.mat` (контур, включён по решению автора 2026-12-04) |
| `BalanceProfile3D` | Игрок: ходьба/бег/крадучись, рельеф; шум шагов; сутки и скорости часов F10; переходы (`arrivalGrace`, `travelFade`); мана (дом/день/ночь). Поля стража и маскировки удалены (их значения — в журнале чистки, раздел D) |

Правки баланса вживую — F8.

Мелкие настройки одного объекта — полями компонента в инспекторе (`Ladder3D`, `CellarHatch3D` — ключи подсказок, `Bed3D` и `Altar3D` — ключи в коде; `HouseFloors3D`, `ResourceNode3D`, `CharacterAnimDriver3D`, `CameraSystem3D.yawAngle`).
Пока в коде (осознанно): подписи и их время на экране — до переделки HUD; ценность и цвета ресурсов (`ResourceKind3D`) — телеметрия и будущие префабы; геометрия дома и константы сборщиков — «замороженный чертёж» (§6).

## 5. Редакторные инструменты (меню `StealthCastle/3D/…`)

**Защита канона:** `World/Build Home Scene` перед пересборкой спрашивает подтверждение и сцену не удаляет; меню пересборки Z1 и команды `ZoneArt3D` удалены; валидаторы, одевание дома и люк работают только на своих сценах (`EditorUtil3D.RequireActiveScene`).

- **Дом:** `World/Build Home Scene`, `World/Open Home and Play`, `World/Validate House (open scene)` (`HouseValidator3D`); `Home/Dress Stump House (open scene)`, `Home/Dressing: Forget Scene Edits (re-place from asset)`, `Home/Install Cellar Hatch (open scene)`. Классы: `HomeScene3DBuilder`, `HomeStump3D`, `HomeDressing3D` (по ассету `Prefabs/Isometric3D/HomeDressing.asset`), `CellarHatchInstall3D`.
- **Зона:** `World/Validate Zone (open scene)` (`ZoneValidator3D`). Помощники: `WorldGround3D` (Terrain), `WorldNature3D`, `QuaterniusKit3D` (`Art/Setup Quaternius Materials`).
- **Контур:** `WorldInk3D` (`World/Ink Outline: Nature Prefabs + Open Scene`, `…Migrate to Child Objects (shadows)`), `WorldInkAudit3D` (`World/Ink Outline: Audit Scene Duplicates (open scene)`).
- **Реквизит:** `FurnitureProps3D` (`Props/Build Furniture (Blender)`, `Recalc Furniture Colliders`, `Furniture Ink Color = House Ink`, `Preview Furniture (Blender)`).
- **FX:** `FxPrefabs3D` (`FX/Create Missing FX Prefabs` — только недостающие, правки не затирает), `FxPrefabs3D_Flames` (`FX/Attach Flames to Prop Flame Points`), `FxPrefabs3D_More`.
- **Персонажи:** `CharacterModels3D` (`Characters/Apply Mannequins`, `Use Capsules`, `Use Mannequins`, `Build Hunyuan Heroine on Mannequin`); `HeroineV2Build3D` (`Characters/Heroine v2: Build Outfit + Model (into PlayerModel)` — ассеты вещей, комплекта и пружин создаются один раз, правки не затирает; префаб модели пересобирается; `Heroine v2: Use Old Heroine (rollback)` / `Use Heroine v2` — какая модель активна в `PlayerModel`). Импорт FBX героини v2 настраивает проба визуала (`HeroineV2Probe.ConfigureImport`). Лешего `Apply Mannequins` не трогает: его префаб, аватар и `Leshy.controller` (`Idle_Loop` / `Walk_Loop`) правит визуал (07 §9). Пересборка — только `Characters/Rebuild Leshy (overwrites prefab!)` с подтверждением: затрёт правки визуала.
- **Арт-утилиты:** `Art/Apply Wall Cut Shader to Materials` (`OccluderMaterials3D`), `Art/Setup Player Silhouette` (`RenderSetup3D`), `Art/Regenerate Wall Meshes` (`WallBlocks3D`, `WallBlock3DEditor`), `GrassTufts3D`, `MiniJson3D`.
- **Запись:** `Start Recording` / `Stop Recording` (`GameplayRecorder3D`).

## 6. Остаточный долг

Роглайт, Hub, Meta, стражи, лаборатории, старые дома, `HouseKit3D`, `WorldScene3DBuilder`, `ZoneScene3DBuilder` удалены (71 скрипт, [04_CLEANUP_LOG](_audit/04_CLEANUP_LOG.md)). Осталось:
- **`Assets/Legacy_2D`:** старые 2D-прототипы, оставлены, компилируются.
- **Долг именования («Spirit») закрыт** (2026-12-04): в коде — `LevelMarker3D.Kind.KeeperPlace`, `protectedFromMoroki` (старые имена — только в `[FormerlySerializedAs]` и миграции сохранений); ассеты переименованы визуалом в `Leshy*`, пути в `CharacterModels3D` новые.
- **Не сделано в HUD:** сердцебиение при малой мане (02 §16 п. 2 — звука нет), подсказка клавиш при первом знакомстве у элемента (п. 12 — пока репликой), пауза — uGUI из кода (`UISetup3D`).
- **Замороженный чертёж** (решение автора 2026-11-30): геометрия дома в `HomeStump3D` и константы сборщиков `HomeScene3DBuilder`, `WorldGround3D`, `WorldNature3D` остаются в коде и в ассеты не переносятся. Почему: `Home` — канон и правится руками, а этот код работает только при пересборке, которая нужна редко и только с подтверждением. Вернёмся, если автор решит снова строить дом сборщиком. В шапке каждого файла — пометка.

## 7. Правила работы

- **Общий редактор Unity:** несколько сессий работают в одном редакторе. Перед Play и сменой сцены проверить, что редактор не занят.
- **Не коммитить**, пока автор не скажет. **Одна задача — стоп.** Беречь токены: крупное сначала разбить.
- **Языки:** ответы и тексты в игре и в отладке — по-русски. Логи, ключи телеметрии, имена в коде — по-английски.
- **Никаких настроек в коде:** см. раздел 4. **Визуал — в префабах:** сборщики сцен ставят префабы через `PrefabUtility.InstantiatePrefab` и не меняют их вид.
- **Каноничные сцены (`Home`, `Z1_v2test`) правятся на месте;** не пересобирать, не стирать ручные правки. Заменённые модели не удаляются — архив по правилам [07_PIPELINE](07_PIPELINE.md).
- **Unity CLI:** `unity command eval / eval_file / start / stop / recompile / console get` с `--project-path`. Компиляция завершена, когда `EditorApplication.isCompiling` и `isUpdating` равны `False`. Клавиатура не доходит до игры, пока редактор в фоне: тесты — вызовом методов. Тестовые объекты в eval — только в `EditorSceneManager.NewPreviewScene()`: любой `new GameObject` в режиме редактора попадает в открытую сцену и делает её изменённой.
- **Blender:** 5.2, живой MCP на `localhost:9876`, клиент `Tools/Blender/bl.py`.

## 8. Отладка и клавиши

Отладочная панель — `Testing/DebugPanel3D` (редактор и development-сборки); горячие клавиши работают и при скрытой панели. Режим бога (F2) и F3–F6 (роглайт) удалены.

| Клавиша | Действие |
|---|---|
| F1 | показать / скрыть панель; «Пропустить пролог» (К27) — Огонь, свечи Рябины, калитка открыта |
| F7 | домой к кровати без потерь |
| F1 → «На порог Бора» | героиня на пороге — сценка конца среза (К28); «Сбросить «срез пройден»» — показать снова |
| F8 | окно баланса (ползунки профиля, сохранение в ассет) |
| F9 | день / ночь |
| F10 | скорость часов |

В панели F1 есть кнопка «Спасти Хранителя» (`SaveKeeper()`).
Игровые клавиши (не отладка): F — свеча, G — нить к Светлячку/дому, E — взаимодействие, ЛКМ — искра; крадучись — действие `Crouch` в Input Actions; смена дара — действие `SwitchGift` (Q): коротко — предыдущий дар, зажать — колесо даров; сумка — действие `Bag` (Tab).
