# Аудит кода: рантайм (Assets/Scripts/Isometric3D, без Editor)

Дата: 2026-11-30. Этап 3a. Только чтение: код, сцены, ассеты не менялись.
База: docs/README, GLOSSARY, 02_GAME_DESIGN, 08_TECH, _audit/01 §0; `Temp/code_graph.tsv`; проверка GUID скриптов в `Isometric3D_Home.unity` и `Isometric3D_Z1_v2test.unity` (дальше — «канон»).

Вердикты: **KEEP** — нужен срезу как есть · **SURGERY** — оставить, вырезать legacy (что именно — в строке) · **CUT** — удалить · **DECIDE** — решает автор.
Итого 110 файлов: KEEP 50 · SURGERY 15 · CUT 37 (7 590 строк) · DECIDE 8 (2 216 строк).

Важные факты по канону (по GUID):
- `EnemyAI3D`, `Monster3D`, `VisionCone3D`, `QuestBoard3D`, `LevelGenerator3D` — **0 экземпляров** в Home и Z1_v2test.
- `DisguisableProp3D` есть только на `Prefabs/Isometric3D/Kit/{Barrel,Crate,Keg,Sack,Table}` — в каноне **ни одного** предмета для маскировки.
- `DisguiseSystem3D` + `PlayerDisguiseVisual3D` стоят на героине в обеих сценах. `PlayerDisguiseVisual3D.defaultPlayerModel` → `PlayerModel.prefab` → `HeroineHunyuanBodyModel` (на нём `CharacterAnimDriver3D`, `ClothSpring3D`). Модель героини держит компонент маскировки.
- `UISetup3D`, `GameManager3D`, `InputSystem3D`, `CameraSystem3D`, `World3D`, `DayNight3D`, `Mana3D`, `Inventory3D`, `Firefly3D`, `NoiseEmitter3D` стоят в обеих сценах; в v2test: 4 `AnchutkaFlock3D`, 19 `ResourceNode3D` (kind 0/1/2, «Светлячков» нет), 255 `CutawayOccluder3D`.

## 1. Вердикты по файлам

### Core
| Файл | Вердикт | Причина |
|---|---|---|
| ArtifactData3D | CUT | Артефакты роглайта (верстак хаба) |
| BalanceProfile3D | SURGERY | Убрать кривую сложности :93-134, `overrideGuards`+поля стража :15-26, «Аркада» в `ApplyTempo` :190-195, мёртвое `fireflyDrain` :88. Блоки зрения/подозрения :28-49 и формы :64-69 — вместе с DECIDE по стражу/маскировке |
| Bootstrap3D | CUT | Не стоит ни в одной сцене; генерирует уровень роглайта |
| CameraProfile3D | KEEP | Профиль камеры (лес/дом) |
| CameraSystem3D | SURGERY | Убрать общий план уровня (:45-47, :55-95, :254-266), `HandleInputDebug` :228-246, `ZoomIn/Out` :369-380, переключение проекции :395-408 |
| CharacterVisualProfile3D | CUT | Читает только VisualLab3D; ассета нет |
| GameManager3D | SURGERY | Остаётся синглтон, панель F1 (:81), `ReloadActiveScene`, `ReapplyBalance` (только игрок + World3D). Убрать всё про забег/хаб/уровни: поля :19-33, `Run` :61, `MaxUnlockedLevel`, :104-132, ветки :156-177, :185-198, :268-279, `StartNewGame`…`GameOver` (:284-481), `LevelIntro`/`AddDebugLoot` (:514-560), `RestartLevel/NextLevel/ReturnToMenu` (:575-605). Оставить :486-508, :563-573 (без Meta/генератора), пауза :610-629 — по желанию |
| GroundFollow3D | KEEP | Ходьба по рельефу |
| InputSystem3D | KEEP | Обёртка Input System (мелочь: `SetTestOverride` для лаборатории можно убрать) |
| RunPhase3D | CUT | Нигде не используется |
| Telemetry3D | SURGERY | `BeginRun(seed, artifact, progress, player)` → сессия без Meta/артефакта; убрать `LevelStats`, `BeginLevel/EndLevel`, `Count*`, `PieceAt`, `Sample` (:34-41, :99-141, :178-197, :228-252), поля формы/апгрейдов (:68-94), `TestRun3D` (:90). `DetectionCause3D` (:13) уходит вместе со стражем |

