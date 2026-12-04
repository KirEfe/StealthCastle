using System;
using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Срез (02 §14–15): какие объекты сцены кем работают и что говорят. Левелдизайн ставит метки (LevelMarker3D) с именами,
    /// код по этим именам вешает компоненты в игре (как Altar3D на алтари) — сцены не пересобираются.
    /// Реплики выбираются по флагам сессии (SliceKeys3D), тексты — по ключу из DialogueSet3D.
    /// Ассет — Resources/SliceProfile3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Slice Profile", fileName = "SliceProfile3D")]
    public class SliceProfile3D : ScriptableObject
    {
        [Serializable]
        public class Line
        {
            [Tooltip("Строка доступна, только если стоят все эти флаги")]
            public string[] requireFlags = new string[0];
            [Tooltip("…и не стоит ни один из этих")]
            public string[] forbidFlags = new string[0];
            [Tooltip("Ключ реплики в DialogueSet3D")]
            public string textKey;
            [Tooltip("Ещё тексты (ключи) — следом, через пустую строку (дневник: «вернёшься» + «кружение»)")]
            public string[] appendKeys = new string[0];
            [Tooltip("Ключ подсказки «E — …» в DialogueSet3D (для строк по E)")]
            public string promptKey;
            [Tooltip("Сказать само, когда героиня подошла ближе autoRadius (без E). Чтобы не повторялось — ставьте флаг в setFlags и запрещайте его")]
            public bool auto;
            [Tooltip("Флаги, которые ставит реплика")]
            public string[] setFlags = new string[0];
        }

        [Serializable]
        public class Talk
        {
            [Tooltip("Сцена, где стоит объект (в других сценах запись пропускается)")]
            public string scene = "Isometric3D_Z1_v2test";
            [Tooltip("Имя объекта в сцене (метка левелдизайна) — контракт с левелдизайном, см. 08_TECH")]
            public string objectName;
            [Tooltip("Для заметок: кто это")]
            public string note;
            [Tooltip("Дальность E, м")]
            [Min(0.5f)] public float radius = 2.5f;
            [Tooltip("Дальность «сказать само» (строки с auto), м")]
            [Min(0f)] public float autoRadius = 6f;
            [Tooltip("Срабатывает первая подходящая строка сверху вниз")]
            public List<Line> lines = new List<Line>();
        }

        [Serializable]
        public class Keeper
        {
            public string scene = "Isometric3D_Z1_v2test";
            [Tooltip("Метка Хранителя в сцене")]
            public string objectName = "03_keeper";
            [Tooltip("Флаг «пришёл в себя»")]
            public string savedFlag = SliceKeys3D.LeshySaved;
            [Tooltip("Флаг «туман уже ослаблен за него» — чтобы SaveKeeper сработал один раз")]
            public string countedFlag = SliceKeys3D.LeshyKeeperCounted;
            [Tooltip("Дочерние объекты-состояния (модели даёт визуал): до спасения и после. Пусто — не переключаем")]
            public string heapChild = "Heap";
            public string risenChild = "Risen";
            [Header("Вид состояний (если дочерних нет — ставим префабы)")]
            [Tooltip("Префаб «груда» (Props/LeshyHeap). Логика из префаба убирается, остаются вид и аниматор")]
            public GameObject heapPrefab;
            [Tooltip("Груда: ниже и осевшая — масштаб, смещение от метки (м), поворот (°)")]
            public float heapScale = 0.6f;
            public Vector3 heapOffset = new Vector3(0f, -0.35f, 0f);
            public Vector3 heapEuler = new Vector3(8f, 0f, 0f);
            [Tooltip("Префаб «поднялся»")]
            public GameObject risenPrefab;
            public float risenScale = 1f;
            public Vector3 risenOffset = Vector3.zero;
            public Vector3 risenEuler = Vector3.zero;
            [Header("Приют после спасения (ЛД10)")]
            [Tooltip("Центр приюта — метка круга луга")]
            public string refugeObject = "KruzhenieCircle";
            [Tooltip("Туман в приюте: 0 — ясно")]
            [Min(0f)] public float refugeFactor = 0f;
            [Min(0f)] public float refugeRadius = 8f;
            [Min(0.01f)] public float refugeEdge = 3f;

            [Header("Прогулка после спасения (живой Леший, 04 §9)")]
            [Tooltip("Родитель точек прогулки — путь от корня сцены: Point_NN_<дело> (поворот — куда смотрит) и Border_NN " +
                     "(граница, многоугольник по номерам). Пусто или нет в сцене — дед стоит у метки")]
            public string walkObject = "Places/KeeperWalk";
            [Tooltip("Шаг деда, м/с (клип шага снят под 1,12 м/с — аниматор подгоняет темп, ноги не скользят)")]
            [Min(0.1f)] public float walkSpeed = 0.8f;
            [Tooltip("Поворот, °/с")]
            [Min(1f)] public float walkTurnSpeed = 180f;
            [Tooltip("Пауза на точке, с: от и до (в паузе — «дело» точки)")]
            public Vector2 walkPause = new Vector2(6f, 12f);
            [Tooltip("Дело кончилось — столько секунд встаёт (поза дела переходит в покой), потом шагает: иначе скользит в позе")]
            [Min(0f)] public float walkRiseSeconds = 0.5f;
            [Tooltip("Поднялся — постоять столько секунд, потом бродить")]
            [Min(0f)] public float walkStartDelay = 3f;
            [Tooltip("Героиня ближе этого (м) — дед бросает дело, останавливается и смотрит на неё")]
            [Min(0f)] public float faceHeroineRadius = 3.5f;
            [Tooltip("State аниматора первого дела (Leshy.controller: Chore_0 = 10, Chore_5 = 15)")]
            public int choreStateBase = 10;
            [Tooltip("Сколько клипов дел (Chore_0…N−1)")]
            [Min(0)] public int choreCount = 6;
            [Tooltip("Дело точки по слову в имени (Point_NN_<слово>) → номера клипов дел (−1 — просто стоит). " +
                     "Клипы: 0 присел к земле, 1 на колене тянется, 2 пробует ягоду, 3 кропит мох, 4 ворожит, 5 сидит. " +
                     "Слова нет в списке — случайный клип 0…choreCount−1")]
            public KeeperDeed[] deeds =
            {
                new KeeperDeed { word = "home", chores = new[] { 5, -1 } },
                new KeeperDeed { word = "mushroom", chores = new[] { 0, 1, 2 } },
                new KeeperDeed { word = "moss", chores = new[] { 3, 0 } },
                new KeeperDeed { word = "look", chores = new[] { 4, -1 } },
            };

            /// <summary>Номер клипа дела для слова точки; −1 — стоит без дела</summary>
            public int PickChore(string word)
            {
                if (deeds != null)
                    foreach (var d in deeds)
                        if (d != null && d.word == word)
                            return d.chores != null && d.chores.Length > 0 ? d.chores[UnityEngine.Random.Range(0, d.chores.Length)] : -1;
                return choreCount > 0 ? UnityEngine.Random.Range(0, choreCount) : -1;
            }
        }

        [Serializable]
        public class KeeperDeed
        {
            [Tooltip("Слово после второго подчёркивания в имени точки: home, mushroom, moss, look…")]
            public string word;
            [Tooltip("Клипы дела (0…choreCount−1), −1 — просто стоит; выбирается случайный")]
            public int[] chores;
        }

        [Serializable]
        public class Circle
        {
            public string scene = "Isometric3D_Z1_v2test";
            [Header("Кружение (К2)")]
            [Tooltip("Центр луга — метка круга")]
            public string circleObject = "KruzhenieCircle";
            [Tooltip("Куда кружение возвращает героиню (метка; её поворот — куда героиня смотрит)")]
            public string returnObject = "KruzhenieReturn";
            [Tooltip("Радиус луга, м: внутри — «луг найден»; вышла за radius + exitMargin — кружение возвращает")]
            [Min(1f)] public float radius = 8f;
            [Min(0f)] public float exitMargin = 0.5f;
            [Tooltip("Под какой радиус, м, снят вид кружения (FxLibrary3D.loopWhirl). Другой radius — вид масштабируется (radius / это)")]
            [Min(0.1f)] public float whirlFxBaseRadius = 8f;
            public string foundFlag = SliceKeys3D.LeshyMeadowFound;
            [Tooltip("Флаг «кружение снято» — ставится, когда горят все маяки")]
            public string offFlag = SliceKeys3D.LeshyLoopOff;
            [Tooltip("Затемнение при возврате, с (в темноте и туда, и обратно)")]
            [Min(0.05f)] public float fadeSeconds = 0.6f;
            [Tooltip("Пауза в темноте, с")]
            [Min(0f)] public float holdSeconds = 0.25f;
            [Tooltip("Реплика героини при первом возврате (DialogueSet3D) и флаг «уже сказала»")]
            public string firstReturnKey = "heroine.loop";
            public string firstReturnFlag = SliceKeys3D.HeroineLoopSaid;

            [Header("Огни-маяки (К3)")]
            [Tooltip("Метки маяков; все горят → кружение снято")]
            public string[] beacons = { "16_beacon_NE", "17_beacon_SE", "18_beacon_NW" };
            [Tooltip("Счётчик зажжённых (строка задания {0}/3)")]
            public string beaconCounter = SliceKeys3D.LeshyBeacons;
            [Tooltip("Радиус попадания искры в маяк, м")]
            [Min(0.1f)] public float beaconHitRadius = 0.9f;
            [Tooltip("Высота огня над меткой, м")]
            public float beaconFlameHeight = 0.6f;
            [Tooltip("Имя сокета огня в префабе основания (FxLibrary3D.beaconBase). Есть — огонь там, нет — на beaconFlameHeight")]
            public string beaconFlameSocket = "Flame";
            [Tooltip("Островок без тумана у горящего маяка: мана не тратится и не копится")]
            [Min(0f)] public float beaconIsletRadius = 2f;
            [Min(0.01f)] public float beaconIsletEdge = 1.5f;
            [Tooltip("Подсказка у незажжённого маяка (DialogueSet3D) и её дальность, м")]
            public string beaconPromptKey = "prompt.beacon.light";
            [Min(0.5f)] public float beaconPromptRadius = 4f;
        }

        [Serializable]
        public class Page
        {
            public string scene = "Isometric3D_Z1_v2test";
            [Tooltip("Метка страницы в сцене")]
            public string objectName = "04_page";
            [Tooltip("Флаг «страница найдена» и дар, который она даёт")]
            public string flag = SliceKeys3D.PageEarth;
            public string giftId = SliceKeys3D.GiftEarth;
            [Tooltip("Ключи DialogueSet3D: заголовок карточки, текст (подпись — кто пишет), строка дара, подсказка E")]
            public string titleKey = "page.zemlyanika.y6.title";
            public string bodyKey = "page.zemlyanika.y6.body";
            public string giftKey = "page.zemlyanika.y6.gift";
            public string promptKey = "prompt.page.take";
            [Min(0.5f)] public float radius = 2f;
        }

        [Serializable]
        public class Bridge
        {
            public string scene = "Isometric3D_Z1_v2test";
            [Tooltip("Метка моста: посередине, «вперёд» — от ближнего берега к дальнему")]
            public string objectName = "BridgePlace";
            [Tooltip("Флаг «мост вырос» (навсегда)")]
            public string flag = SliceKeys3D.BridgeZ1Ravine;
            [Tooltip("Кусок невидимой стены у края оврага на ширине моста: выключается, когда мост готов (и при загрузке, если флаг стоит)")]
            public string gateObject = "BridgeGate";
            [Tooltip("Половина длины: берега на столько впереди и позади метки, м")]
            [Min(0.5f)] public float halfLength = 4.5f;
            [Tooltip("Ширина моста, м (пол и навигация)")]
            [Min(0.5f)] public float width = 2f;
            [Tooltip("Ребёнок префаба корней над оврагом (FxLibrary3D.rootBridgeHanging) — подсказка «сюда дар Земля»: включён, пока даром Земля целятся в мост (С7)")]
            public string hintChild = "Hint";
            [Tooltip("Высота берега ищется лучом сверху и снизу на столько, м")]
            [Min(0.5f)] public float groundProbe = 6f;
            [Tooltip("Цена моста, маны: разовая, дороже нескольких искр, не больше трети запаса")]
            [Min(0f)] public float cost = 30f;
            [Tooltip("Мост растёт с дальнего края столько секунд")]
            [Min(0.1f)] public float growSeconds = 2.5f;
            [Tooltip("Под сколько секунд роста снята пыль FxLibrary3D.rootBridgeGrow: другой growSeconds — темп пыли подгоняется (FxLibrary3D.Fit)")]
            [Min(0.1f)] public float growFxBaseSeconds = 2.5f;
            [Tooltip("Земля в точку ближе этого к линии моста — растит мост, а не корни, м")]
            [Min(0.5f)] public float aimRadius = 2.5f;
            [Tooltip("Пол моста: толщина и заход на берега, м")]
            [Min(0.05f)] public float deckThickness = 0.3f;
            [Min(0f)] public float deckOverlap = 0.5f;
            [Tooltip("Концы связи навигации уходят вглубь берегов на столько и прилипают к сетке в этом радиусе, м: у самого обрыва сетки нет — связь не подключится")]
            [Min(0f)] public float linkInset = 1f;
            [Min(0.1f)] public float linkSnap = 1.5f;
            [Tooltip("Подсказка у ближнего берега (DialogueSet3D), её дальность и допуск по высоте, м")]
            public string promptKey = "prompt.ravine.bridge";
            [Min(0.5f)] public float promptRadius = 4f;
            [Min(0.5f)] public float promptHeightRange = 3f;
        }

        [Serializable]
        public class Medallion
        {
            public string scene = "Isometric3D_Z1_v2test";
            [Tooltip("Метка зоны, где медальон теплеет (К14)")]
            public string objectName = "20_medallion";
            [Min(0.5f)] public float radius = 6f;
            [Tooltip("Флаг «медальон впервые потеплел здесь» (телеметрия, задания)")]
            public string flag = SliceKeys3D.MedallionRavineFelt;
        }

        [Serializable]
        public class Hearth
        {
            public string scene = "Isometric3D_Home";
            [Tooltip("Метка камина (контракт с левелдизайном): E — сделать свечи (К20)")]
            public string objectName = "Камин (Рябина)";
            [Min(0.5f)] public float radius = 2f;
        }

        /// <summary>Пролог в доме (02 §14.1, К21–К27). Имена объектов — контракт с левелдизайном (04, «Имена меток среза»); флаги — SliceKeys3D.Prologue*</summary>
        [Serializable]
        public class Prologue
        {
            [Tooltip("Выключить — новая игра без пролога: стартовые дары GiftsProfile3D и свечи WitchcraftProfile3D.tiers.startStock сразу")]
            public bool enabled = true;
            public string scene = "Isometric3D_Home";
            [Tooltip("Пока пролог идёт, часы суток стоят (пролог — до тумана, день не тратится)")]
            public bool pauseClock = true;

            [Header("Старт и калитка (К21, К22)")]
            [Tooltip("Новая игра: героиня появляется у этой метки (у калитки, лицом к дому)")]
            public string startSpawn = "GateInside";
            [Tooltip("Калитка в лес: закрыта, пока пролог не завершён (SceneGate3D на этом объекте)")]
            public string gateObject = "GateTrigger (в лес)";
            [Tooltip("Реплика героини у закрытой калитки и дальность от края калитки, с которой она звучит, м (точка старта — дальше)")]
            public string gateLockedKey = "heroine.gate.locked";
            [Min(0.1f)] public float gateSayRadius = 1.2f;
            [Tooltip("Повторить реплику не чаще, с")]
            [Min(0f)] public float gateSayCooldown = 6f;

            [Header("Двор: улей и крапива (К23) — точки сбора ResourceNode3D (ставит левелдизайн)")]
            [Tooltip("Улей: порция — ResourcesProfile3D.hivePortion. Нет ResourceNode3D на объекте — код добавит сам (с предупреждением)")]
            public string hiveObject = "Разбитый улей (пролог)";
            public string nettleObject = "Крапива у огорода (пролог)";

            [Header("Круг камней: призыв Рябины (К24)")]
            public string circleObject = "RitualCircle (круг камней)";
            [Min(0.5f)] public float circleRadius = 2.5f;
            [Tooltip("Где Рябина встаёт (могила) и куда уходит (метка места сестры у камина, GhostPlace 1)")]
            public string graveObject = "Могила Рябины";
            public string ghostPlaceObject = "Место сестры 1: Рябина (Огонь, Исцеление) — камин, котёл, лечебница";
            [Tooltip("Рябина поднимается из-под земли столько секунд, с такой глубины, м")]
            [Min(0.05f)] public float ghostRiseSeconds = 1.5f;
            [Min(0f)] public float ghostRiseDepth = 1f;
            [Tooltip("Постоит у камней перед тем, как уйти, с")]
            [Min(0f)] public float ghostLingerSeconds = 1.5f;
            [Tooltip("Идёт к камину со скоростью, м/с (по NavMesh; пути нет — переносится)")]
            [Min(0.1f)] public float ghostWalkSpeed = 1.6f;
            [Tooltip("Пути по NavMesh нет (в доме сетки нет): идёт к камину по прямой столько секунд, потом появляется у своего места")]
            [Min(0f)] public float ghostNoPathWalkSeconds = 2f;
            [Tooltip("Первое тепло: после призыва Рябины вес холода дома (Volume на корне FxLibrary3D.homeCold) плавно, за ghostRiseSeconds, спадает до этого значения. 1 — холод как был; у очага холод выключается совсем")]
            [Range(0f, 1f)] public float coldWeightAfterSummon = 0.5f;
            [Tooltip("Поворачивается к направлению пути, °/с")]
            [Min(1f)] public float ghostTurnSpeed = 360f;
            [Tooltip("Заглушка Рябины, пока нет FxLibrary3D.rjabinaGhost (логика из префаба убирается)")]
            public GameObject ghostPlaceholder;
            [Min(0.01f)] public float ghostPlaceholderScale = 1f;
            [Tooltip("У своего места Рябина смотрит на этот объект (центр комнаты), а не по повороту метки. Пусто или нет объекта — по метке")]
            public string ghostFaceObject = "Floor (пол комнаты)";
            public string callPromptKey = "prompt.grave.call";
            public string summonKey = "rjabina.prologue.return";
            [Tooltip("Без горящей свечи у камней и у ниши")]
            public string darkKey = "heroine.dark";

            [Header("Ниша камина: гримуар → страница Огня → дар (К25)")]
            public string nicheObject = "Ниша камина — гримуар (пролог)";
            [Min(0.5f)] public float nicheRadius = 2f;
            public string nichePromptKey = "prompt.niche.open";
            public string pageTitleKey = "page.rjabina.y7.title";
            public string pageBodyKey = "page.rjabina.y7.body";
            public string pageGiftKey = "page.rjabina.y7.gift";
            public string giftId = SliceKeys3D.GiftFire;
            [Tooltip("Рябина после дара: «зажги очаг»")]
            public string fireSaidKey = "rjabina.prologue.fire";

            [Header("Очаг: искра → дом просыпается (К26)")]
            [Tooltip("Очаг — объект камина (SliceProfile3D.hearths). Огонь и цель искры — в сокете hearthFlameSocket: сначала в метке, потом в модели камина hearthModelObject; нет — смещение от метки (без её масштаба)")]
            public string hearthObject = "Камин (Рябина)";
            public string hearthFlameSocket = "Flame";
            [Tooltip("Модель камина в сцене (визуал), где искать сокет, если в метке его нет")]
            public string hearthModelObject = "HD: Камин с котлом (Рябина)";
            public Vector3 hearthFlameOffset = new Vector3(0f, 0.4f, 0f);
            [Tooltip("Радиус попадания искры в очаг, м")]
            [Min(0.1f)] public float hearthHitRadius = 0.8f;
            public string hearthLightPromptKey = "prompt.hearth.light";
            [Tooltip("Рябина отдаёт свои свечи: столько каждого вида (индекс — WitchcraftProfile3D.tiers). Пусто — tiers[].startStock")]
            public int[] startCandles = new int[0];
            public string candlesKey = "rjabina.prologue.candles";
            [Tooltip("Свечи Рябина отдаёт через столько секунд после вспышки очага, с")]
            [Min(0f)] public float candlesDelay = 1.5f;
            [Tooltip("Конец пролога — мана полная")]
            public bool refillMana = true;
            [Tooltip("Объекты сцены (по имени), видимые только в тёплом доме — например огонь, уже стоящий в камине")]
            public string[] warmOnlyObjects = new string[0];
            [Tooltip("Объекты сцены (по имени), видимые только в холодном доме — пыль, холодный свет")]
            public string[] coldOnlyObjects = new string[0];

            [Header("Подсказки")]
            [Tooltip("Первый раз со свечой в запасе")]
            public string hintCandleKey = "hint.candle";

            /// <summary>Свечи Рябины по видам: startCandles, а где не задано — WitchcraftProfile3D.tiers[].startStock</summary>
            public int StartCandles(int tier)
            {
                if (startCandles != null && tier < startCandles.Length) return Mathf.Max(0, startCandles[tier]);
                var tiers = WitchcraftProfile3D.Default.tiers;
                return tier >= 0 && tier < tiers.Length ? tiers[tier].startStock : 0;
            }
        }

        /// <summary>Конец среза (К28, В15): порог Бора — триггер, медальон горит, звук Бора, реплика, затемнение, карточка</summary>
        [Serializable]
        public class SliceEnd
        {
            public string scene = "Isometric3D_Z1_v2test";
            [Tooltip("Метка порога (ЛД11): по ней триггер и источник звука Бора")]
            public string objectName = "15_threshold";
            [Tooltip("Героиня ближе этого (по земле) — конец среза, м")]
            [Min(0.5f)] public float radius = 2.5f;
            [Tooltip("Флаг «срез пройден» (сохраняется): после него карточки нет, порог говорит blockedKey")]
            public string doneFlag = SliceKeys3D.SliceDone;
            public string voiceKey = "end.zemlyanika.voice";
            public string blockedKey = "heroine.threshold";
            [Tooltip("Реплика «ещё не сейчас» не чаще, с")]
            [Min(0f)] public float blockedCooldown = 6f;

            [Header("Ход сценки, с (реальное время)")]
            [Tooltip("От входа на порог до начала затемнения: медальон разгорается, звучит голос")]
            [Min(0f)] public float beforeFadeSeconds = 3.5f;
            [Min(0.05f)] public float fadeSeconds = 1.5f;
            [Tooltip("Темнота под карточкой (1 — чёрный)")]
            [Range(0f, 1f)] public float fadeAlpha = 0.85f;

            [Header("Карточка (end.card.*)")]
            public string titleKey = "end.card.title";
            public string bodyKey = "end.card.body";
            public string thanksKey = "end.card.thanks";
            public string homeButtonKey = "end.btn.home";
            public string menuButtonKey = "end.btn.menu";
            [Tooltip("«Вернуться домой»: метка в доме (пусто — точка пробуждения World3D)")]
            public string homeSpawn = "GateInside";
            [Tooltip("«Вернуться домой»: затемнение дороги и подпись на чёрном не меньше, с")]
            [Min(0.05f)] public float homeFadeSeconds = 0.6f;
            [Min(0f)] public float homeHoldSeconds = 1f;
            [Tooltip("«В меню»: сцена меню. Пусто — меню ещё нет: выход из игры (в редакторе — стоп Play)")]
            public string menuScene = "";

            [Header("Звук Бора за порогом (В15)")]
            [Tooltip("Петля bor_ambience.wav (2D, громкость — по расстоянию героини до порога)")]
            public AudioClip ambience;
            [Range(0f, 1f)] public float ambienceVolume = 0.7f;
            [Tooltip("Громкость, пока идёт сценка конца")]
            [Range(0f, 1f)] public float ambienceEndVolume = 1f;
            [Tooltip("Ближе этого к порогу — полная громкость, м")]
            [Min(0f)] public float ambienceFullRadius = 6f;
            [Tooltip("Дальше этого — тишина, м (мост — ~13 м от порога, медальон у оврага — ~25 м)")]
            [Min(0.1f)] public float ambienceSilentRadius = 18f;
            [Tooltip("Громкость догоняет нужную за столько секунд")]
            [Min(0.01f)] public float ambienceFadeSeconds = 1f;
        }

        [Header("Пролог в доме (К21–К27)")]
        public Prologue prologue = new Prologue();

        /// <summary>Пролог включён и ещё не завершён (новая игра)</summary>
        public static bool PrologueRunning(GameSession3D s) => Default.prologue.enabled && s != null && !s.HasFlag(SliceKeys3D.PrologueDone);

        [Header("Разговоры: персонажи, надписи, дневник")]
        public List<Talk> talks = new List<Talk>();

        [Header("Хранители")]
        public List<Keeper> keepers = new List<Keeper>();

        [Header("Кружение и огни-маяки")]
        public List<Circle> circles = new List<Circle>();

        [Header("Мосты от дара Земля")]
        public List<Bridge> bridges = new List<Bridge>();

        [Header("Камин: свечи (К20)")]
        public List<Hearth> hearths = new List<Hearth>();

        [Header("Медальон теплеет")]
        public List<Medallion> medallions = new List<Medallion>();

        [Header("Конец среза: порог Бора (К28)")]
        public SliceEnd sliceEnd = new SliceEnd();

        [Header("Узелок с добычей («морок забирает», К13)")]
        [Tooltip("Узелок ложится на ближайшее проходимое место в этом радиусе от места проигрыша, м")]
        [Min(0.5f)] public float bundleSnapRadius = 4f;
        [Tooltip("Дальность E у узелка, м")]
        [Min(0.5f)] public float bundleRadius = 1.8f;
        public string bundlePromptKey = "prompt.bundle.take";

        [Header("Страницы гримуара")]
        public List<Page> pages = new List<Page>();
        [Tooltip("Карточку страницы можно закрыть не раньше, чем через столько секунд (реальное время)")]
        [Min(0f)] public float cardMinSeconds = 1.5f;

        [Header("Реплика на экране (UI_Speech)")]
        [Tooltip("Реплика висит не меньше, с")]
        [Min(0.5f)] public float speechMinSeconds = 3f;
        [Tooltip("…плюс столько секунд на каждый символ")]
        [Min(0f)] public float speechSecondsPerChar = 0.06f;

        private static SliceProfile3D active;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => active = null;

        public static SliceProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<SliceProfile3D>("SliceProfile3D");
                if (active == null)
                {
                    active = CreateInstance<SliceProfile3D>();
                    active.name = "SliceProfile3D (default, no asset)";
                }
                return active;
            }
        }

        // --- Встройка в сцену ---------------------------------------------------------------

        /// <summary>Повесить компоненты среза на объекты этой сцены по именам из профиля (вызывает World3D.Awake)</summary>
        public static void Bind(UnityEngine.SceneManagement.Scene scene)
        {
            var p = Default;
            var byName = new Dictionary<string, Transform>();
            foreach (var root in scene.GetRootGameObjects())
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    if (!byName.ContainsKey(t.name)) byName[t.name] = t;

            // Объект из профиля, которого нет в своей сцене, — ошибка контракта с левелдизайном: пишем имя, не молчим
            Transform Find(string objectName, string role)
            {
                if (!string.IsNullOrEmpty(objectName) && byName.TryGetValue(objectName, out var t)) return t;
                Debug.LogError($"[SliceProfile3D] Scene '{scene.name}': object '{objectName}' not found ({role}). Check marker names (docs/08_TECH, slice contract)");
                return null;
            }

            foreach (var talk in p.talks)
            {
                if (talk.scene != scene.name) continue;
                var t = Find(talk.objectName, "talk: " + talk.note);
                if (t == null) continue;
                var c = t.GetComponent<Talkable3D>();
                if (c == null) c = t.gameObject.AddComponent<Talkable3D>();
                c.Init(talk);
            }
            foreach (var keeper in p.keepers)
            {
                if (keeper.scene != scene.name) continue;
                var t = Find(keeper.objectName, "keeper");
                if (t == null) continue;
                var refuge = Find(keeper.refugeObject, "keeper refuge");
                var c = t.GetComponent<Keeper3D>();
                if (c == null) c = t.gameObject.AddComponent<Keeper3D>();
                c.Init(keeper, refuge != null ? refuge : t);
            }
            foreach (var h in p.hearths)
            {
                if (h.scene != scene.name) continue;
                var t = Find(h.objectName, "hearth");
                if (t == null) continue;
                var c = t.GetComponent<Hearth3D>();
                if (c == null) c = t.gameObject.AddComponent<Hearth3D>();
                c.Init(h);
            }
            foreach (var m in p.medallions)
            {
                if (m.scene != scene.name) continue;
                var t = Find(m.objectName, "medallion zone");
                if (t == null) continue;
                var c = t.GetComponent<MedallionZone3D>();
                if (c == null) c = t.gameObject.AddComponent<MedallionZone3D>();
                c.Init(m);
            }
            foreach (var br in p.bridges)
            {
                if (br.scene != scene.name) continue;
                var t = Find(br.objectName, "bridge");
                if (t == null) continue;
                var gate = Find(br.gateObject, "bridge gate (wall piece)");
                var c = t.GetComponent<BridgeSite3D>();
                if (c == null) c = t.gameObject.AddComponent<BridgeSite3D>();
                c.Init(br, gate != null ? gate.gameObject : null);
            }
            foreach (var page in p.pages)
            {
                if (page.scene != scene.name) continue;
                var t = Find(page.objectName, "page");
                if (t == null) continue;
                var c = t.GetComponent<Page3D>();
                if (c == null) c = t.gameObject.AddComponent<Page3D>();
                c.Init(page);
            }
            if (p.prologue.scene == scene.name) Prologue3D.Create(scene, p.prologue, Find);
            if (p.sliceEnd.scene == scene.name)
            {
                var t = Find(p.sliceEnd.objectName, "slice end threshold");
                if (t != null)
                {
                    var c = t.GetComponent<SliceEnd3D>();
                    if (c == null) c = t.gameObject.AddComponent<SliceEnd3D>();
                    c.Init(p.sliceEnd);
                }
            }
            foreach (var circle in p.circles)
            {
                if (circle.scene != scene.name) continue;
                var center = Find(circle.circleObject, "loop circle");
                var back = Find(circle.returnObject, "loop return point");
                if (center == null || back == null) continue;
                var beacons = new List<Transform>();
                foreach (var b in circle.beacons)
                {
                    var t = Find(b, "beacon");
                    if (t != null) beacons.Add(t);
                }
                var c = center.GetComponent<LoopCircle3D>();
                if (c == null) c = center.gameObject.AddComponent<LoopCircle3D>();
                c.Init(circle, back, beacons);
            }
        }
    }
}
