# 08. Техника

Владелец: код. Сцены, архитектура, профили, редакторные билдеры, правила кода, отладка.
Числа здесь не пишем — они в профилях (см. [README](README.md), правило 2). Термины — [GLOSSARY](GLOSSARY.md).
Код: `Assets/Scripts/Isometric3D` (namespace `StealthCastle.Isometric3D.*`). Файлы `*.md` в этой папке устарели, не читать.

## 1. Движок и рендер

- Unity `6000.3.11f1` (`ProjectSettings/ProjectVersion.txt`).
- URP 17.3.0. Рендерер по умолчанию — `Assets/Settings/UniversalRenderer3D.asset` (индекс 1). 2D-рендерер (индекс 0) остался для старых 2D-сцен.
- Только Input System 1.19.0: старый `Input` бросает исключения.
- UI — uGUI 2.0.0 + TMP. Кириллицу даёт запасной шрифт `LiberationSans SDF - Fallback`.
- AI Navigation 2.0.13: NavMesh запекается в редакторе и лежит рядом со сценой.
- Контур («Гуашь») — шейдер `StealthCastle/Outline3D` (вывернутая оболочка); окна в стенах и кронах — шейдер `StealthCastle/OccluderLit`. Подробности вида — [06_ART](06_ART.md), [07_PIPELINE](07_PIPELINE.md).

## 2. Сцены

В Build Settings (`ProjectSettings/EditorBuildSettings.asset`): `Isometric3D_Home` (индекс 0), `Isometric3D_Z1`, `Isometric3D_Z1_v2test`.

| Сцена | Статус |
|---|---|
| `Isometric3D_Home` | Канон. Дом в пне и двор. Собирается `HomeScene3DBuilder` + `HomeStump3D`, дальше доставляется `HomeDressing3D` |
| `Isometric3D_Z1_v2test` | Канон. Опушка (Z1) 110×110, дом в центре. Правится только руками, **никогда не пересобирается билдером** (память проекта) |
| `Isometric3D_Z1` | Legacy. Старая опушка 240×180. Принято автором, чистка впереди |
| `Isometric3D_Game`, `_Hub`, `_Test`, `_Lab`, `_World`, `_RoomGym`, `_Visual` | Legacy (роглайт, лаборатории, старый мир). Не в сборке |

Рядом со сценой лежит папка с данными (`Ground.asset`, `NavMesh.asset`).

### Известные проблемы (не чинить без задачи)
- Калитка дома ведёт в старую Z1: `HomeScene3DBuilder.cs:86` — `Configure("Isometric3D_Z1", "GateOutside")`. Должна вести в v2test.
- `ZoneArt3D.RebakeNavMesh` (`ZoneArt3D.cs:806`) пишет NavMesh в `Assets/Scenes/Isometric3D_Z1/`, то есть в папку старой Z1.
- Меню `StealthCastle/3D/World/Build Zone Z1 v2 (test: 110 x 110, home in center)` (`ZoneScene3DBuilder.cs:73`) может перезаписать v2test и стереть ручные правки.
- Нет ассета `CharacterVisualProfile3D.asset` (класс есть в `Core/`, читает `VisualLab3D`).

## 3. Архитектура рантайма (эпоха ведьмы)

Состояние живёт между сценами в сессии. Компоненты сцены его читают и показывают.

**Состояние и мир**
- `GameSession3D` (World) — состояние между сценами: часы суток, мана, рюкзак, сундук, монеты, задания, собранные точки, Светлячок, счётчик спасённых Хранителей (`SpiritsSaved`). Создаётся при первом обращении. Сохранение: `Save()`, файл `persistentDataPath/world3d.json`.
- `World3D` (World) — постоянный мир: хаб-дом и зоны; возврат домой (`ReturnHome`), «морок забирает» (`MorokTakes`), затемнение переходов.
- `SceneGate3D` — калитка между сценами: триггер, затемнение, загрузка сцены, появление героини у метки `targetSpawn`.
- `DayNight3D` — показывает сутки: свет, часы в HUD. Само время идёт в `GameSession3D`.
- `NightLook3D` — постобработка ночи (пресеты «лунная» и «тёмная»). `WindowGlow3D` — окна светятся ночью.
- `Bed3D` — сон до утра / ожидание ночи. `Chest3D` — сундук (сложить несённое). `Inventory3D` — «несу» и «в сундуке». `QuestBoard3D` — доска заданий. `ResourceNode3D` — точка сбора по фазе суток. `WorldInteractable3D` — «подойди и нажми E».
- `LevelMarker3D` — метка места на сцене (алтарь, место сестры `GhostPlace`, гнездо и т. п.). Используется в `Home`, `Z1_v2test`, `World3D`, `Altar3D` и валидаторах — **не legacy**.
- Расходятся с дизайном (решить на этапе 3): `QuestBoard3D` (доски заданий в игре нет), монеты в `GameSession3D` (монет нет), ресурс «Светлячки» в `ResourceKind3D` (путается со Светлячком).
- `CellarHatch3D`, `Ladder3D` — люк в погреб и стремянка дома. `HouseFloors3D` — этажи дома (скрытие верхних, пока героиня внутри).
- `WallCutaway3D` + `CutawayOccluder3D` — прозрачное «окно» в стене, доме и кроне над героиней.