### Enemies (стелс-страж) — все DECIDE
| Файл | Вердикт | Причина |
|---|---|---|
| EnemyAI3D | DECIDE | В каноне 0 шт. Либо CUT, либо архив как основа для Лиха (зрение по высоте, подозрение). Содержит `SilentKill` :1050, `isSpirit` :64 |
| SuspicionIndicator3D | DECIDE | Следует за EnemyAI3D |
| SuspicionIndicatorRig3D | DECIDE | Следует за EnemyAI3D (+ `FxPrefabs3D_More:280`) |
| VisionCone3D | DECIDE | Следует за EnemyAI3D |

### Hub, Meta — все CUT
| Файл | Вердикт | Причина |
|---|---|---|
| Hub/HubController3D, HubStation3D, HubUI3D | CUT | Логово роглайта |
| Meta/Loadout3D, MetaConfig3D, MetaProgress3D, RunState3D (+`RunReport3D`) | CUT | Мета-прогресс роглайта |

### Mechanics
| Файл | Вердикт | Причина |
|---|---|---|
| DisguisableProp3D | DECIDE | Дар Превращение не в срезе; в каноне 0 предметов |
| DisguiseSystem3D | DECIDE (→SURGERY) | Если оставить: убрать погоню/кладовые `CanTransform` :224-240, :395 (`EnemyAI3D.AnyChasing`, `Closet3D`), закрыть даром + цена маны. **Нельзя просто выключить**: `OnDisable` :120-126 выключает весь ввод |
| NoiseEmitter3D | KEEP | Шина шума (на будущее: Сова, Лихо). Сейчас никто не слушает |
| NoiseReceiver3D | DECIDE | Только на `Kit/Guard.prefab` |

### Player
| Файл | Вердикт | Причина |
|---|---|---|
| CharacterAnimDriver3D | SURGERY | Убрать `Kind.Guard`, `guard`, `GuardState` (:159, :180, :207, :258-269), если страж уходит |
| ClothSpring3D, ClothSpringProfile3D | KEEP | На модели героини (Hunyuan). Р11: героиню переделывают — пересмотреть потом |
| NoiseRing3D | KEEP | Кольцо шума (вид в префабе) |
| PlayerController3D | KEEP | Мелкая чистка: `isoYScale` :27, `groundCheck*` :31-33/:104-124/:246-258, `IsFacingObject` не используются |
| PlayerDisguiseVisual3D | SURGERY | Это хозяин модели героини (:35-58) — оставить. Маскировочная часть (:82-209, рантайм-меш :120-121) — по DECIDE маскировки; лучше отдельный `HeroineModel3D` |
| PlayerNoise3D | KEEP | Шум шагов (✅ в 02) |

### Setup
| Файл | Вердикт | Причина |
|---|---|---|
| InputActionsSetup3D | CUT | Не в сценах; ассет ввода есть |
| SceneSetup3D | CUT | Не в сценах; примитивы + `new Material` |
| UISetup3D | SURGERY | Стоит в каноне. Убрать панели забега (`CreateLootPanel`, `CreateGameOverPanel`, `CreateVictoryPanel`, `CreateArtifactPanel`, `CreateIntroHint`, :95-102). Цель — HUD-префаб вместо сборки UI в коде |

### Testing
| Файл | Вердикт | Причина |
|---|---|---|
| BalanceLab3D, ClothSpringLab3D, LocomotionLab3D, VisualLab3D | CUT | Лаборатории (08 §6). LocomotionLab — оставить в архиве, если будут перемерять клипы под новую героиню |
| DebugPanel3D | SURGERY | Убрать ветку «не в мире»: F3-F6 :31-38, `SkipLevel/RestartLevel/GoHome/AddLoot` :126-173, сетку проходимости :175-252, GUI :294-299/:314-320/:336-341, ползунки стража :401-438, «Аркада» :444, форма :452-458 (по DECIDE), уровневую телеметрию :550-558. `SaveSpirit` → «Спасти Хранителя» |

