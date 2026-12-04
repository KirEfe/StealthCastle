using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Пролог в доме (02 §14.1, К21–К27). Задание — Resources/Quests/Quest_Prologue (система К1), шаги — флаги SliceKeys3D.Prologue*.
    /// Вешает SliceProfile3D.Bind в сцене пролога на метки левелдизайна (имена — SliceProfile3D.prologue):
    /// калитка закрыта до конца (К22); улей и крапива — точки сбора (К23); круг камней — призыв Рябины (К24);
    /// ниша камина — гримуар, страница Огня, дар (К25); очаг — искра, дом просыпается, свечи Рябины (К26).
    /// Состояние только во флагах: компонент показывает его и при загрузке, и после пропуска в F1 (К27).
    /// Вид — префабы FxLibrary3D (раздел «Пролог»), пусто — заглушка и предупреждение
    /// </summary>
    public class Prologue3D : MonoBehaviour, ISparkTarget3D
    {
        public static Prologue3D Current { get; private set; }
        public SliceProfile3D.Prologue Config => cfg;

        private SliceProfile3D.Prologue cfg;
        private Transform gate, grave, ghostPlace, niche, hearth, ghostFace;
        private Vector3 ghostFacePoint;
        private SceneGate3D gateComp;
        private BoxCollider gateBlockCollider;
        private GameObject gateBlock, ghost, nicheCharm, hearthFire, homeCold, homeWarm;
        // Огонь очага в мире: метки — растянутые коробки, поэтому вид ставим не в них, а на якоря масштаба 1 (дети этого объекта в начале координат)
        private Vector3 hearthFlamePos;
        private Quaternion hearthFlameRot = Quaternion.identity;
        private readonly List<GameObject> warmOnly = new List<GameObject>(), coldOnly = new List<GameObject>();
        private Player.PlayerController3D player;
        private bool nearGate;
        private float gateSaidAt = -1000f;
        private bool summoning, finishing;

        private static GameSession3D S => GameSession3D.Instance;
        /// <summary>Шаг пройден (пролог выключен — пройдено всё)</summary>
        private bool Has(string flag) => !cfg.enabled || S.HasFlag(flag);
        private bool Running => cfg.enabled && !S.HasFlag(SliceKeys3D.PrologueDone);

        /// <summary>Холодный очаг ждёт искру: страница Огня прочитана, дар есть, очаг ещё не горит</summary>
        public bool HearthWantsSpark => cfg != null && Running && S.HasFlag(SliceKeys3D.PrologueGrimoire)
                                        && !S.HasFlag(SliceKeys3D.PrologueHearth) && S.HasGift(cfg.giftId);

        private static bool CandleBurning => Candle3D.Current != null && Candle3D.Current.Burning;

        // --- Создание -----------------------------------------------------------------------

        public static void Create(Scene scene, SliceProfile3D.Prologue config, Func<string, string, Transform> find)
        {
            var go = new GameObject("Пролог (К21–К27)"); // В начале координат: дочерние виды дома — в координатах сцены
            SceneManager.MoveGameObjectToScene(go, scene);
            go.AddComponent<Prologue3D>().Init(config, find, scene);
        }

        /// <summary>Новая игра в сцене пролога: героиня — у калитки (К21). Один раз; null — обычная точка старта</summary>
        public static string NewGameSpawn(string sceneName)
        {
            var p = SliceProfile3D.Default.prologue;
            var s = GameSession3D.Instance;
            if (!p.enabled || p.scene != sceneName || s.HasFlag(SliceKeys3D.PrologueStarted)) return null;
            s.SetFlag(SliceKeys3D.PrologueStarted);
            Core.Telemetry3D.Event("prologue_start").Send();
            return p.startSpawn;
        }

        private void Init(SliceProfile3D.Prologue config, Func<string, string, Transform> find, Scene scene)
        {
            cfg = config;
            Current = this;
            player = FindFirstObjectByType<Player.PlayerController3D>();

            // Калитка (К22): переход выключен флагом, проход — твёрдым коллайдером по размеру триггера
            gate = find(cfg.gateObject, "prologue: gate");
            if (gate != null)
            {
                gateComp = gate.GetComponent<SceneGate3D>();
                if (gateComp == null) Debug.LogWarning($"[Prologue3D] '{cfg.gateObject}' has no SceneGate3D — gate lock only blocks walking");
                else if (cfg.enabled) gateComp.SetOpenFlag(SliceKeys3D.PrologueDone);
                var box = gate.GetComponent<BoxCollider>();
                if (box != null)
                {
                    gateBlock = new GameObject("Калитка закрыта (пролог)") { layer = 0 };
                    gateBlock.transform.SetParent(gate, false);
                    var block = gateBlock.AddComponent<BoxCollider>();
                    block.center = box.center;
                    block.size = box.size;
                    gateBlockCollider = block;
                }
            }

            // Двор (К23): улей и крапива — обычные точки сбора; ставит левелдизайн, нет — добавляем сами
            SetupNode(find(cfg.hiveObject, "prologue: hive"), ResourceKind3D.Wax, true);
            SetupNode(find(cfg.nettleObject, "prologue: nettle"), ResourceKind3D.Nettle, false);

            // Круг камней (К24)
            var circle = find(cfg.circleObject, "prologue: stone circle");
            grave = find(cfg.graveObject, "prologue: grave (Rjabina rises)");
            ghostPlace = find(cfg.ghostPlaceObject, "prologue: Rjabina place at hearth");
            if (!string.IsNullOrEmpty(cfg.ghostFaceObject))
            {
                ghostFace = find(cfg.ghostFaceObject, "prologue: Rjabina faces");
                if (ghostFace != null)
                {
                    // Центр объекта по коллайдеру или рендереру (у пола точка опоры может быть не в середине)
                    var col = ghostFace.GetComponent<Collider>();
                    var ren = ghostFace.GetComponent<Renderer>();
                    ghostFacePoint = col != null ? col.bounds.center : ren != null ? ren.bounds.center : ghostFace.position;
                }
            }
            if (circle != null)
                Spot(circle).Init(cfg.circleRadius,
                    () => cfg.enabled && !S.HasFlag(SliceKeys3D.PrologueRjabina) ? DialogueSet3D.Text(cfg.callPromptKey) : null,
                    Summon);

            // Ниша камина (К25)
            niche = find(cfg.nicheObject, "prologue: hearth niche");
            if (niche != null)
                Spot(niche).Init(cfg.nicheRadius,
                    () => cfg.enabled && S.HasFlag(SliceKeys3D.PrologueRjabina) && !S.HasFlag(SliceKeys3D.PrologueGrimoire)
                        ? DialogueSet3D.Text(cfg.nichePromptKey) : null,
                    OpenNiche);

            // Очаг (К26): огонь и цель искры — сокет в метке камина, иначе в модели камина (hearthModelObject), иначе смещение без масштаба.
            // Искру принимают Hearth3D (твёрдые коллайдеры камина) и этот объект (сфера-цель)
            hearth = find(cfg.hearthObject, "prologue: hearth");
            if (hearth != null)
            {
                var socket = FindSocket(hearth);
                if (socket == null && !string.IsNullOrEmpty(cfg.hearthModelObject))
                    foreach (var root in scene.GetRootGameObjects())
                    {
                        foreach (var t in root.GetComponentsInChildren<Transform>(true))
                            if (t.name == cfg.hearthModelObject && (socket = FindSocket(t)) != null) break;
                        if (socket != null) break;
                    }
                if (socket != null) hearthFlameRot = socket.rotation;
                else
                {
                    hearthFlameRot = Quaternion.Euler(0f, hearth.eulerAngles.y, 0f);
                    Debug.LogWarning($"[Prologue3D] No '{cfg.hearthFlameSocket}' socket in '{cfg.hearthObject}' or '{cfg.hearthModelObject}' - hearth fire at hearthFlameOffset");
                }
                hearthFlamePos = socket != null ? socket.position : hearth.position + hearthFlameRot * cfg.hearthFlameOffset;
                if (hearth.GetComponent<Hearth3D>() == null)
                    Debug.LogError($"[Prologue3D] '{cfg.hearthObject}' has no Hearth3D (SliceProfile3D.hearths) — spark into hearth will not work");
                var target = new GameObject("Цель искры (очаг)");
                target.transform.SetParent(transform, false);
                target.transform.position = hearthFlamePos;
                var sphere = target.AddComponent<SphereCollider>();
                sphere.isTrigger = true;
                sphere.radius = cfg.hearthHitRadius;
            }

            // Объекты сцены только для тёплого / холодного дома (визуал вписывает имена в профиль)
            var wanted = new HashSet<string>(cfg.warmOnlyObjects ?? new string[0]);
            var wantedCold = new HashSet<string>(cfg.coldOnlyObjects ?? new string[0]);
            if (wanted.Count + wantedCold.Count > 0)
                foreach (var root in scene.GetRootGameObjects())
                    foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    {
                        if (wanted.Contains(t.name)) warmOnly.Add(t.gameObject);
                        if (wantedCold.Contains(t.name)) coldOnly.Add(t.gameObject);
                    }

            Apply();
        }

        private Transform FindSocket(Transform under)
        {
            if (string.IsNullOrEmpty(cfg.hearthFlameSocket)) return null;
            foreach (var t in under.GetComponentsInChildren<Transform>(true))
                if (t.name == cfg.hearthFlameSocket) return t;
            return null;
        }

        /// <summary>Вид в мировой точке с масштабом 1 (ребёнок этого объекта в начале координат), а не внутри растянутой метки</summary>
        private GameObject SpawnAt(GameObject prefab, Vector3 position, Quaternion rotation)
        {
            if (prefab == null) return null;
            var go = Instantiate(prefab, position, rotation, transform);
            go.name = prefab.name;
            return go;
        }

        /// <summary>Куда Рябина смотрит у своего места: на ghostFaceObject (центр комнаты), а не по повороту метки (у метки 0° — лицом в стену)</summary>
        private Quaternion GhostFacing()
        {
            if (ghostFace != null)
            {
                var look = ghostFacePoint - ghostPlace.position;
                look.y = 0f;
                if (look.sqrMagnitude > 0.01f) return Quaternion.LookRotation(look);
            }
            return ghostPlace.rotation;
        }

        /// <summary>Вид у огня очага (сокет HD-камина, масштаб 1): изготовление свечи и т. п. Пусто — ничего</summary>
        public void SpawnAtHearth(GameObject prefab) => SpawnAt(prefab, hearthFlamePos, hearthFlameRot);

        /// <summary>Искра в сферу-цель очага</summary>
        public bool TakeSpark() => SparkHearth();

        private static ActionSpot3D Spot(Transform t)
        {
            var c = t.GetComponent<ActionSpot3D>();
            return c != null ? c : t.gameObject.AddComponent<ActionSpot3D>();
        }

        private void SetupNode(Transform t, ResourceKind3D kind, bool hive)
        {
            if (t == null) return;
            var node = t.GetComponentInChildren<ResourceNode3D>(true);
            if (node == null)
            {
                node = t.gameObject.AddComponent<ResourceNode3D>();
                node.Configure(kind, hive, false); // Предмет сцены: модель не прячем, пропадает только «E — собрать»
                Debug.LogWarning($"[Prologue3D] '{t.name}' has no ResourceNode3D — added at runtime ({kind}). Level design: place it in the scene");
            }
            else if (hive && !node.IsHive) node.MarkHive();
        }

        private void OnEnable()
        {
            var s = GameSession3D.Instance;
            if (s != null) s.ProgressChanged += Apply;
        }

        private void OnDisable()
        {
            var s = GameSession3D.Existing;
            if (s != null) s.ProgressChanged -= Apply;
        }

        private void OnDestroy()
        {
            if (Current == this) Current = null;
        }

        // --- Вид по флагам ------------------------------------------------------------------

        /// <summary>Показать состояние пролога по флагам (загрузка, каждый шаг, пропуск F1)</summary>
        private void Apply()
        {
            if (cfg == null) return;
            var lib = FxLibrary3D.Default;
            bool warm = Has(SliceKeys3D.PrologueHearth);

            if (gateBlock != null) gateBlock.SetActive(Running);

            if (hearth != null && warm && hearthFire == null)
            {
                var prefab = FxLibrary3D.PickOrPlaceholder(lib.hearthFire, lib.altarFire, nameof(FxLibrary3D.hearthFire));
                hearthFire = SpawnAt(prefab, hearthFlamePos, hearthFlameRot);
            }
            if (!warm && homeCold == null) homeCold = SpawnHere(FxLibrary3D.PickOrPlaceholder(lib.homeCold, null, nameof(FxLibrary3D.homeCold)));
            if (warm && homeWarm == null) homeWarm = SpawnHere(FxLibrary3D.PickOrPlaceholder(lib.homeWarm, null, nameof(FxLibrary3D.homeWarm)));
            if (homeCold != null) homeCold.SetActive(!warm);
            // Первое тепло: Рябина призвана — холод вполсилы (во время призыва его ведёт SummonRoutine)
            if (!warm && !summoning && Has(SliceKeys3D.PrologueRjabina)) SetColdWeight(cfg.coldWeightAfterSummon);
            foreach (var go in warmOnly) if (go != null) go.SetActive(warm);
            foreach (var go in coldOnly) if (go != null) go.SetActive(!warm);

            // Рябина: после призыва стоит у своего места (во время призыва её ведёт SummonRoutine)
            if (Has(SliceKeys3D.PrologueRjabina) && ghost == null && !summoning && ghostPlace != null)
            {
                ghost = SpawnGhost();
                if (ghost != null) ghost.transform.SetPositionAndRotation(ghostPlace.position, GhostFacing());
            }

            // Ниша: чары, пока не открыта
            bool nicheClosed = !Has(SliceKeys3D.PrologueGrimoire);
            if (niche != null && nicheClosed && nicheCharm == null)
            {
                var prefab = FxLibrary3D.PickOrPlaceholder(lib.nicheCharm, lib.guideMote, nameof(FxLibrary3D.nicheCharm));
                nicheCharm = SpawnAt(prefab, niche.position, niche.rotation);
            }
            if (!nicheClosed && nicheCharm != null) { Destroy(nicheCharm); nicheCharm = null; }

            // Очаг загорелся, а пролог не закрыт (вышли из игры в паузе перед свечами) — закрыть сразу
            if (Running && S.HasFlag(SliceKeys3D.PrologueHearth) && !finishing) Finish();
        }

        /// <summary>Volume холода дома (на корне префаба homeCold, иначе в детях); нет — null</summary>
        private Volume ColdVolume()
        {
            if (homeCold == null) return null;
            var v = homeCold.GetComponent<Volume>();
            return v != null ? v : homeCold.GetComponentInChildren<Volume>(true);
        }

        private void SetColdWeight(float weight)
        {
            var v = ColdVolume();
            if (v != null) v.weight = weight;
        }

        private GameObject SpawnHere(GameObject prefab)
        {
            if (prefab == null) return null;
            var go = Instantiate(prefab, transform, false);
            go.name = prefab.name;
            return go;
        }

        private GameObject SpawnGhost()
        {
            var own = FxLibrary3D.Default.rjabinaGhost;
            var prefab = FxLibrary3D.PickOrPlaceholder(own, cfg.ghostPlaceholder, nameof(FxLibrary3D.rjabinaGhost));
            if (prefab == null) return null;
            var go = Instantiate(prefab, transform);
            go.name = "Рябина (призрак)";
            if (own == null)
            {
                // Заглушка — чужой префаб: логику и коллайдеры убираем, остаются модель и аниматор (как у Лешего)
                go.transform.localScale = prefab.transform.localScale * cfg.ghostPlaceholderScale;
                foreach (var mb in go.GetComponentsInChildren<MonoBehaviour>(true)) Destroy(mb);
                foreach (var c in go.GetComponentsInChildren<Collider>(true)) c.enabled = false;
            }
            return go;
        }

        // --- Шаги ----------------------------------------------------------------------------

        private void Update()
        {
            if (cfg == null || player == null) return;
            var s = S;
            // Калитка закрыта (К22): героиня подошла — «Сначала — дом» (не чаще gateSayCooldown)
            if (gate != null && Running)
            {
                // От края закрытой калитки (твёрдый коллайдер), а не от центра: точка старта рядом, но не вплотную
                var at = player.transform.position;
                var edge = gateBlockCollider != null ? gateBlockCollider.ClosestPoint(at) : gate.position;
                var d = at - edge;
                bool near = new Vector2(d.x, d.z).magnitude <= cfg.gateSayRadius;
                if (near && !nearGate && Time.time - gateSaidAt >= cfg.gateSayCooldown)
                {
                    SayKey(cfg.gateLockedKey);
                    gateSaidAt = Time.time;
                }
                nearGate = near;
            }
            // Первая свеча в запасе — «F — зажечь свечу», когда реплика Рябины дочитана
            if (!s.HasFlag(SliceKeys3D.HintCandleShown) && !UI.SpeechView3D.Speaking && !UI.PageCard3D.IsOpen && CandlesInStock(s) > 0)
            {
                SayKey(cfg.hintCandleKey);
                s.SetFlag(SliceKeys3D.HintCandleShown);
            }
        }

        private static int CandlesInStock(GameSession3D s)
        {
            int n = 0;
            foreach (var c in s.CandleStock) n += c;
            return n;
        }

        private static void SayKey(string key) => UI.SpeechView3D.Say(DialogueSet3D.Speaker(key), DialogueSet3D.Text(key));

        /// <summary>К24: E у круга камней со свечой — Рябина встаёт и уходит к камину</summary>
        private void Summon()
        {
            if (!CandleBurning) { SayKey(cfg.darkKey); return; }
            Core.Telemetry3D.Event("prologue_summon").At(transform.position).Send();
            summoning = true;
            S.SetFlag(SliceKeys3D.PrologueRjabina); // Медальон и ветвь — по флагу (UI.Medallion3D)
            SayKey(cfg.summonKey);
            StartCoroutine(SummonRoutine());
        }

        private IEnumerator SummonRoutine()
        {
            if (ghost == null) ghost = SpawnGhost();
            if (ghost == null || grave == null || ghostPlace == null)
            {
                summoning = false;
                Apply();
                yield break;
            }
            var lib = FxLibrary3D.Default;
            var rise = FxLibrary3D.PickOrPlaceholder(lib.rjabinaRise, null, nameof(FxLibrary3D.rjabinaRise));
            SpawnAt(rise, grave.position, grave.rotation);

            // Встаёт из-под камней, лицом к дому
            var t = ghost.transform;
            var start = grave.position;
            var look = ghostPlace.position - start;
            look.y = 0f;
            t.rotation = look.sqrMagnitude > 0.01f ? Quaternion.LookRotation(look) : grave.rotation;
            // Вместе с подъёмом спадает холод дома (первое тепло)
            var coldVolume = ColdVolume();
            float coldFrom = coldVolume != null ? coldVolume.weight : 1f;
            for (float e = 0f; e < cfg.ghostRiseSeconds; e += Time.deltaTime)
            {
                float k = e / cfg.ghostRiseSeconds;
                t.position = start + Vector3.down * cfg.ghostRiseDepth * (1f - k);
                if (coldVolume != null) coldVolume.weight = Mathf.Lerp(coldFrom, cfg.coldWeightAfterSummon, k);
                yield return null;
            }
            t.position = start;
            SetColdWeight(cfg.coldWeightAfterSummon);
            yield return new WaitForSeconds(cfg.ghostLingerSeconds);

            // К камину по NavMesh; пути нет — переносится
            var path = new NavMeshPath();
            bool walk = NavMesh.SamplePosition(start, out var from, cfg.circleRadius, NavMesh.AllAreas)
                        && NavMesh.SamplePosition(ghostPlace.position, out var to, cfg.circleRadius, NavMesh.AllAreas)
                        && NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, path)
                        && path.status == NavMeshPathStatus.PathComplete;
            if (walk)
                foreach (var corner in path.corners)
                    while ((corner - t.position).sqrMagnitude > 0.0025f)
                    {
                        Step(t, corner);
                        yield return null;
                    }
            else
            {
                // NavMesh в сцене нет (дом без мороков): идёт к дому по прямой и растворяется — появляется у камина
                var toward = new Vector3(ghostPlace.position.x, start.y, ghostPlace.position.z);
                for (float e = 0f; e < cfg.ghostNoPathWalkSeconds; e += Time.deltaTime)
                {
                    Step(t, toward);
                    yield return null;
                }
            }
            t.SetPositionAndRotation(ghostPlace.position, GhostFacing());
            summoning = false;
        }

        private void Step(Transform t, Vector3 to)
        {
            var dir = to - t.position;
            var flat = new Vector3(dir.x, 0f, dir.z);
            if (flat.sqrMagnitude > 0.0001f)
                t.rotation = Quaternion.RotateTowards(t.rotation, Quaternion.LookRotation(flat), cfg.ghostTurnSpeed * Time.deltaTime);
            t.position = Vector3.MoveTowards(t.position, to, cfg.ghostWalkSpeed * Time.deltaTime);
        }

        /// <summary>К25: E у ниши со свечой — чары спадают, гримуар, карточка страницы Огня, дар Огонь</summary>
        private void OpenNiche()
        {
            if (!CandleBurning) { SayKey(cfg.darkKey); return; }
            var lib = FxLibrary3D.Default;
            var open = FxLibrary3D.PickOrPlaceholder(lib.nicheOpen, null, nameof(FxLibrary3D.nicheOpen));
            SpawnAt(open, niche.position, niche.rotation);
            if (nicheCharm != null) { Destroy(nicheCharm); nicheCharm = null; }
            Core.Telemetry3D.Event("page_found").Str("page", cfg.nicheObject).Str("gift", cfg.giftId).At(niche.position).Send();
            UI.PageCard3D.Show(cfg.giftId, DialogueSet3D.Text(cfg.pageTitleKey), DialogueSet3D.Speaker(cfg.pageBodyKey), DialogueSet3D.Text(cfg.pageBodyKey),
                DialogueSet3D.Text(cfg.pageGiftKey), () =>
                {
                    var s = S;
                    s.SetFlag(SliceKeys3D.PrologueGrimoire);
                    s.GiveGift(cfg.giftId);
                    SayKey(cfg.fireSaidKey);
                });
        }

        /// <summary>К26: искра в холодный очаг. true — очаг вспыхнул (искра гаснет)</summary>
        public bool SparkHearth()
        {
            if (!HearthWantsSpark) return false;
            Core.Telemetry3D.Event("prologue_hearth").Send();
            var lib = FxLibrary3D.Default;
            SpawnAt(FxLibrary3D.PickOrPlaceholder(lib.hearthIgnite, null, nameof(FxLibrary3D.hearthIgnite)), hearthFlamePos, hearthFlameRot);
            S.SetFlag(SliceKeys3D.PrologueHearth); // Apply: огонь, тёплый дом; затем Finish
            return true;
        }

        private void Finish()
        {
            finishing = true;
            StartCoroutine(FinishRoutine());
        }

        /// <summary>Рябина отдаёт свои свечи; мана полная; калитка открыта</summary>
        private IEnumerator FinishRoutine()
        {
            yield return new WaitForSeconds(cfg.candlesDelay);
            var s = S;
            s.AddPrologueCandles();
            if (cfg.refillMana)
            {
                if (Mana3D.Current != null) Mana3D.Current.RestoreFull();
                else s.Mana = Core.BalanceProfile3D.Active.manaMax;
            }
            SayKey(cfg.candlesKey);
            s.SetFlag(SliceKeys3D.PrologueDone);
            Core.Telemetry3D.Event("prologue_done").Send();
            finishing = false;
        }

        // --- Отладка (К27) ------------------------------------------------------------------

        /// <summary>F1: пропустить пролог — флаги шагов, Огонь, свечи Рябины, мана полная. false — уже пройден</summary>
        public static bool Skip()
        {
            var s = GameSession3D.Instance;
            if (s.HasFlag(SliceKeys3D.PrologueDone)) return false;
            s.MarkPrologueDone(true);
            if (Mana3D.Current != null) Mana3D.Current.RestoreFull();
            else s.Mana = Core.BalanceProfile3D.Active.manaMax;
            return true;
        }
    }
}
