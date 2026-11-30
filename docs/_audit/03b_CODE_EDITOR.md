# Аудит кода: Editor (`Assets/Scripts/Isometric3D/Editor`)

Дата: 2026-11-30. Этап 3б. Только чтение, код не менялся. Источники: `docs/08_TECH.md`, `07_PIPELINE.md`, `_audit/02_ASSETS.md`, `Temp/code_graph.tsv`.
Файлов: 49. Итог: **KEEP 15, SURGERY 8, CUT 26**.
Условные обозначения: `CUT*` = удалять только после выноса указанных мелочей (иначе Home не соберётся). Меню — под `StealthCastle/3D/`.

## Факты, на которых строится вердикт
- В канонических сценах Home и Z1_v2test нет `EnemyAI3D`, `PatrolRoute3D`, `LevelPiece3D`, `LevelGenerator3D`, `HubController3D` (проверено по GUID скриптов в `.unity`). Есть только `WallBlock3D` (по 3 ссылки в каждой).
- Home-цепочка тянет роглайт-код: `HomeScene3DBuilder`/`HomeStump3D` → `LevelKit3D.Find()`, `PieceAuthoring3D.LayerOrDefault`, `LevelPieces3DBuilder.BuildAssets` (материалы), `LevelPieces3DBuilder.AddSceneToBuildSettings`, `HomeLayout3D.DistToSegment`, `WallBlocks3D.Create`. Их надо вынести до чистки (раздел 3).
- `FurnitureProps3D` тянет `GeneratedProps3D.PrefabFolder` (константа) и `OccluderMaterials3D.ShaderFor`.

## 1. Таблица файлов