### UI
| Файл | Вердикт | Причина |
|---|---|---|
| HUDController | SURGERY | Убрать добычу (`BindLootText` :68, `UpdateLoot` :166), вступление (:91-113), артефакт (:115, :300-330), поимку/победу (:77-87, :226-276), `UpdateLevelInfo` :178. `LevelText` оставить — его заняли часы суток (DayNight3D:154) |

### Utils — все CUT
| Файл | Вердикт | Причина |
|---|---|---|
| FaceCamera3D | CUT | Только в кусках `Pieces/P16-P19` и legacy-билдерах |
| MathUtils, PhysicsUtils3D, PoolSystem | CUT | 0 ссылок во всём проекте |

### World
| Файл | Вердикт | Причина |
|---|---|---|
| Altar3D | KEEP | Алтарь (гашение — случайный шанс, 🟡 по 02) |
| Anchutka3D, AnchutkaFlock3D, AnchutkaRig3D, Morok3D, MorokNotes, MorokiProfile3D | KEEP | Мороки среза |
| Bed3D, Chest3D, CellarHatch3D, Ladder3D, HouseFloors3D, SceneGate3D, WorldInteractable3D, LevelMarker3D | KEEP | Дом, переходы, метки (LevelMarker — переименования, §6) |
| Candle3D, Firefly3D, FireflyRig3D, GuideThread3D | KEEP | Свет и проводник |
| Closet3D | CUT | Кладовые роглайта (после правки DisguiseSystem3D:235-240) |
| ConnectionPoint3D, ExitSign3D, GenerationRules3D, LevelExit3D, LevelGenerator3D, LevelPiece3D, PieceData3D, PieceDataHolder3D, SpawnPoint3D, TestRun3D, WalkabilityCheck3D, LootChest3D | CUT | Роглайт-стек (08 §6) |
| CutawayOccluder3D, CutawayProfile3D, WallCutaway3D, WallBlock3D, WallMeshLibrary3D | KEEP | Окно в стенах/кронах; WallBlock3D — 3 шт. в Home |
| DayNight3D | KEEP | Часы и свет (мелочь: подмена панели «Уровень» :71-74) |
| FireSpell3D | SURGERY | Убрать ветку стража :137-138 и `Dispel(EnemyAI3D)` :146-154 (`SilentKill`) |
| Fog3D, FogClearing3D, FogField3D, FogParticles3D, FogPatch3D, FogProfile3D | KEEP | Туман (переименование `savedSpiritFactor`, §6) |
| FxAutoDestroy3D, FxFire3D, FxLight3D, FxProjectile3D | KEEP | FX-компоненты префабов |
| FxLibrary3D | SURGERY | Ссылки `visionCone`, `suspicionIndicator`, `propHighlight` (:42-50) — по DECIDE стража/маскировки |
| GameSession3D | SURGERY | Убрать `Coins`, `DayQuest/NightQuest`, `QuestSave/Pack/Unpack`, мёртвое `FireflyOn` (:62-65, :313-321, :334-338, :365-369, :407-411, :462-465, :480-488), миграцию v1 с «Firefly» :429-435. `SpiritsSaved` → `KeepersSaved` |
| Inventory3D | SURGERY | Убрать монеты :20-28, строку «Монеты/Задания» :143-146, `NearestMonsterDistance` :59/:119-129 |
| LightingProfile3D, WitchcraftProfile3D | KEEP | Профили |
| Mana3D | KEEP | Мана, «морок забирает» |
| Monster3D | CUT | Расписание стража «ночью/всегда» (W3); в каноне 0 |
| NightLook3D | KEEP | Пресеты ночи (но Volume строится в коде, §5) |
| PatrolRoute3D | DECIDE | Следует за EnemyAI3D; держат `ZoneValidator3D:70`, `ZoneArt3D:797` |
| QuestBoard3D | CUT | Доски нет (02 §12); в каноне 0; `HomeScene3DBuilder:77` |
| ResourceKind3D | SURGERY | Убрать `Firefly`/«Светлячки» (:6, :17, :20); ценность и цвета — в профиль (§4). Индексы 0-2 в сцене не меняются |
| ResourceNode3D | KEEP | Сбор по фазе суток |
| WalkabilityGrid3D | CUT | Нужен только `DefaultObstacleMask()` для `HouseValidator3D:37` — перенести туда |
| WindowGlow3D | KEEP | Окна ночью |
| World3D | SURGERY | Убрать стражей и монстров (:16, :44, :68-73, :77-79, :100-104, :112-113, :118-123, :133-144, :225-228), «поимку» `HandleCaught` :169-183, `Meta.MetaProgress3D` в `BeginRun` :63; затемнение `Blackout`/`OnGUI` :233-285 дублирует GameSession3D |

