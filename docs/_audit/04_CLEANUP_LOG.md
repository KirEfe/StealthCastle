# Чистка кода — журнал шагов 2–3

Дата: 2026-11-30. Основа: [03_CODE](03_CODE.md), [03a](03a_CODE_RUNTIME.md), [03b](03b_CODE_EDITOR.md); решения Р12 и Р13 (стелс-страж и маскировка удалены; крадучись и шум остаются).
Итог: проект компилируется, **0 ошибок**, новых предупреждений в `Assets/Scripts/Isometric3D` нет. Сцены не открывались и не сохранялись, Play не запускался, коммита нет. `.cs` и `.meta` удалены через `git rm` (изменения в индексе git).

## A. Удалённые файлы

**71 файл .cs** (+ 71 .meta), **18 378 строк**. Удалены пустые папки `Hub/`, `Meta/`, `Enemies/`, `Utils/` (вместе с их .meta).

| Папка | Файлов | Строк | Файлы |
|---|---|---|---|
| Core | 4 | 562 | ArtifactData3D, Bootstrap3D, CharacterVisualProfile3D, RunPhase3D |
| Enemies | 4 | 1 344 | EnemyAI3D, SuspicionIndicator3D, SuspicionIndicatorRig3D, VisionCone3D |
| Hub | 3 | 636 | HubController3D, HubStation3D, HubUI3D |
| Meta | 4 | 289 | Loadout3D, MetaConfig3D, MetaProgress3D, RunState3D |
| Mechanics | 3 | 801 | DisguisableProp3D, DisguiseSystem3D, NoiseReceiver3D |
| Setup | 2 | 737 | InputActionsSetup3D, SceneSetup3D |
| Testing | 4 | 1 735 | BalanceLab3D, ClothSpringLab3D, LocomotionLab3D, VisualLab3D |
| Utils | 4 | 971 | FaceCamera3D, MathUtils, PhysicsUtils3D, PoolSystem |
| World | 17 | 2 731 | Closet3D, ConnectionPoint3D, ExitSign3D, GenerationRules3D, LevelExit3D, LevelGenerator3D, LevelPiece3D, PieceData3D, PieceDataHolder3D, SpawnPoint3D, TestRun3D, WalkabilityCheck3D, LootChest3D, Monster3D, QuestBoard3D, WalkabilityGrid3D, PatrolRoute3D |
| Editor | 26 | 8 572 | BalanceLabSceneBuilder, EnemyAI3DEditor, GeneratedArt3D, GeneratedProps3D, HomeCottage3D, HomeLayout3D, HomeManor3D, HouseKit3D, HubScene3DBuilder, LayoutBatchCheck3D, LevelGenerator3DEditor, LevelKit3D, LevelPiece3DEditor, LevelPieces3DBuilder, NewLevelPieceWindow, PatrolRoute3DEditor, PieceAuthoring3D, PieceValidatorWindow, RoomGym3DBuilder, TestRun3DLauncher, TestScene3DBuilder, VisualLabSceneBuilder, WorldScene3DBuilder, WorldVillage3D, ZoneArt3D, ZoneScene3DBuilder |

**`PlayerDisguiseVisual3D` не удалён, а переименован** в `Player/HeroineVisual3D.cs` (`git mv` вместе с .meta, GUID `3a1272d323cbcc042bd8723bb4eddd14` тот же).
- Почему так: модель героини создаётся в игре из поля `defaultPlayerModel` этого компонента. Новый компонент с новым GUID в сценах оказался бы пустым: героиня пропала бы, пока сцену не поправят руками.
- С тем же GUID компонент в Home и Z1_v2test сам стал `HeroineVisual3D` и сохранил ссылки. Проверено в открытой Home: `defaultPlayerModel = PlayerModel`, контейнер на месте.
- Маскировочная часть удалена; осталось 71 строка из 295.