| Файл (строк) | Вердикт | Причина | Меню |
|---|---|---|---|
| BalanceLabSceneBuilder (68) | CUT | Лаборатория баланса роглайта, сцена Lab | Balance Lab/Create Lab Scene; Balance Lab/Open and Play |
| CellarHatchInstall3D (107) | KEEP | Люк погреба дома. Нужна защита от запуска в чужой сцене (T9) | Home/Install Cellar Hatch (open scene) |
| CharacterModels3D (565) | SURGERY | Оставить: `HeroineWalkBlend`, `Apply` (героиня-заглушка на Hunyuan Body, пока нет новой), `AttachSpirit`/Леший. Вырезать: Tripo/Hunyuan-сборщики сравнения (стр. 25-47, 176-195), манекены/капсулы (65-72), `GuardPath` (61) | Characters/Apply Mannequins; Use Capsules; Use Mannequins; Build Tripo Heroine; Build Hunyuan Heroine; Build Hunyuan Heroine on Mannequin |
| EnemyAI3DEditor (75) | CUT | Инспектор стража; в каноне стражей нет | — |
| FurnitureProps3D (695) | SURGERY | Ядро мебельного пайплайна (Blender → префаб). Вырезать: старые `_Hunyuan` (стр. 24-31, превью-сравнение ~178), `FixShadowsAndInk` (94, T7), зависимость от `GeneratedProps3D.PrefabFolder` (вынести константу) | Props/Build Furniture (Blender); Recalc Furniture Colliders; Furniture Ink Color = House Ink; Preview Furniture (Blender) |
| FxPrefabs3D (378) | KEEP | Создание FX-префабов (огонь, искры) и общие хелперы FX | FX/Create Missing FX Prefabs |
| FxPrefabs3D_Flames (74) | KEEP | Вложенный огонь на точки Flame свечей и алтарей | FX/Attach Flames to Prop Flame Points |
| FxPrefabs3D_More (362) | SURGERY | Оставить: Firefly, GuideThread/Mote, FogPuffs, Anchutka(+Dispel). Вырезать: `BuildVisionCone`, `BuildSuspicion`, `BuildNoiseRing`, `CreateConeMaterial` (243-350; стелс-индикаторы, ссылаются на `Enemies.SuspicionIndicatorRig3D`). Решение об индикаторах за автором | — |
| GameplayRecorder3D (94) | KEEP | Запись геймплея Unity Recorder, инструмент разработки | Start Recording; Stop Recording |
| GeneratedArt3D (422) | CUT | Blender → кит уровня (`castle_kit.py`, Kit/Hub префабы, мешки/бочки) | Art/Rebuild Models in Blender + Apply to Kit; Art/Apply Models to Kit; Art/Set Blender Path… |
| GeneratedProps3D (154) | CUT* | Пропы генератора Tripo/Meshy (заброшены). Вынести `PrefabFolder` в `FurnitureProps3D` | Props/Check Generated Models (folds); Props/Build Generated Props |
| GrassTufts3D (203) | KEEP | Меши и материалы пучков травы для деталей террейна (Z1_v2test, дом). Ссылки сейчас только из Zone-кода; после чистки останется самостоятельным генератором | — |
| HomeCottage3D (716) | CUT | Изба v4, история | — |
| HomeDressing3D (390) | KEEP | Мебель дома по `HomeDressing.asset`. Три правки безопасности (T8) | Home/Dress Stump House (open scene); Home/Dressing: Forget Scene Edits |
| HomeLayout3D (224) | CUT* | Старый дом. Вынести `DistToSegment` (2 вызова в HomeScene3DBuilder:~190) в `HomeStump3D` | — |
| HomeManor3D (753) | CUT | Особняк v3, история (меню нет; ссылается только на легаси) | — |
| HomeScene3DBuilder (219) | SURGERY | Канон Home. Исправить калитку, шаблон-сцену, подтверждение, LevelKit, WindowGlow (T5, T6, раздел 3) | World/Build Home Scene; World/Open Home and Play |
| HomeStump3D (1022) | SURGERY | Канон дома-пня. Убрать зависимости от `LevelKit3D`, `LevelPieces3DBuilder.BuildAssets`, `HomeLayout3D`; геометрию в данные (раздел 4) | — |
| HouseKit3D (207) | CUT | Кит особняка (`Prefabs/HouseKit`), дом-пень его не использует | House/Build House Kit |
| HouseValidator3D (80) | KEEP | Проверка проходимости дома (NavMesh, агент 0,5). Чисто читает, сетку убирает (стр. 45, 74-75) | World/Validate House (open scene) |
| HubScene3DBuilder (412) | CUT | Хаб роглайта + меню мета-прогресса (`MetaProgress3D`) | Build Hub Scene; Meta/Reset Progress; Meta/Add 200 Loot; Meta/Select Config |
| LayoutBatchCheck3D (158) | CUT | 500 раскладок процедурных кусков | Check Level Layouts (500) |
| LevelGenerator3DEditor (49) | CUT | Инспектор процедурного генератора | — |
| LevelKit3D (55) | CUT* | Нужен Home-сборщикам только ради имён слоёв `Wall`/`Ground`. Заменить константами или полями профиля, потом удалить класс и `LevelKit3D.asset` | — |
| LevelPiece3DEditor (190) | CUT | Инспектор куска роглайта | — |
| LevelPieces3DBuilder (1145) | CUT* | Сборщик кусков и сцены Game. Вынести: `BuildAssets.Lit` (материал-хелпер), `AddSceneToBuildSettings`. Проверить стр. 30-32 (настройка URP/Input один раз), не нужна ли она | Rebuild Starter Pieces + Game Scene; Rebuild Starter Pieces Only; Build Passage Pieces; Build Function Pieces (Fork, Closets) |
| MiniJson3D (98) | KEEP | Разбор JSON раскладок зоны, нужен `ZoneValidator3D` | — |
| NewLevelPieceWindow (107) | CUT | Окно создания куска | New Level Piece… |
| OccluderMaterials3D (93) | KEEP | Шейдер OccluderLit для материалов стен и крон; нужен мебели | Art/Apply Wall Cut Shader to Materials |
| PatrolRoute3DEditor (91) | CUT | Маршруты стражей | — |
| PieceAuthoring3D (318) | CUT* | Редактор кусков. Вынести `LayerOrDefault`, `EnsureFolder` в утилиту | — |
| PieceValidatorWindow (138) | CUT | Валидатор кусков роглайта (+`BalanceLab3D`) | Piece Validator |
| QuaterniusKit3D (129) | SURGERY | Оставить `Root` и настройку материалов StylizedNature. Убрать `MedievalVillageMegaKit` из `PackFolders` (стр. 20) | Art/Setup Quaternius Materials |
| RenderSetup3D (98) | KEEP | Силуэт героини сквозь стены в `UniversalRenderer3D` | Art/Setup Player Silhouette |
| RoomGym3DBuilder (203) | CUT | Сцена RoomGym | World/Build Room Gym (metrics) |
| TestRun3DLauncher (116) | CUT | Запуск тест-прогона на сцене Game | — |
| TestScene3DBuilder (391) | CUT | Сцена Test | Build Test Scene |
| VisualLabSceneBuilder (114) | CUT | Сцена Visual, стражи и Quaternius UAL-манекены | Visual Lab/Create Visual Lab Scene; Visual Lab/Open and Play |
| WallBlock3DEditor (46) | KEEP | Инспектор `WallBlock3D` (он в обеих канонических сценах) | — |
| WallBlocks3D (157) | KEEP | Меши кладки; `Create` нужен `HomeStump3D`. Опасная команда Regenerate (T10) | Art/Regenerate Wall Meshes |
| WorldGround3D (276) | KEEP | Земля (Terrain) для Home | — |
| WorldInk3D (195) | SURGERY | Контур природы и мебели (`MakeChild`, `NatureInk` нужны `FurnitureProps3D`). Убрать сценные команды (T7) | World/Ink Outline: Nature Prefabs + Open Scene; World/Ink Outline: Migrate to Child Objects (shadows) |
| WorldInkAudit3D (209) | KEEP | Аудит дублей контуров; меню только читает. `Clean` (стр. ~128) сохраняет сцену, меню у него нет | World/Ink Outline: Audit Scene Duplicates (open scene) |
| WorldNature3D (167) | KEEP | Деревья и камни StylizedNature для Home | — |
| WorldScene3DBuilder (633) | CUT | Старый мир, сцена World; строит `World_Village` | World/Build World Scene; World/Open and Play |
| WorldVillage3D (172) | CUT* | Дома деревни из Quaternius MedievalVillage (удаляется). Убрать вызов `WorldVillage3D.Available` из HomeScene3DBuilder:109 | — |
| ZoneArt3D (812) | CUT | Раскраска и деревья ЗОНЫ Z1 по `z1_opushka.json`, угроза канону (T3, T4) | World/Zone Z1: Fix Tree Scale and Oak Mound; World/Zone Z1: Apply Nature and Ground Art |
| ZoneScene3DBuilder (1070) | CUT | Сборщик Z1 и Z1 v2; v2test правится только руками (T1, T2) | World/Build Zone Z1 (blockout); World/Open Zone Z1 and Play; World/Build Zone Z1 v2 (test: 110 x 110, home in center) |
| ZoneValidator3D (134) | SURGERY | Проверка правил зоны. Читает `z1_opushka.json`, а не v2test (стр. 19, 87). Нужна привязка к v2test | World/Validate Zone (open scene) |