## 2. Распутывание (порядок без ошибок компиляции)

Шаг 0 — редактор (пересекается с 03b). Текущие инструменты держатся за legacy-хелперы:
`PieceAuthoring3D.EnsureFolder/LayerOrDefault` (18 вызовов), `LevelPieces3DBuilder.AddSceneToBuildSettings/SetField/BuildAssets.Lit`, `LevelKit3D.Find` (`FloorFor(PieceData3D.Tag)`).
→ вынести в новый редакторный утиль (~150 строк), поправить `HomeStump3D`, `HomeScene3DBuilder` (:55, :62 `LevelGenerator3D`, :77 `QuestBoard3D`, :122, :164), `GeneratedArt3D` (:94, :357-362 `LootChest3D`), `ZoneArt3D:80`, `HouseValidator3D:37`. Legacy-редакторы удалить пачкой (список 08 §6 + `TestScene3DBuilder`, `RoomGym3DBuilder`, `HubScene3DBuilder`, `BalanceLab/VisualLabSceneBuilder`, `LayoutBatchCheck3D`, `TestRun3DLauncher`).
`WorldScene3DBuilder`/`ZoneScene3DBuilder` ссылаются на `LevelGenerator3D`, `Monster3D`, `EnemyAI3D`, `PatrolRoute3D` — удалить или вырезать вместе с ними.

Шаг 1 — хабы рантайма (до удаления CUT):
| Хаб | Что вырезать | Строк |
|---|---|---|
| GameManager3D | Meta.*, `LevelGenerator3D`, `LevelExit3D`, хаб, уровни, вступление, победа/поимка, добыча (§1) | ~500 удалить, ~30 правок |
| Telemetry3D | `ArtifactData3D`, `MetaProgress3D`, `TestRun3D`, `LevelGenerator3D`, `LevelPiece3D`, `LevelExit3D`, уровни, сэмплер формы | ~150 + вызовы: World3D:63, GameManager3D (6 мест) |
| DebugPanel3D | `HubController3D`, `LevelGenerator3D`, `LevelPiece3D`, `LevelExit3D`, `WalkabilityCheck/Grid3D`, `TestRun3D`, `MetaProgress3D` | ~250 |
| World3D | `Monster3D`, `MetaProgress3D`; при CUT стража — `EnemyAI3D` | ~70 |
| GameSession3D | `QuestBoard3D.Quest`, монеты (+ `SaveVersion` 3) | ~60 |
| Inventory3D | `Monster3D`, `QuestBoard3D`, монеты | ~30 |
| FireSpell3D | `Monster3D` (+ `EnemyAI3D`) | ~12 |
| DisguiseSystem3D | `Closet3D` (+ `EnemyAI3D.AnyChasing`) | ~20 |
| BalanceProfile3D | кривая сложности (держит только LevelGenerator3D) | ~45 |