**Мана, туман, свет**
- `Mana3D` — мана героини; расход от силы тумана, восстановление сном и у алтаря.
- `Fog3D` — сила тумана в точке: общая × ночь × местные круги. Читают мана, HUD, отладка.
- `FogClearing3D` — местный круг тумана (алтарь, свеча: слабее; гнездо морока: гуще).
- `FogField3D`, `FogPatch3D`, `FogParticles3D` — вид тумана: поле клочьев вокруг кадра, ручные пятна, общая частица.
- `Candle3D` — свеча героини (клавиша F): островок без тумана, догорает.
- `Altar3D` — алтарь (E): ставит свечу, островок и медленное восстановление маны.
- `Firefly3D` + `FireflyRig3D` — Светлячок: кружит рядом, светит ночью, ману не ест. Клавиша G включает нить домой.
- `GuideThread3D` — нить к дому по NavMesh.
- `FireSpell3D` — дар Огонь (ЛКМ): искра по курсору, стоит маны, развеивает мороков.
- `FxLibrary3D` + префабы в `Prefabs/Isometric3D/FX` — все эффекты; код ставит префабы, вид не собирает.

**Мороки**
- `Morok3D` — общее: развеивание, касание отнимает ману. `Anchutka3D`, `AnchutkaRig3D`, `AnchutkaFlock3D` — Анчутки и их гнездо. `MorokNotes` — строки подсказок над маной.
- `Monster3D` — расписание «ночью / всегда» поверх врага-стража.

**Игрок, камера, ввод**
- `PlayerController3D` — движение героини, маскировка. `PlayerNoise3D` + `NoiseRing3D` — шум шагов и его кольцо. `GroundFollow3D` — шаг по рельефу.
- `CharacterAnimDriver3D` — режим героини/стража → состояние аниматора. `ClothSpring3D` — пружинные кости плаща.
- `CameraSystem3D` — камера; вид берёт из `CameraProfile3D` по полю Place (лес / дом).
- `InputSystem3D` — обёртка над Input System. `HUDController` — HUD. `Telemetry3D` — события (имена по-английски). `Bootstrap3D`, `GameManager3D` — старт и менеджер сцены.

**Стелс-враги (legacy-поведение, ещё работает)**
- `EnemyAI3D`, `VisionCone3D`, `SuspicionIndicator3D`(+`Rig3D`) — страж: зрение, шум, подозрение. `NoiseEmitter3D/Receiver3D`, `DisguiseSystem3D`, `DisguisableProp3D`, `PlayerDisguiseVisual3D` — маскировка в проп (станет даром Превращение).

## 4. Профили (ScriptableObject)

Папка: `Assets/Prefabs/Isometric3D/Resources/`. Правило автора (2026-11-22): каждое настраиваемое число — в профиле/инспекторе, не в константе кода. Визуал — в префабах, поведение — в профилях (PIPELINE_RULES → [07_PIPELINE](07_PIPELINE.md)). Профили «живые»: правки в Play mode применяются сразу и остаются (кроме `BalanceProfile3D`, там рабочая копия).