Правки в центральных скриптах (шаг 2): примерно −2 450 / +280 строк в 26 файлах игрового кода. Плюс `CharacterModels3D` (≈ −90) и `FxPrefabs3D_More` (метод `CreateConeMaterial`).

Вердикты CUT не отменялись. Пояснения:
- `ZoneArt3D` после шага 0 содержал только `Apply` для легаси-сборщика — удалён.
- `GrassTufts3D` и `MiniJson3D` (KEEP) не тронуты: компилируются без Zone-кода.
- `CharacterModels3D.AttachSpirit` удалён. Он ставил Лешего поверх экземпляра стража (нужны `Visual` и `EnemyAI3D`), а вызывали его только удалённые сборщики World/Zone. Сборка модели Лешего (`SpiritModel.prefab`) в `Apply` осталась.

## B. Компоненты, которые станут «Missing» в канонических сценах и префабах

Поиск по GUID скриптов (GUID сняты до удаления) в `Isometric3D_Home.unity`, `Isometric3D_Z1_v2test.unity` и `Assets/Prefabs/**/*.prefab`.

**Канонические сцены — одно место:**
| Сцена | GameObject | Пропавший скрипт |
|---|---|---|
| Isometric3D_Home.unity | `Player3D` | `DisguiseSystem3D` |
| Isometric3D_Z1_v2test.unity | `Player3D` | `DisguiseSystem3D` |

`PlayerDisguiseVisual3D` на `Player3D` в обеих сценах — **не пропал** (см. A: это теперь `HeroineVisual3D`).
**Сделать оркестратору:** открыть каждую сцену и убрать пустой компонент с `Player3D` (`GameObjectUtility.RemoveMonoBehavioursWithMissingScript`), затем сохранить.

⚠ Сейчас в редакторе открыта Home с чужими несохранёнными правками. В памяти у `Player3D` уже 1 missing script. Если её сохранят, пустой компонент запишется в файл; другим данным это не вредит.

**Префабы** (ни один не используется в Home и Z1_v2test, проверено по GUID префабов):
| Префаб | GameObject | Пропавшие скрипты |
|---|---|---|
| Prefabs/Isometric3D/Kit/Guard.prefab | Guard | EnemyAI3D, VisionCone3D, NoiseReceiver3D |
| Prefabs/Isometric3D/FX/FX_SuspicionIndicator.prefab | FX_SuspicionIndicator | SuspicionIndicatorRig3D |
| Kit/Barrel, Crate, Keg, Sack, Table.prefab | Mesh | DisguisableProp3D |
| Kit/LevelExit.prefab | LevelExit | LevelExit3D |
| Kit/PlayerSpawn.prefab | PlayerSpawn | SpawnPoint3D |
| Kit/Chest.prefab | Chest | LootChest3D |
| Pieces/P01…P29 + Test.prefab (30) | корень куска; Route_* | LevelPiece3D (30), PatrolRoute3D (19), FaceCamera3D (P16–P19), Closet3D (P17–P19), ExitSign3D (P16) |

Кто ссылается на Kit: только `LevelKit3D.asset`, куски `Pieces/*` и легаси-сцены (World, Z1).

## C. Ассеты, оставшиеся без скрипта или без пользователей (удалить оркестратору)

ScriptableObject без класса:
- `Assets/Prefabs/Isometric3D/Resources/MetaConfig3D.asset`
- `Assets/Prefabs/Isometric3D/Artifacts/A01_BellowsCharm … A06_ShadowCloak.asset` (6)
- `Assets/Prefabs/Isometric3D/PieceData/*.asset` (30: P01–P29, Test)
- `Assets/Prefabs/Isometric3D/LevelKit3D.asset`

Префабы с удалёнными компонентами (таблица B):
- `Prefabs/Isometric3D/Kit/{Guard, Barrel, Crate, Keg, Sack, Table, Chest, LevelExit, PlayerSpawn}.prefab`
- `Prefabs/Isometric3D/Pieces/*.prefab` (30)
- `Prefabs/Isometric3D/FX/FX_SuspicionIndicator.prefab`