## 2. Угрозы канону

Критично (могут стереть Home или v2test без шанса вернуть):

| # | Файл:строка | Риск | Исправление |
|---|---|---|---|
| T1 | `ZoneScene3DBuilder.cs:73-74` (меню), `:77-83` (`BuildVariant`), `:170-171` | Меню «Build Zone Z1 v2» без диалога: `Build(false)` удаляет `Isometric3D_Z1_v2test.unity` и копирует Game. Ручные правки пропадают. У Z1 (`:143`) диалог есть, у v2 нет | Удалить меню и `BuildVariant`. Если билдер останется (нет), то диалог + бэкап |
| T2 | `ZoneScene3DBuilder.cs:91-131` `RebuildHomeInOpenScene` (public, без меню, вызывается из eval/batch) | Берёт `GetActiveScene()`, `DestroyImmediate` группы Home и сохраняет сцену. Если активна v2test, ручной дом в центре будет заменён | Удалить. В любом случае: отказ, если путь сцены равен `Isometric3D_Z1_v2test` |
| T3 | `ZoneArt3D.cs:34, 139, 158-168, 43, 161` | Три команды ищут `GameObject.Find("Z1_Opushka")`. Тот же корень создаёт `Build`, значит он есть и в v2test. Команды читают `z1_opushka.json` (старая раскладка, не v2test), масштабируют деревья, красят слои земли и траву, двигают объекты на землю и **сохраняют активную сцену** | Удалить файл (вместе с `ZoneScene3DBuilder`) |
| T4 | `ZoneArt3D.cs:806-809` | `RebakeNavMesh` удаляет и создаёт `Assets/Scenes/Isometric3D_Z1/NavMesh.asset` из NavMeshSurface открытой сцены. В v2test: NavMesh сцены переезжает в папку старой Z1, у старой Z1 NavMesh затирается. Когда Z1 удалят вместе с папкой, v2test останется без NavMesh | Удалить; для рукописного перепёка использовать `DataFolder` по пути активной сцены |
| T5 | `HomeScene3DBuilder.cs:59-60`, симметрично `ZoneScene3DBuilder.cs:170-171` | **Порядок: сначала `DeleteAsset(Home.unity)`, потом `CopyAsset(Game.unity → Home.unity)`.** Game удаляется на этапе 3-4 → копирование молча не сработает, `OpenScene` бросит исключение, и **Home.unity уже стёрт**. Меню «Build Home Scene» (`:23`) ещё и без диалога (`prompt=true` только сохраняет открытое) и затирает всё, кроме мебели из `HomeDressing.asset`: рельеф, деревья, камеру, свет | 1) Убрать зависимость от Game (шаблон — `Assets/Scenes/_Template.unity` или создавать пустую). 2) Сначала копировать во временный файл, потом заменять. 3) Диалог «ручные правки пропадут» как у Z1. 4) После заморозки Home: убрать меню совсем |
| T6 | `HomeScene3DBuilder.cs:86` | Калитка ведёт в `Isometric3D_Z1`, а не в `Isometric3D_Z1_v2test`. Пересборка Home вернёт неверную цель, даже если сцену поправят руками | `Configure("Isometric3D_Z1_v2test", "GateOutside")`; название сцены вынести в поле/константу (лучше в профиль) |