Шаг 2 — удалить CUT пачкой: Hub/*, Meta/*, `ArtifactData3D`, `RunPhase3D`, `Bootstrap3D`, `CharacterVisualProfile3D`, Setup/{SceneSetup3D, InputActionsSetup3D}, Testing/{BalanceLab3D, ClothSpringLab3D, LocomotionLab3D, VisualLab3D}, Utils/*, World/{роглайт-стек, Closet3D, LootChest3D, Monster3D, QuestBoard3D, WalkabilityGrid3D}. Префабы `Pieces/*`, `Kit/{Guard, Chest, LevelExit, PlayerSpawn}`, `Artifacts/*`, `MetaConfig3D.asset` — в архив (02_ASSETS).

Шаг 3 — по решению DECIDE (страж): если CUT — ещё `CharacterAnimDriver3D` (~25), `BalanceProfile3D` поля стража (~40), `DebugPanel3D` ползунки (~40), `FxLibrary3D` (~6), `FxPrefabs3D_More:23-24,280`, `CharacterModels3D:542`, `ZoneValidator3D:70`, `ZoneArt3D:797`, `EnemyAI3DEditor`, `PatrolRoute3DEditor`.

Шаг 4 — необязательно для компиляции: `UISetup3D` + `HUDController` (~400) — убрать панели забега.

Итого правок в хабах ~1 200 строк (из них ~1 000 — удаление), ~7 600 строк CUT, до ~2 200 — DECIDE.

## 3. Расхождения с 02_GAME_DESIGN

1. **Огонь «убивает» стража.** `FireSpell3D:137-138` → `Dispel` :146-154 → `EnemyAI3D.SilentKill()` (:1050: `SetActive(false)`). В дизайне убийства нет, бой только с мороками. Стражей в каноне нет — ветка мёртвая, но учит неверному.
2. **Маскировка с начала игры, без маны.** `DisguiseSystem3D` на героине в обеих сценах; `CanTransform` :224-233 проверяет только погоню и откат. В каноне нет ни одного `DisguisableProp3D` → функция мёртвая, но каждое E вне интерактива даёт отказ «Рядом нет предметов» в HUD (:150-166, :242-252; HUDController :195-197) и событие `form_denied`. Свеча, искра и Светлячок гаснут «в форме» (Candle3D:63, FireSpell3D:53, Firefly3D:126).
3. **Второй проигрыш — «поимка».** `World3D.HandleCaught` :169-183 подписан как `EnemyAI3D.CatchHandler` :79; запасной путь `GameManager3D.GameOver` (EnemyAI3D:469). По 02 §11 проигрыш один.
4. **Доска, монеты, «Светлячки».** `QuestBoard3D` в каноне нет, но `GameSession3D` хранит монеты и два задания (:62-64), HUD всегда пишет «Монеты: 0» (Inventory3D:145) — в дизайне монет нет. `ResourceKind3D.Firefly` = «Светлячки» (:6, :17) путается со Светлячком; в v2test таких точек нет; миграция v1 считает «Firefly*» ночным ресурсом (GameSession3D:432).
5. **Стражи в каноне:** `EnemyAI3D`/`Monster3D` — 0 в Home и Z1_v2test. Но World3D, FireSpell3D, DisguiseSystem3D, CharacterAnimDriver3D, Telemetry3D, DebugPanel3D держат их код. Анчутки не слышат шум и не видят пригнувшуюся героиню → крадучись, шум и кольцо шума (✅ в 02 §10) в срезе ни на что не влияют.
6. **SpiritsSaved.** `GameSession3D.SpiritsSaved` (:50-59) = спасённые Хранители, растёт только кнопкой F1 (DebugPanel3D:78-83, :307). `Fog3D.Global` :15 = `baseStrength·savedSpiritFactor^n`; подсказка `FogProfile3D:20-21` считает «7 духов», в дизайне 3 Хранителя (или 6 шагов — открыто). Имя нарушает словарь.
7. **Светлячок.** 02 §4: «уводит героиню домой» ✅ — в коде только текст в `World3D.MorokTakes` :195, Светлячок в переходе не участвует. «Ведьмино зрение» — свет у героини ночью (Firefly3D:97, :175) — в 02 не описан. Мёртвое состояние `FireflyOn`/`SwitchedOn` (Firefly3D:30, GameSession3D:65, комментарий «(F)»). Ману не ест ✓, туман не разгоняет ✓.
8. **Прочее:**
   - Режим бога (F2) влияет только на поимку стражем (EnemyAI3D:459) — от касаний мороков не защищает; в срезе бесполезен.
   - Калитка дома ведёт в legacy `Isometric3D_Z1` (Home.unity:34601) — известно (08 §2).
   - 08_TECH §3: «FogClearing3D (алтарь, свеча: слабее)» — свеча круга тумана не ставит (верно по 02 §4); ошибка в 08.
   - Огонь доступен сразу, без пролога (известно, ❌ в 02).
   - Мир пишет телеметрию как «забег» уровня 0 и грузит `MetaProgress3D.Current` (World3D:63).
   - `PlayerNoise3D` шумит только в `GameManager3D.GameState.Playing` (:70-74) — скрытая связь со старым менеджером.
   - Свеча (F) и Светлячок (G) читают `Keyboard.current` напрямую (Candle3D:61, Firefly3D:118) мимо `InputSystem3D`: нет геймпада и переназначения.

## 4. Настройки в коде (KEEP/SURGERY)

| Файл:строка | Значение | Куда |
|---|---|---|
| CameraSystem3D:182, :389 | рыскание камеры `45°` | CameraProfile3D.View (yaw) |
| GameSession3D:19 | скорости часов `{1,10,60}` | BalanceProfile3D (отладка суток) |
| GameSession3D:216 | `TravelFade 0.35 с` | профиль переходов (BalanceProfile3D «Переходы») |
| GameSession3D:297, World3D:279 | цвет подписи затемнения `(0.9,0.88,0.8)`, шрифт `H/24` | UI-префаб затемнения |
| Mana3D:45 | ночная регенерация вне дома `0` | BalanceProfile3D (`manaRegenNight`) |
| FireSpell3D:76 | вынос искры `0.4 м` | WitchcraftProfile3D (fire*) |
| FireSpell3D:163; Candle3D:160; MorokNotes:26; Inventory3D:141 | время подписей `2.5/3/1.6/1.5 с` | HUD-профиль |
| Firefly3D:78 | высота появления `2 м` | LightingProfile3D.Firefly |
| Firefly3D:142 | провал `×0.35`, частота `3` | LightingProfile3D.Firefly (lowMana*) |
| Firefly3D:153-154 | мин. размер `0.3/0.4`, пульс ореола `5 Гц` | LightingProfile3D.Firefly |
| Firefly3D:160, :165, :170 | покачивание `0.15 м·2.1 Гц`, `0.2 м·3 Гц` | LightingProfile3D.Firefly |
| Anchutka3D:43 | разброс радиуса `±0.5 м` | MorokiProfile3D.anchutka |
| Anchutka3D:71, :74 | мин. радиус `0.5`, отход `dash×0.6`, догон `orbit×1.6` | MorokiProfile3D.anchutka |
| Anchutka3D:113, :117 | частота покачивания `3`, поворот `10` | MorokiProfile3D.anchutka |
| Anchutka3D:154 | исчезновение `2 с` | MorokiProfile3D / префаб FX |
| ResourceKind3D:23 | ценность ночного `3`, дневного `1` | профиль ресурсов (новый) |
| ResourceKind3D:27-30 | цвета ресурсов | префабы точек сбора |
| ResourceNode3D:68 | частота пульса `4` | поле рядом с `pulse` |
| WindowGlow3D:34, :50 | фаза `1.7`, частоты `3.1/1.3/0.7` | LightingProfile3D.windows |
| WallCutaway3D:171-177 | зонды `0.28/0.15/0.6/1.6/0.2 м` | CutawayProfile3D |
| WallCutaway3D:201, :403, :421 | `0.15 м`, расширение `0.7 м`, поиск `0.5 с` | CutawayProfile3D |
| CharacterAnimDriver3D:230-231 | порог телепорта `30 м/с`, сглаживание `12` | поля компонента |
| PlayerDisguiseVisual3D:27, :174, :184 | «хлоп» `0.35 с`, дрожь `0.05·1.3/1.7`, сплющивание `0.25/0.45` | BalanceProfile3D (форма) — по DECIDE |
| DisguiseSystem3D:86, :199 | отказ `1.5 с`, захват курсора `60 px` | там же — по DECIDE |
| Ladder3D:26, :35; CellarHatch3D:40 | `heightRange 1.2`, подъём `0.9 м` | поля компонентов |
| HouseFloors3D:87 | допуски `0.4/0.5 м` | поля `HouseFloors3D` |
| GroundFollow3D:181-183, :234 | запасные `30°/0.75/2`, клэмп `±30 м/с` | убрать запасные (профиль есть) |
| FogParticles3D:64, :80 | ветер `×0.7-1.3`, старт жизни `0.25-0.95` | FogProfile3D |
| BalanceProfile3D:186-194 | литералы темпов «Стелс/Аркада» | удалить (значения уже в ассете) |
| GuideThread3D:205 | текстура `256×64` | см. §5 |

## 5. Визуал в коде (KEEP/SURGERY)

- `NightLook3D:74-85` — `new GameObject` + `AddComponent<Volume>` + `CreateInstance<VolumeProfile>` (постобработка ночи). → Volume-префаб, значения остаются в LightingProfile3D.
- `GuideThread3D:205-230` — текстура нити рисуется в коде (`new Texture2D`). → текстура-ассет. (`new Mesh` :51 — живая лента, допустимо.)
- `WindowGlow3D:33` — `EnableKeyword("_EMISSION")` на **общем** материале в рантайме. → включить в материале.
- `PlayerDisguiseVisual3D:120-121` — `AddComponent<MeshFilter/MeshRenderer>` (копия пропа) — по DECIDE маскировки.
- `UISetup3D` (весь файл) — HUD собирается в коде (Canvas, Image, TMP). → HUD-префаб.
- OnGUI-оверлеи вместо uGUI: Mana3D:89-120, Inventory3D:131-148, MorokNotes:24-36, WorldInteractable3D:48-61, World3D:270-285, GameSession3D:284-304 (+`new Texture2D` 1×1).
- Логика, не вид (допустимо, но хрупко): World3D:51-56 добавляет FogField3D/Candle3D/FireSpell3D/Altar3D в рантайме; Altar3D:84-86 (`FogClearing3D`); AnchutkaFlock3D:59-62 (бесёнок = `new GameObject` + компонент, вид из префаба — лучше префаб бесёнка); MorokNotes:17-18.
- Чисто: Candle3D, Firefly3D, FireSpell3D, Altar3D, Anchutka3D, PlayerNoise3D берут вид из префабов через FxLibrary3D.
- Нарушения в CUT-файлах (уйдут сами): SceneSetup3D:194-418, VisualLab3D:179-825, LevelGenerator3D:919-927, WalkabilityGrid3D:335-336, LootChest3D:67, LevelExit3D:85.

## 6. Долг именования (GLOSSARY)

| Где | Сейчас | Цель |
|---|---|---|
| GameSession3D:51-57, :336, :367, :409, :466 | `SpiritsSaved`, `SaveSpirit()`, json `spiritsSaved`, событие `spirit_saved` | `KeepersSaved`, `SaveKeeper()`, `keepersSaved` (миграция, SaveVersion 3), `keeper_saved` |
| FogProfile3D:20-22 | `savedSpiritFactor`, «дух леса», «7 духов» | `savedKeeperFactor` (`[FormerlySerializedAs]`), «Хранитель леса» |
| FogProfile3D:69 | «зрение духа» | «зрение морока» |
| Fog3D:6-15, Mana3D:6-9 | «спасённые духи», «светлячок тратит» | «Хранители»; убрать устаревшее про ману Светлячка |
| DebugPanel3D:77-93, :307, :416-418, :461 | «Спасти духа», «Духов спасено», «Глаза духа», «стража» | «Спасти Хранителя», «Хранителей спасено»; ползунки стража — по DECIDE |
| BalanceProfile3D:29-30, :73, :83 | `spiritEyeHeight`, `guardEyeHeight`, «дух застрянет», «духи не караулят» | по DECIDE: удалить или `morokEyeHeight`; тексты → «мороки» |
| EnemyAI3D:64, :188-189 | `isSpirit`/`IsSpirit` | по DECIDE: удалить или `isTallMorok` |
| LevelMarker3D:13, :20 | `Kind.SpiritPlace`, `protectedFromSpirits`, «духи держатся» | `KeeperPlace`, `protectedFromMoroki` (`[FormerlySerializedAs]`; enum по индексу — безопасно) |
| World3D:35, :74-75, :118; GameManager3D:572 | «духи её не замечают», «духам сцены» | «мороки» |
| ResourceKind3D:6, :17 | `Firefly` / «Светлячки» | удалить (или новое имя ресурса через словарь) |
| CharacterAnimDriver3D:159; Telemetry3D:111-123; BalanceProfile3D:15, :108; FxLibrary3D:42-46 | `Guard`, «стражи» (запрещено словарём) | удалить вместе со стражем или `LegacyGuard` |
| Firefly3D:8 | «дух-проводник» | «дух-хранитель рода, проводник» |

## 7. Чего нет для среза

| Система | Куда встаёт |
|---|---|
| Задания (данные, журнал, прогресс, сохранение) | `QuestData3D` (ScriptableObject) + состояние в GameSession3D (вместо `DayQuest/NightQuest`) + строка HUD |
| Хранитель Леший: разговор, состояния «потерян → в себе», «спасён» | `Keeper3D : WorldInteractable3D` на `LevelMarker3D.Kind.SpiritPlace`; «спасён» → `GameSession3D.SaveKeeper()` → `Fog3D.Global` |
| «Кружение» и «вернуть имя» (задания Лешего) | Открыто в 02 §12; действие героини + флаги в GameSession3D |
| Приют у спасённого Хранителя (нет тумана + рост маны) | `FogClearing3D` + реген маны (сейчас реген только в Altar3D:108) — общий компонент |
| Подсказка/диалог (Хранитель подсказывает страницу) | Диалогового UI нет вовсе; нужен минимальный uGUI-префаб (русский текст) |
| Страница гримуара → дар сразу | `GrimoirePage3D` (подбор) → список открытых даров в GameSession3D |
| Реестр даров и их открытие | Нет; `FireSpell3D` работает всегда. Нужен `Gifts` в GameSession3D + проверка в каждом даре |
| Пролог в доме (получение Огня) | `LevelMarker3D.Kind.Prologue` есть, логики нет |
| Дар Земля (мост из корней) + цена маны | `EarthSpell3D` + поля `earth*` в WitchcraftProfile3D; ввод (клавиша/выбор дара) |
| Выбор дара (ЛКМ сейчас жёстко = Огонь) | `InputSystem3D` + HUD-выбор |
| Ворота в Бор (закрыты до Земли) | `Gate3D` на `LevelMarker3D.Kind.Gate`: блок пути/NavMesh, открывается даром |
| Гримуар-UI (12 мест) | Не обязателен для среза; минимум — строка «дары/страницы» в HUD |
| Ранние признаки нехватки маны (края экрана, сердцебиение) | ❌ в 02 §3; Volume/аудио у Mana3D |
| Мороки гасят алтари по-настоящему | Сейчас случайный шанс (Altar3D:116-125); связать с AnchutkaFlock3D |
| Светлячок уводит домой при «морок забирает» | Только текст; анимация/путь в `World3D.LoseAndWakeHome` |
| Единый HUD | Сейчас uGUI роглайта + 6 OnGUI-оверлеев; HUD-префаб |
| Могила/призыв Земляники | Открыто в 02 §2 (в срезе ли); `LevelMarker3D.Kind.Grave` есть |