Без пользователей после удаления полей `FxLibrary3D` (ссылались только из `Resources/FxLibrary3D.asset`; ключи в YAML ассета безвредны до пересохранения):
- `Prefabs/Isometric3D/FX/FX_VisionCone.prefab`
- `Prefabs/Isometric3D/FX/FX_SuspicionIndicator.prefab`
- `Art/Generated/Materials/FX/M_FX_PropHighlight.mat`

`CharacterModels3D` их больше не собирает:
- `Prefabs/Isometric3D/Characters/GuardModel.prefab` + `Art/Characters/Guard.controller`, `Guard.mat`. Пользователи: Kit/Guard, сцена Visual.
- `Prefabs/Isometric3D/Characters/HeroineTripoModel.prefab`, `HeroineHunyuanModel.prefab` (0 пользователей). Исходники `Art/Characters/Heroine/Tripo`, `/Hunyuan` — по 02_ASSETS.
- **`HunyuanBody` не трогать** — это текущая героиня.
- `SpiritModel.prefab` (Леший) оставлен: его собирает `Apply`. Пользователи сейчас только легаси World и Z1.

Легаси-сцены со скриптами, которых больше нет (их сборщики тоже удалены):
| Сцена | Пропавшие скрипты |
|---|---|
| Isometric3D_Game | DisguiseSystem3D, LevelGenerator3D |
| Isometric3D_Hub | HubController3D, HubStation3D, HubUI3D, FaceCamera3D |
| Isometric3D_Lab | BalanceLab3D |
| Isometric3D_RoomGym | DisguiseSystem3D |
| Isometric3D_Test | EnemyAI3D, VisionCone3D, NoiseReceiver3D, DisguisableProp3D, DisguiseSystem3D, LevelExit3D |
| Isometric3D_Visual | VisualLab3D |
| Isometric3D_World | DisguiseSystem3D, Monster3D, PatrolRoute3D |
| Isometric3D_Z1 | DisguiseSystem3D, Monster3D, PatrolRoute3D |

## D. Сохранение, переименования, что не сделано

**Сохранение мира `world3d.json`: версия 2 → 3** (`GameSession3D`).
- Удалены поля: `coins`, `fireflyOff`, `dayQuest`, `nightQuest`, `spiritsSaved`. Добавлено `keepersSaved`.
- Миграция при загрузке: если `version < 3`, тот же JSON читается в `LegacyData`, и `spiritsSaved` переносится в `KeepersSaved`. Монеты и задания отбрасываются: JsonUtility пропускает лишние поля.
- `carried`/`stash`: было 4 ресурса, стало 3. Четвёртый («Светлячки») отбрасывается при копировании.
- Записи v1 в `collected` (без «|», точки легаси-сцены World) пропускаются.

**Телеметрия: схема 1 → 2** (`Telemetry3D`).
- Методы: `BeginRun` → `BeginSession(seed, player)`; `EndRun` → `EndSession(reason)` (закрывается по `Application.quitting`); `InRun` → `InSession`.
- Удалены: ключ `lvl`, `piece` в `At()`, `LevelStats`, сэмплер режимов, события `level_start`/`level_end`/`caught`/`monsters`, поле `monster` в `pickup`.
- Событие `spirit_saved` → **`keeper_saved`**. Файлы по-прежнему `run_*.jsonl`, ключ `run` сохранён.

