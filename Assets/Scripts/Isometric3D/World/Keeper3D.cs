using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Хранитель леса (К4, К7, ЛД10): следит за флагом «пришёл в себя». Переключает дочерние состояния (груда → поднялся),
    /// один раз ослабляет туман во всём лесу (GameSession3D.SaveKeeper) и включает приют без тумана.
    /// Разговор — отдельно (Talkable3D на том же объекте). Вешает SliceProfile3D.Bind.
    /// Живой Леший (блок 3): поднявшийся дед бродит по точкам Places/KeeperWalk (формат — 04 §9) внутри границы,
    /// на точке делает «дело» (State аниматора 10 + клип), героиня рядом — останавливается и смотрит на неё.
    /// Ходит только модель Risen (на метке — кольцо грибов), разговор идёт за ней (Talkable3D.Anchor). Числа — SliceProfile3D.keeper
    /// </summary>
    public class Keeper3D : MonoBehaviour
    {
        private SliceProfile3D.Keeper data;
        private FogClearing3D refuge;
        private GameObject heap, risen;

        // Прогулка
        private struct WalkPoint { public Vector3 position; public Vector3 forward; public string deed; }
        private readonly List<WalkPoint> points = new List<WalkPoint>();
        private readonly List<Vector2> border = new List<Vector2>();
        private readonly List<Vector3> path = new List<Vector3>();
        private Player.CharacterAnimDriver3D driver;
        private Talkable3D talkable;
        private Transform heroine;
        private NavMeshPath navPath;
        private int groundMask;
        private bool walking;      // false — стоит на точке
        private int at = -1;       // точка, где стоит (или куда идёт)
        private int pathIndex;
        private float timer;       // пауза на точке / задержка после «поднялся»
        private int chore = -1;

        public void Init(SliceProfile3D.Keeper keeper, Transform refugeAt)
        {
            data = keeper;
            heap = Child(keeper.heapChild) ?? Place(keeper.heapPrefab, keeper.heapChild, keeper.heapScale, keeper.heapOffset, keeper.heapEuler);
            risen = Child(keeper.risenChild) ?? Place(keeper.risenPrefab, keeper.risenChild, keeper.risenScale, keeper.risenOffset, keeper.risenEuler);
            if (refuge == null)
            {
                // Логический круг тумана, не визуал: FogClearing3D только считает силу тумана
                var go = new GameObject("Приют Хранителя");
                go.transform.SetParent(refugeAt, false);
                refuge = go.AddComponent<FogClearing3D>();
            }
            refuge.factor = keeper.refugeFactor;
            refuge.radius = keeper.refugeRadius;
            refuge.edge = keeper.refugeEdge;
            ReadWalk();
            Apply();
        }

        /// <summary>Поставить вид состояния из префаба внутрь метки; логику префаба (MonoBehaviour) убрать — остаются модель и Animator</summary>
        private GameObject Place(GameObject prefab, string childName, float scale, Vector3 offset, Vector3 euler)
        {
            if (prefab == null) return null;
            var go = Instantiate(prefab, transform);
            go.name = childName;
            go.transform.localPosition = offset;
            go.transform.localRotation = Quaternion.Euler(euler);
            go.transform.localScale = prefab.transform.localScale * scale;
            // Драйвер анимации оставляем: им дед ходит и делает дела (State)
            foreach (var mb in go.GetComponentsInChildren<MonoBehaviour>(true))
                if (!(mb is Player.CharacterAnimDriver3D)) Destroy(mb);
            foreach (var c in go.GetComponentsInChildren<Collider>(true)) c.enabled = false;
            return go;
        }

        private GameObject Child(string childName)
        {
            if (string.IsNullOrEmpty(childName)) return null;
            var t = transform.Find(childName);
            return t != null ? t.gameObject : null;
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

        private void Apply()
        {
            if (data == null) return;
            var s = GameSession3D.Instance;
            bool saved = s.HasFlag(data.savedFlag);
            if (heap != null) heap.SetActive(!saved);
            if (risen != null) risen.SetActive(saved);
            if (refuge != null) refuge.gameObject.SetActive(saved);
            if (talkable == null) talkable = GetComponent<Talkable3D>();
            if (talkable != null) talkable.Anchor = saved && risen != null ? risen.transform : null;
            if (saved && risen != null && driver == null)
            {
                driver = risen.GetComponentInChildren<Player.CharacterAnimDriver3D>();
                if (driver != null) driver.MatchSpeedWithoutBody = true;
                timer = data.walkStartDelay;
                at = Nearest(risen.transform.position);
            }
            if (saved && !s.HasFlag(data.countedFlag))
            {
                s.SetFlag(data.countedFlag); // Сначала флаг: SaveKeeper → ProgressChanged → Apply не должен посчитать дважды
                s.SaveKeeper();
                Core.Telemetry3D.Event("keeper_awake").Str("who", name).At(transform.position).Send();
            }
        }

        // --- Прогулка (живой Леший) ---------------------------------------------------------

        private void ReadWalk()
        {
            points.Clear();
            border.Clear();
            groundMask = LayerMask.GetMask("Ground");
            if (string.IsNullOrEmpty(data.walkObject)) return;
            var root = GameObject.Find(data.walkObject);
            if (root == null)
            {
                Debug.LogWarning($"[Keeper3D] Нет объекта прогулки «{data.walkObject}» (SliceProfile3D.keeper.walkObject) — дед стоит у метки");
                return;
            }
            var borderMarks = new List<Transform>();
            foreach (Transform t in root.transform)
            {
                if (t.name.StartsWith("Border_")) { borderMarks.Add(t); continue; }
                if (!t.name.StartsWith("Point_")) continue;
                var parts = t.name.Split('_');
                var forward = t.forward; forward.y = 0f;
                points.Add(new WalkPoint
                {
                    position = t.position,
                    forward = forward.sqrMagnitude > 0.001f ? forward.normalized : Vector3.forward,
                    deed = parts.Length > 2 ? parts[2] : "",
                });
            }
            borderMarks.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            foreach (var t in borderMarks) border.Add(new Vector2(t.position.x, t.position.z));
            if (border.Count < 3) border.Clear(); // Границы нет — ходит по точкам как есть
            if (points.Count == 0) Debug.LogWarning($"[Keeper3D] В «{data.walkObject}» нет точек Point_NN_<дело> — дед стоит у метки");
        }

        private void Update()
        {
            if (data == null || driver == null || risen == null || !risen.activeInHierarchy || points.Count == 0) return;
            var body = risen.transform;
            if (heroine == null)
            {
                var player = FindFirstObjectByType<Player.PlayerController3D>();
                if (player != null) heroine = player.transform;
            }
            // Героиня рядом — дело бросил, стоит и смотрит на неё; таймеры стоят
            if (heroine != null && data.faceHeroineRadius > 0f)
            {
                var d = heroine.position - body.position;
                d.y = 0f;
                if (d.magnitude < data.faceHeroineRadius)
                {
                    driver.ForcedState = -1;
                    Turn(body, d);
                    return;
                }
            }
            if (!walking)
            {
                driver.ForcedState = chore >= 0 ? data.choreStateBase + chore : -1;
                if (at >= 0) Turn(body, points[at].forward);
                timer -= Time.deltaTime;
                if (timer > 0f) return;
                if (PlanNext(body.position)) { walking = true; driver.ForcedState = -1; chore = -1; timer = data.walkRiseSeconds; }
                else timer = Random.Range(data.walkPause.x, data.walkPause.y);
                return;
            }
            // Идёт по углам пути; сначала встаёт из позы дела (аниматор переходит в покой), потом шагает
            driver.ForcedState = -1;
            if (timer > 0f) { timer -= Time.deltaTime; return; }
            var target = path[pathIndex];
            var step = target - body.position;
            step.y = 0f;
            float move = data.walkSpeed * Time.deltaTime;
            if (step.magnitude <= move)
            {
                Place(body, target);
                if (++pathIndex >= path.Count) Arrive();
                return;
            }
            Turn(body, step);
            Place(body, body.position + step.normalized * move);
        }

        private void Arrive()
        {
            walking = false;
            chore = data.PickChore(points[at].deed);
            if (chore >= data.choreCount) chore = -1;
            timer = Random.Range(data.walkPause.x, data.walkPause.y);
        }

        /// <summary>Следующая точка — случайная другая; путь по NavMesh (нет сетки — прямо) целиком внутри границы</summary>
        private bool PlanNext(Vector3 from)
        {
            int count = points.Count;
            if (count < 2) return false;
            int start = Random.Range(0, count);
            for (int k = 0; k < count; k++)
            {
                int i = (start + k) % count;
                if (i == at || !BuildPath(from, points[i].position)) continue;
                at = i;
                pathIndex = 0;
                return true;
            }
            return false;
        }

        private bool BuildPath(Vector3 from, Vector3 to)
        {
            path.Clear();
            navPath ??= new NavMeshPath();
            if (NavMesh.SamplePosition(from, out var a, 1f, NavMesh.AllAreas) && NavMesh.SamplePosition(to, out var b, 1f, NavMesh.AllAreas)
                && NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, navPath) && navPath.status == NavMeshPathStatus.PathComplete)
            {
                var corners = navPath.corners;
                for (int i = 1; i < corners.Length; i++) path.Add(corners[i]);
                if (path.Count > 0) path[path.Count - 1] = to; // Встать точно на точку
            }
            if (path.Count == 0) path.Add(to);
            var prev = from;
            foreach (var c in path)
            {
                if (!Inside(c) || !Inside((prev + c) * 0.5f)) { path.Clear(); return false; }
                prev = c;
            }
            return true;
        }

        /// <summary>Внутри границы прогулки (многоугольник Border_NN в плоскости XZ); границы нет — везде</summary>
        private bool Inside(Vector3 p)
        {
            if (border.Count < 3) return true;
            bool inside = false;
            for (int i = 0, j = border.Count - 1; i < border.Count; j = i++)
            {
                var a = border[i];
                var b = border[j];
                if ((a.y > p.z) != (b.y > p.z) && p.x < (b.x - a.x) * (p.z - a.y) / (b.y - a.y) + a.x) inside = !inside;
            }
            return inside;
        }

        private int Nearest(Vector3 position)
        {
            int best = -1;
            float bestDistance = float.MaxValue;
            for (int i = 0; i < points.Count; i++)
            {
                var d = points[i].position - position;
                d.y = 0f;
                if (d.sqrMagnitude < bestDistance) { bestDistance = d.sqrMagnitude; best = i; }
            }
            return best;
        }

        private void Turn(Transform body, Vector3 direction)
        {
            direction.y = 0f;
            if (direction.sqrMagnitude < 0.0001f) return;
            // risenEuler — только поза стоящего у метки (лицом к камере), модель смотрит по своей оси Z
            var goal = Quaternion.LookRotation(direction.normalized);
            body.rotation = Quaternion.RotateTowards(body.rotation, goal, data.walkTurnSpeed * Time.deltaTime);
        }

        /// <summary>Поставить на землю (луч вниз по слою Ground) со смещением risenOffset по высоте</summary>
        private void Place(Transform body, Vector3 position)
        {
            if (groundMask != 0 && Physics.Raycast(position + Vector3.up * 3f, Vector3.down, out var hit, 8f, groundMask, QueryTriggerInteraction.Ignore))
                position.y = hit.point.y;
            body.position = position + Vector3.up * data.risenOffset.y;
        }
    }
}