| Ассет | Что управляет |
|---|---|
| `CameraProfile3D` | Вид леса и дома: наклон, дистанция, сдвиг кадра, поворот |
| `FogProfile3D` | Сила тумана, расход маны, зависимость от ночи |
| `WitchcraftProfile3D` | Свеча, алтари, Светлячок, искра (Огонь) |
| `MorokiProfile3D` | Мороки (сейчас Анчутки): скорость, радиусы, касание |
| `LightingProfile3D` | Свет и постобработка дня и ночи |
| `CutawayProfile3D` | «Окно» в стенах, домах, кронах |
| `FxLibrary3D` | Только ссылки на FX-префабы (вид — в префабах) |
| `ClothSpringProfile3D`, `_Capelet`, `_Skirt` | Пружины ткани: плащ, накидка, юбка |
| `BalanceProfile3D` | Страж и игрок: зрение, шум, скорости (legacy-стелс, но игрок использует) |
| `MetaConfig3D` | Legacy: мета-прогресс роглайта |

Профиль без ассета: `CharacterVisualProfile3D` (см. «Известные проблемы»). Правки баланса вживую — F8.

## 5. Редакторные инструменты (меню `StealthCastle/3D/…`)

Текущие:
- **Дом:** `World/Build Home Scene`, `World/Open Home and Play`; `Home/Dress Stump House (open scene)`, `Home/Dressing: Forget Scene Edits (re-place from asset)`; `Home/Install Cellar Hatch (open scene)`. Классы: `HomeScene3DBuilder`, `HomeStump3D` (геометрия пня), `HomeDressing3D` (расстановка по ассету `Prefabs/Isometric3D/HomeDressing.asset`), `HouseKit3D` (`House/Build House Kit`), `HouseValidator3D` (`World/Validate House`).
- **Зоны:** `World/Validate Zone (open scene)` (`ZoneValidator3D`); `World/Zone Z1: Apply Nature and Ground Art`, `World/Zone Z1: Fix Tree Scale and Oak Mound` (`ZoneArt3D`, работают на открытой сцене без пересборки — но см. проблему с NavMesh). Подсистемы билдера: `WorldGround3D` (Terrain), `WorldNature3D`, `WorldVillage3D`, `QuaterniusKit3D`.
- **Мир, контур:** `WorldInk3D` (`World/Ink Outline: Nature Prefabs + Open Scene`, `…Migrate to Child Objects (shadows)`), `WorldInkAudit3D` (`World/Ink Outline: Audit Scene Duplicates`).
- **Реквизит:** `FurnitureProps3D` (`Props/Build Furniture (Blender)`, `Recalc Furniture Colliders`, `Furniture Ink Color = House Ink`, `Preview Furniture (Blender)`), `GeneratedProps3D` (`Props/Check Generated Models`, `Build Generated Props`), `GeneratedArt3D` (`Art/Rebuild Models in Blender + Apply to Kit`, `Apply Models to Kit`, `Set Blender Path…`).
- **FX:** `FxPrefabs3D` (`FX/Create Missing FX Prefabs` — создаёт только недостающие, правки не затирает), `FxPrefabs3D_Flames` (`FX/Attach Flames to Prop Flame Points`), `FxPrefabs3D_More`.
- **Персонажи:** `CharacterModels3D` (`Characters/Apply Mannequins`, `Use Capsules`, `Use Mannequins`; `Build Tripo/Hunyuan Heroine (comparison)` — legacy-сравнения).
- **Арт-утилиты:** `Art/Apply Wall Cut Shader to Materials` (`OccluderMaterials3D`), `Art/Setup Player Silhouette` (`RenderSetup3D`), `Art/Regenerate Wall Meshes` (`WallBlocks3D`), `GrassTufts3D`.
- **Запись:** `Start Recording` / `Stop Recording` (`GameplayRecorder3D`).

Legacy (билдеры и инструменты роглайта и старого мира, не запускать на каноне):
`World/Build Zone Z1 (blockout)`, `World/Open Zone Z1 and Play`, `World/Build Zone Z1 v2 …` (`ZoneScene3DBuilder`); `World/Build World Scene` (`WorldScene3DBuilder`); `Build Hub Scene`, `Meta/*` (`HubScene3DBuilder`); `Rebuild Starter Pieces*`, `Build Passage/Function Pieces` (`LevelPieces3DBuilder`); `Build Test Scene`; `World/Build Room Gym (metrics)`; `Balance Lab/*`; `Visual Lab/*`; `New Level Piece…`, `Piece Validator`, `Check Level Layouts (500)`.

## 6. Legacy-код (аудит на этапе 3, пока не удалять)