**Переименования:**
- `GameSession3D.SpiritsSaved`/`SaveSpirit()` → `KeepersSaved`/`SaveKeeper()`; в F1 кнопка «Спасти Хранителя».
- `FogProfile3D.savedSpiritFactor` → `savedKeeperFactor` с `[FormerlySerializedAs]`: значение в ассете сохранится. Подсказка: «3 Хранителя → 0,61».
- `CharacterAnimDriver3D.Kind.Guard` → `Kind.Npc`. Индекс 1 сохранён, поэтому `SpiritModel.prefab` не ломается: Леший идёт шагом или стоит, по скорости тела.
- `DayNight3D.Source.Caught` → `Lost`.
- `HUDController.LevelText` → `ClockText` (поле `levelText` → `clockText`, `[FormerlySerializedAs]`). Панель «Уровень» стала `ClockPanel`, её размер задаётся в полях `UISetup3D`; часы суток показываются.
- `PlayerDisguiseVisual3D` → `HeroineVisual3D` (GUID тот же).
- Константы `CharacterModels3D`: `Spirit*` → `Keeper*`. Пути ассетов (`Spirit_Forest.fbx`, `SpiritModel.prefab`) не менялись.
- `GameManager3D.GameState` теперь `{Loading, Playing, Paused}`, `ResourceKind3D.Count` = 3.

**`BalanceProfile3D`:**
- Имена оставшихся полей не менялись: walk/run/slow, noiseSlow/Walk/Run, рельеф, сутки, arrivalGrace, мана.
- Удалены поля стража, формы и роглайта, а также `ApplyTempo` («Стелс/Аркада») и `DebugFlags3D` (режим бога F2).
- Значения удалённых полей в ассете (YAML хранит их до пересохранения):
  - страж: visionRange 4.5, fov 70, patrol 2, chase 4.5, waitAtWaypoint 2, lookBack 1, turn 200, loseSight 2, search 4, crawlDetect 2;
  - зрение по высоте: spiritEyeHeight 2, guardEyeHeight 1.6, visionVerticalRange 3, silhouetteChest 0.65, silhouetteHead 0.85, **crouchLow 0.35, crouchHigh 0.5**, formLow 0.35, formHigh 0.75;
  - подозрение: 0.5 / 2.5 / 0.5 / 1.5 / 0.25 / 0.6 / 1.5 / 1.5 / 0.15;
  - шум для стража: noiseCheckMin 5, noiseCheckMax 8;
  - форма: crawlSpeed 1.5, breath 6, formCooldownBase 2, formCooldownPerSecond 1, forcedRevealPenalty 2, shakeWarning 1.5, scanRadius 2;
  - прочее: fireflyDrain 0.8, кривая сложности.
  - crouchLow/High — это точки силуэта для зрения стража; пригодятся Сове и Лиху.

**Поведение после чистки** (в Play не проверено — запрещено заданием):
- `GameManager3D` в каждой сцене ставит `Playing` и включает ввод.
- `PlayerNoise3D` шумит при `IsPlaying`, то есть в Home и Z1_v2test, кроме паузы и загрузки.
- Ввод больше нигде не выключается «хвостами» (выключали `DisguiseSystem3D.OnDisable` и роглайт-состояния). Остались только затемнения World3D и переход GameSession3D: они сами включают ввод обратно.
- По E без интерактива ничего не пишется (текст «Рядом нет предметов» был в DisguiseSystem3D).
- Светлячок светит всегда, свеча и искра больше не блокируются «формой».
- В `Inventory3D` убрана вторая строка («Монеты / Задания»).
- `WallCutaway3D` передаёт в шейдер 0 вместо «общего плана».
- Удалено: в `CameraSystem3D` — общий план, мышь, зум и проекция; `InputSystem3D.SetTestOverride`; `CharacterAnimDriver3D.TestState`.

**Не сделано:**
- `LevelMarker3D.Kind.SpiritPlace` / `protectedFromSpirits` (файл не трогался; переименование — отдельной задачей с `[FormerlySerializedAs]`).
- Имена ассетов `Spirit*`.
- HUD в префаб и OnGUI-оверлеи (задача среза).
- `docs/08_TECH.md` и DEVLOG не обновлялись.