Средние (портят данные или чужие сцены при штатном использовании меню):

| # | Файл:строка | Риск | Исправление |
|---|---|---|---|
| T7 | `WorldInk3D.cs:165-190` `MigrateAll`, `FurnitureProps3D.cs:94` `FixShadowsAndInk` | Открывает **все** сцены `Assets/Scenes` режимом `Single` (несохранённое в открытой сцене тихо теряется) и сохраняет их, включая Home и v2test | Ограничить списком (`Home`, `v2test`), диалог, `SaveCurrentModifiedScenesIfUserWantsTo` до открытия. Или убрать сценную часть: миграция выполнена, достаточно префабной |
| T7b | `WorldInk3D.cs:23, 44-52` `InkOpenScene` | «Ink Outline: Nature Prefabs + Open Scene» вешает контур на всё, что не префаб, в **активной** сцене и сохраняет. Нарушает правило 07 п.1.2 (в сцене нельзя добавлять дочерние контуры) и меняет v2test | Оставить только `InkPrefabs`; сценную часть убрать |
| T8 | `HomeDressing3D.cs:269-285` (`sceneSaving`-хук), `:72-87`, `:288-295` | Хук пишет расстановку **любой** сохраняемой сцены с «House (пень)» в общий `HomeDressing.asset`. v2test тоже содержит дом-пень: расставите там мебель руками, и при сохранении v2test перезапишет данные Home (Capture: недостающие предметы получают `removedInScene`). `ResetMenu` (288) без подтверждения сбрасывает все правки и применяется к активной сцене | Хук и меню: фильтр `scene.path == HomeScene3DBuilder.ScenePath`; диалог в `ResetMenu` |
| T9 | `CellarHatchInstall3D.cs:18-32`, `Fit` `:73-90` | Команда над активной сценой с «House (пень)». `Fit` каждый раз пересобирает меш пола и прячет рамку, даже если люк стоит. Для v2test это правка рук | Проверка пути сцены (только Home), диалог |
| T10 | `WallBlocks3D.cs:125-140` `RegenerateAll` | Уничтожает все меши в `WallMeshes.asset` и пересоздаёт (перебирает `Assets/Prefabs/Isometric3D`). Сцены Home и v2test хранят ссылки на под-ассеты по fileID: после пересоздания возможны missing mesh в `WallBlock3D` (56 МБ ассет «нужен сценам», см. 02_ASSETS) | Сделать перегенерацию «по месту» (меш с тем же fileID) или с бэкапом и проверкой ссылок. До этого не нажимать |
| T11 | `ZoneValidator3D.cs:19, 87` | Валидатор «Validate Zone» сверяет тропы по `z1_opushka.json`. На v2test (другая раскладка, `z1_opushka_v2test.json`) даёт ложные ошибки о деревьях у троп | Брать раскладку по имени открытой сцены или вообще из сцены (метки `LevelMarker3D`, поля) |
| T12 | `HomeScene3DBuilder.cs:19`, `ZoneScene3DBuilder.cs:26`, `HomeScene3DBuilder.cs:121` | Данные сцены (`Terrain.asset`, `NavMesh.asset`) пишутся по строковой константе рядом со сценой. Сцену пересоздают, а данные из-за `CreateAsset` остаются, и при перепёке новая сцена ссылается на данные, у которых изменился GUID | Закрывается тем же решением по T5: после заморозки Home билдер не запускать |