- **Роглайт-стек:** `LevelGenerator3D`, `GenerationRules3D`, `PieceData3D`, `PieceDataHolder3D`, `LevelPiece3D`, `SpawnPoint3D`, `ConnectionPoint3D`, `LevelExit3D`, `ExitSign3D`, `LootChest3D`, `PatrolRoute3D`, `ArtifactData3D`, `RunPhase3D`, `TestRun3D`, `Hub/` (`HubController3D`, `HubStation3D`, `HubUI3D`), `Meta/` (`Loadout3D`, `MetaConfig3D`, `MetaProgress3D`, `RunState3D`), редакторы кусков (`LevelPiece3DEditor`, `LevelPieces3DBuilder`, `PieceAuthoring3D`, `LevelKit3D`, `NewLevelPieceWindow`, `PieceValidatorWindow`, `LayoutBatchCheck3D`, `LevelGenerator3DEditor`, `PatrolRoute3DEditor`).
- **Лаборатории:** `Testing/BalanceLab3D`, `ClothSpringLab3D`, `LocomotionLab3D`, `VisualLab3D` и их билдеры; `TestRun3DLauncher`, `RoomGym3DBuilder`.
- **Старые дома:** `HomeManor3D` (v3), `HomeCottage3D` (v4), `HomeLayout3D`. Всё ещё компилируются и упоминаются в комментарии `HomeScene3DBuilder.cs:71`. Из текущей сцены `Home` не вызываются как построители дома, но `HomeLayout3D`/`WorldVillage3D` связаны с `ZoneScene3DBuilder` и `WorldScene3DBuilder` — удалять только вместе с ними.
- **Закрытый мир:** `WorldScene3DBuilder` (сцена `Isometric3D_World`).
- **`Assets/Legacy_2D`:** 158 `.cs` (старые 2D-прототипы), всё ещё компилируются.
- **Тихое убийство:** `EnemyAI3D.SilentKill()` (`EnemyAI3D.cs:1050`), вызывается из `FireSpell3D.cs:153`; в дизайне убийства нет — станет «развеять» (этап 3).
- **Долг именования («Spirit»):** в коде враг-страж назван «духом»: `EnemyAI3D.isSpirit` / `IsSpirit`, `BalanceProfile3D.spiritEyeHeight`, `CharacterModels3D.SpiritPrefabPath` и `SpiritModel.prefab`, `GameSession3D.SpiritsSaved` (счётчик спасённых Хранителей) и событие телеметрии `spirit_saved`. По [словарю](GLOSSARY.md) слово «дух» без уточнения запрещено: это legacy-стражи / мороки-стражи и Хранители леса. Переименовать на этапе 3.

## 7. Правила работы

- **Общий редактор Unity:** несколько сессий работают в одном редакторе. Перед Play и сменой сцены проверить, что редактор не занят.
- **Не коммитить**, пока автор не скажет. **Одна задача — стоп.** Беречь токены: крупное сначала разбить.
- **Языки:** ответы и тексты в игре и в отладке — по-русски. Логи, ключи телеметрии, имена в коде — по-английски.
- **Никаких настроек в коде:** см. раздел 4. **Визуал — в префабах:** сборщики сцен ставят префабы через `PrefabUtility.InstantiatePrefab` и не меняют их вид.
- **Каноничные сцены (`Home`, `Z1_v2test`) правятся на месте;** не пересобирать, не стирать ручные правки. Заменённые модели не удаляются — архив по правилам [07_PIPELINE](07_PIPELINE.md).
- **Unity CLI:** `unity command eval / eval_file / start / stop / recompile / console get` с `--project-path`. Компиляция завершена, когда `EditorApplication.isCompiling` и `isUpdating` равны `False`. Клавиатура не доходит до игры, пока редактор в фоне: тесты — вызовом методов.
- **Blender:** 5.2, живой MCP на `localhost:9876`, клиент `Tools/Blender/bl.py`.

## 8. Отладка и клавиши

Отладочная панель — `Testing/DebugPanel3D` (редактор и development-сборки); горячие клавиши работают и при скрытой панели.

| Клавиша | Действие |
|---|---|
| F1 | показать / скрыть панель |
| F2 | режим бога |
| F3 / F4 / F5 / F6 | legacy-забег: пропустить уровень / перезапустить / +100 добычи / сетка проходимости |
| F7 | домой к кровати без потерь |
| F8 | окно баланса (ползунки профиля, сохранение в ассет) |
| F9 | день / ночь |
| F10 | скорость часов |

Игровые клавиши (не отладка): F — свеча, G — нить к Светлячку/домой, E — взаимодействие, ЛКМ — искра.