Не угроза (проверено): `HouseValidator3D` (временная сетка убирается), `WorldInkAudit3D.Report` (read-only; открывает аддитивно и закрывает без сохранения).

## 3. Код, который ссылается на ассеты под удаление (02_ASSETS)

| Файл:строка | Ассет | Что сломается | Исправление |
|---|---|---|---|
| `HomeScene3DBuilder.cs:18, 60`; `ZoneScene3DBuilder.cs:23, 171` | `Scenes/Isometric3D_Game.unity` (удалить) | Сборщики Home и Z1 v2: копирование шаблона падает, а сцена к этому моменту уже удалена (T5) | Шаблон-сцена без роглайта или создание сцены с нуля (камера, свет, GameManager, героиня) |
| `HomeScene3DBuilder.cs:54-57`; `HomeStump3D.cs:74-75`; `ZoneScene3DBuilder.cs:104-105, 165-166`; `ZoneArt3D.cs` | `Prefabs/Isometric3D/LevelKit3D.asset` | `LevelKit3D.Find()` вернёт null, `kit.wallLayer` бросит NullReferenceException: Home не соберётся | Слои «Wall»/«Ground» через `LayerMask.NameToLayer` в константах (или профиль); удалить `LevelKit3D` |
| `HomeStump3D.cs` (BuildAssets), `HomeScene3DBuilder.cs:~158, 121` | `LevelPieces3DBuilder` (код роглайта) | Материал-хелпер `BuildAssets.Lit`, `AddSceneToBuildSettings` | Вынести в `EditorBuildUtil` (≈30 строк), остальное удалить |
| `HomeScene3DBuilder.cs:109`; `ZoneScene3DBuilder.cs:196`; `WorldVillage3D.cs:20` | `ThirdParty/Quaternius/MedievalVillageMegaKit` (из 282 удаляемых) | `WorldVillage3D.Available` станет false: **Home перестанет получать `WindowGlow3D`** (окна не светятся ночью) | Убрать условие, ставить `WindowGlow3D` всегда; удалить `WorldVillage3D` |
| `QuaterniusKit3D.cs:20` | `MedievalVillageMegaKit` | Лишь пустая папка в `ExistingPacks()` (проверка существования есть) | Убрать строку |
| `CharacterModels3D.cs:25-47` | `Art/Characters/Heroine/Tripo`, `Hunyuan`, `HunyuanBody`; `HeroineTripoModel`, `HeroineHunyuanModel` | `BuildTripo/Hunyuan*` падают (FBX не найден). **`HunyuanBody` — это текущая героиня-заглушка: не удалять (02_ASSETS)**, поэтому `BuildHunyuanBodyHeroine` оставить до новой героини | Вырезать меню и константы Tripo и Hunyuan (кроме `HunyuanBody`) |
| `CharacterModels3D.cs:17`; `VisualLabSceneBuilder.cs:21` | `Quaternius/UniversalAnimationLibrary` | Остаётся (UAL1, нужен анимациям) | Не трогать |
| `CharacterModels3D.cs:61`, `VisualLabSceneBuilder.cs:96-97` | `Kit/Guard.prefab`, `GuardModel.prefab`, `LabLit.mat` | `GuardPath`: `AttachSpirit` ждёт Guard-инстанс. Лаб-сцена: ссылки на удаляемые ассеты | `GuardPath` убрать вместе с `AttachSpirit` или переписать на `SpiritModel`; Lab — CUT |
| `GeneratedArt3D.cs:20-23`; `HouseKit3D.cs:17-19, 186` | `Art/Generated/Models`, `Prefabs/Isometric3D/Kit`, `Hub`, `HouseKit`, `Art/Generated/House/Kit` | Весь файл теряет смысл | CUT файлов |
| `FurnitureProps3D.cs:31, 178`; `GeneratedProps3D.cs` | `_OldModels_Hunyuan`, `Art/Generated/Props/*` (в т.ч. `Stump_Concept`) | `Preview` ищет `<Имя>_Hunyuan` в `LegacyFolder`: после удаления просто null (тихо) | Убрать сравнение с Hunyuan из превью |
| `PieceAuthoring3D.cs:17-18`, `LevelPieces3DBuilder.cs:24-28`, `HubScene3DBuilder.cs:24` | `Pieces`, `PieceData`, `Kit`, `Hub`, `Artifacts` (через MetaConfig) | Роглайт-инструменты | CUT вместе с ассетами |
| `ZoneScene3DBuilder.cs:22-28`, `BalanceLabSceneBuilder.cs:17`, `RoomGym3DBuilder.cs:16`, `TestScene3DBuilder.cs:19-20`, `VisualLabSceneBuilder.cs:19`, `WorldScene3DBuilder.cs:20-22`, `TestRun3DLauncher.cs:19` | Легаси-сцены Z1/Lab/RoomGym/Test/Visual/World/Game и их папки | Сборщики создают их заново; пока файлы живы, их легко воскресить из меню | CUT файлов |
| `FxPrefabs3D_More.cs:266` | `Prefabs/Isometric3D/Materials/VisionCone.mat` | Только `Load`, потом создаёт свой; если материала нет — создаст новый | Вырезать вместе с VisionCone |

## 4. Хардкод-настройки в KEEP/SURGERY (значимые)

Правило проекта: настройки — в ассете, не в константах.

| Файл:строка | Что | Куда |
|---|---|---|
| `HomeStump3D.cs:22-45, 911+` | Вся геометрия дома: `YardR`, `StumpCenter`, `GateAngle`, `GateWidth`, `RIn/ROut/FloorY/WallH/Plinth`, `Segments`, дуга `LowFrom/LowTo`, дверь и пристройка, полати, `CellarDepth`, прямоугольники `CellarLocal/HatchLocal/AnnexLocal/GardenRect`, места колодца, ритуала, ульев, `PathSegments` (~113 `new Vector2/3` в файле) | Ассет `HomeLayout` (ScriptableObject) рядом с `HomeDressing.asset`. Автор правит дом в инспекторе |
| `HomeScene3DBuilder.cs:20-21` | `SceneSize` 70×56, `YardOrigin` 35×30 | В тот же ассет |
| `HomeScene3DBuilder.cs:136-141, 160-205` | Точки тропы от калитки (`gate+(2.5,-6)`, `(5,-12)`), радиусы свободы 1,5 и 2,2, ширина полосы луга 5, отступ 0,6, радиус колодца 4×4, сиды 901/902 | В ассет сцены Home |
| `HomeScene3DBuilder.cs:86` | Имя целевой сцены и метки калитки (строки) | Поля `SceneGate3D` в сцене (руками), либо профиль переходов |
| `WorldGround3D.cs:24-27, 78` | `EdgeWarp`, `EdgeBlur`, разрешения карт | Поля профиля земли |
| `WorldNature3D.cs:21-22, 36-47` | `TreeScale 0.72`, `DeadTreeScale 0.42`, доли сосна/мёртвое/обычное (0.05, 0.45), капсула ствола Ø0.7 × 3 | Профиль природы (`NatureProfile`) |
| `FurnitureProps3D.cs:~63, 119-121` | Толщина контура, масштаб коллайдера 0.9 | В поля префаба (по 07 п.1.3 так и положено) |
| `FxPrefabs3D*.cs` | Числа эффектов в коде создателя | Допустимо: создаёт префаб один раз, дальше всё в инспекторе префаба (07 п.2). Не перегонять `Create Missing` поверх правок: `Ensure` создаёт только отсутствующие |
| `RenderSetup3D.cs` | Глубина, слой, имена проходов | Допустимо: единоразовая настройка рендерера |
| `HomeDressing3D.cs:~25` | Все параметры уже в ассете | Образец правильного подхода |

## 5. Tools/ (Python)

| Файл | Вердикт | Заметка |
|---|---|---|
| `Tools/Blender/furniture/*.py` (~109: `furn_*`, `nat_*`, `yard_*`, `candle_*`, `altar_*`, `*_parts_*`, `furn_lib.py`, `compare.py`, `sheet_unity.py`) | current | Источник мебели, природы, двора (по ним собран `Art/Generated/Furniture`); README в папке — канон. `furn_lib.py` не менять |
| `Tools/Blender/furniture/house_*.py` (bed, bench, stool, table, armchair, bookcase…) | проверить | Предыдущее поколение мебели (в папке есть и `furn_*` на тот же предмет); часть упоминает Hunyuan/Tripo. Сопоставить с `Furniture/` перед чисткой |
| `Tools/Blender/build_stump_shell.py` | current | Оболочка дома-пня (`StumpShell.fbx`), нужна `HomeStump3D.ShellPath` |
| `Tools/Blender/build_house_kit.py` | legacy | Кит особняка (`HouseKit3D`) |
| `Tools/Blender/castle_kit.py` | legacy | Кит роглайта (`GeneratedArt3D`) |
| `Tools/Blender/build_mushrooms.py` | проверить | Грибы-ресурс; заменены `nat_mushrooms.py` в furniture/ |
| `Tools/Blender/heroine_kit.py` | current | Болванка героини; героиню переделывают |
| `Tools/Blender/spirit_kit.py` | current | Дух леса (Леший), решает визуал |
| `Tools/Blender/clean_generated_character.py`, `clean_generated_prop.py`, `concept_texture_prop.py`, `rebuild_generated_props.py` | legacy | Чистка и текстурирование моделей генератора (Tripo/Meshy/Hunyuan) |
| `Tools/Blender/bl.py` | current | Клиент к Blender MCP |
| `Tools/Concepts/prep_fx.py`, `prep_fog.py` | current | Текстуры эффектов и тумана для FX-префабов |
| `Tools/Concepts/prep_nature_2d.py` | legacy | 2D природа (старая 2D-эпоха) |
| `Tools/Concepts/cut_spirit_views.py` | legacy | Нарезка видов для генератора 3D |
| `Tools/Textures/ground_textures.py` | current | Тайлы земли для `WorldGround3D` |
| `Tools/Textures/fix_generated_texture.py` | legacy | Текстуры генератора |
| `Tools/LevelDesign/zones/z1_opushka_v2test.json` (+`.placed.json`) | current | Раскладка v2test, читают `moroki_plan.py`, ZoneValidator (после правки) |
| `Tools/LevelDesign/zones/z1_opushka.json` (+`.placed`) | legacy | Старая Z1 (240×180) |
| `Tools/LevelDesign/zone_plan.py` | current* | План зоны (SVG) из JSON; нужен как реф, **не билдер сцены** |
| `Tools/LevelDesign/moroki_plan.py` | current | Мороки на v2test |
| `Tools/LevelDesign/reach_calc.py` | current | Радиус вылазки по мане (проверка дизайна) |
| `Tools/LevelDesign/home_plan_v5.py` | current | План дома-пня (последний) |
| `Tools/LevelDesign/home_plan.py`, `home_plan_v4.py` | legacy | Старые версии дома |
| `Tools/LevelDesign/world_map.py` | legacy | Схема мира ZONES_WORLD_MAP (старый дизайн; решает дизайн) |
| `Tools/zones_check.py`, `zones_check_b.py` | legacy | Перебор схемы зон (Z1…Z6) по дарам, проверка тупиков; ссылается на `ZONES_MAP.md` (устарел) |

## 6. Порядок работ (предложение, ничего не делалось)
1. Вынести в `EditorBuildUtil`: `LayerOrDefault`, `EnsureFolder`, `DistToSegment`, `BuildAssets.Lit`, `AddSceneToBuildSettings`, константу `PrefabFolder`.
2. В `HomeScene3DBuilder`/`HomeStump3D`: убрать `LevelKit3D`, шаблон Game, `WorldVillage3D.Available`; починить калитку (T6); порядок удаления/копирования (T5).
3. Защита канона: T8/T9 (фильтр по пути сцены), T7 (ограничить `MigrateAll`).
4. Удалить 26 CUT-файлов (через Unity, с `.meta`), затем легаси-ассеты из 02_ASSETS.
5. После заморозки Home: убрать `Build Home Scene` из меню.
