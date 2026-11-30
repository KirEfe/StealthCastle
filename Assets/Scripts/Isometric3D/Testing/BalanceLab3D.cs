using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEngine;

namespace StealthCastle.Isometric3D.Testing
{
    /// <summary>
    /// Лаборатория баланса: один кусок, стражи патрулируют на ускоренном времени,
    /// на полу копится тепловая карта — какую долю времени клетку видит хотя бы один страж.
    /// Видимость считается как в EnemyAI3D.CanSeePlayer: дальность, угол от ViewForward, луч от центра стража.
    /// Игрок-заглушка стоит далеко: стражи без игрока не двигаются, а этого никогда не увидят.
    /// Сцену собирает StealthCastle/3D/Balance Lab/Create Lab Scene.
    /// </summary>
    public class BalanceLab3D : MonoBehaviour
    {
        public class Result
        {
            public string piece;
            public int guards;
            public float simSeconds;
            public float coverage;     // Доля проходимых клеток, которые хоть раз видели
            public float meanExposure; // Средняя доля времени под взглядом по проходимым клеткам
            public float hotShare;     // Доля клеток, которые видят ≥ HotThreshold времени
            public float pathMean;     // Средняя видимость клеток кратчайшего пути между проёмами
            public float pathMax;      // Самая «горячая» клетка на этом пути

            public override string ToString() =>
                $"{piece}: guards {guards}, seen {coverage:P0}, mean {meanExposure:P0}, hot {hotShare:P0}, " +
                $"path mean {pathMean:P0} max {pathMax:P0}";
        }

        public const float HotThreshold = 0.5f;

        [SerializeField] private List<GameObject> pieces = new List<GameObject>();
        [SerializeField] private int pieceIndex;
        [SerializeField, Range(1f, 20f)] private float timeScale = 8f;
        [SerializeField] private float simSeconds = 90f; // Игровых секунд: несколько кругов патруля
        [SerializeField] private float sampleInterval = 0.1f;
        [SerializeField] private LayerMask wallMask; // Как у генератора: стражи обходят стены

        private GameObject pieceInstance;
        private GameObject dummyPlayer;
        private readonly List<Enemies.EnemyAI3D> guards = new List<Enemies.EnemyAI3D>();
        private WalkabilityCheck3D.Report report;
        private float[] seenTime;
        private int[] stamp;
        private int sampleId;
        private float simTime;
        private float sampleTimer;
        private float meshTimer;
        private Mesh heatMesh;
        private GUIStyle boxStyle;
        private GUIStyle labelStyle;

        public bool IsDone { get; private set; }
        public Result LastResult { get; private set; }
        public int PieceCount => pieces.Count;
        public int PieceIndex => pieceIndex;

        public void SetPieces(List<GameObject> list) => pieces = list;

        private void Start() => Load(pieceIndex);

        public void Load(int index)
        {
            if (pieces.Count == 0) return;
            pieceIndex = (index % pieces.Count + pieces.Count) % pieces.Count;

            if (pieceInstance != null) DestroyImmediate(pieceInstance);
            if (dummyPlayer == null) dummyPlayer = new GameObject("LabDummyPlayer");
            dummyPlayer.transform.position = new Vector3(0f, 0.9f, -1000f);

            pieceInstance = Instantiate(pieces[pieceIndex], Vector3.zero, Quaternion.identity, transform);
            pieceInstance.name = pieces[pieceIndex].name;
            // Стражи ходят по NavMesh, как в игре: сетка — по куску (ребёнок лаборатории)
            var surface = GetComponent<Unity.AI.Navigation.NavMeshSurface>();
            if (surface == null) surface = LevelGenerator3D.CreateSurface(gameObject); // `??` с объектами Unity не работает
            Physics.SyncTransforms();
            surface.BuildNavMesh();
            guards.Clear();
            foreach (var guard in pieceInstance.GetComponentsInChildren<Enemies.EnemyAI3D>())
            {
                guard.PlayerTransform = dummyPlayer.transform;
                guard.SetWallMask(wallMask);
                guards.Add(guard);
            }

            report = WalkabilityCheck3D.AnalyzePiece(pieceInstance.GetComponent<LevelPiece3D>(), WalkabilityGrid3D.Settings.Default);
            int cells = report.grid.Width * report.grid.Height;
            seenTime = new float[cells];
            stamp = new int[cells];
            sampleId = 0;
            simTime = sampleTimer = meshTimer = 0f;
            IsDone = false;
            LastResult = null;
            Time.timeScale = timeScale;
            FrameCamera();
        }

        public void Restart() => Load(pieceIndex);

        private void FrameCamera()
        {
            var cam = Camera.main;
            if (cam == null) return;
            cam.orthographic = true;
            cam.orthographicSize = 8.5f;
            cam.transform.rotation = Quaternion.Euler(65f, 45f, 0f);
            cam.transform.position = pieceInstance.transform.position - cam.transform.forward * 40f;
        }

        private void Update()
        {
            if (report == null || IsDone) { DrawHeat(); return; }

            simTime += Time.deltaTime;
            sampleTimer += Time.deltaTime;
            while (sampleTimer >= sampleInterval)
            {
                sampleTimer -= sampleInterval;
                Sample();
            }

            meshTimer += Time.unscaledDeltaTime;
            if (simTime >= simSeconds) Finish();
            else if (meshTimer > 0.5f)
            {
                meshTimer = 0f;
                RebuildMesh();
            }
            DrawHeat();
        }

        /// <summary>Отмечает клетки, которые сейчас видит хотя бы один страж</summary>
        private void Sample()
        {
            var grid = report.grid;
            sampleId++;
            foreach (var guard in guards)
            {
                if (guard == null || !guard.isActiveAndEnabled) continue;
                var eye = guard.transform.position;
                float range = guard.VisionRange;
                float halfFov = guard.FovDegrees * 0.5f;
                var forward = guard.ViewForward;
                var min = grid.CellOf(eye - new Vector3(range, 0f, range));
                var max = grid.CellOf(eye + new Vector3(range, 0f, range));
                for (int z = Mathf.Max(0, min.y); z <= Mathf.Min(grid.Height - 1, max.y); z++)
                {
                    for (int x = Mathf.Max(0, min.x); x <= Mathf.Min(grid.Width - 1, max.x); x++)
                    {
                        int index = z * grid.Width + x;
                        if (stamp[index] == sampleId || !WalkabilityGrid3D.IsWalkable(grid[x, z])) continue;
                        var target = grid.CellCenter(new Vector2Int(x, z));
                        target.y = eye.y; // Центр капсулы игрока на той же высоте, что и центр стража
                        var toTarget = target - eye;
                        float distance = toTarget.magnitude;
                        if (distance > range || Vector3.Angle(forward, toTarget) > halfFov) continue;
                        if (distance > 0.01f && Physics.Raycast(eye, toTarget / distance, distance, guard.ObstacleMask)) continue;
                        stamp[index] = sampleId;
                        seenTime[index] += sampleInterval;
                    }
                }
            }
        }

        private float Exposure(int index) => simTime > 0f ? Mathf.Clamp01(seenTime[index] / simTime) : 0f;

        private void Finish()
        {
            IsDone = true;
            Time.timeScale = 1f;
            var grid = report.grid;
            int walkable = 0, seen = 0, hot = 0;
            float exposureSum = 0f;
            for (int i = 0; i < seenTime.Length; i++)
            {
                if (!WalkabilityGrid3D.IsWalkable(grid[i % grid.Width, i / grid.Width])) continue;
                walkable++;
                float e = Exposure(i);
                exposureSum += e;
                if (e > 0f) seen++;
                if (e >= HotThreshold) hot++;
            }

            float pathSum = 0f, pathMax = 0f;
            int pathCells = 0;
            foreach (var path in report.Paths)
            {
                foreach (var c in path)
                {
                    float e = Exposure(c.y * grid.Width + c.x);
                    pathSum += e;
                    pathMax = Mathf.Max(pathMax, e);
                    pathCells++;
                }
            }

            LastResult = new Result
            {
                piece = pieceInstance.name,
                guards = guards.Count,
                simSeconds = simTime,
                coverage = walkable > 0 ? (float)seen / walkable : 0f,
                meanExposure = walkable > 0 ? exposureSum / walkable : 0f,
                hotShare = walkable > 0 ? (float)hot / walkable : 0f,
                pathMean = pathCells > 0 ? pathSum / pathCells : 0f,
                pathMax = pathMax,
            };
            RebuildMesh();
            Debug.Log("[BalanceLab3D] " + LastResult);
        }

        private static readonly Color SafeColor = new Color(0.2f, 0.55f, 1f, 0.3f);
        private static readonly Color WarmColor = new Color(1f, 0.9f, 0.2f, 0.5f);
        private static readonly Color HotColor = new Color(1f, 0.1f, 0.05f, 0.8f);

        private void RebuildMesh()
        {
            var grid = report.grid;
            heatMesh = grid.BuildOverlayMesh(c =>
            {
                if (!WalkabilityGrid3D.IsWalkable(grid[c])) return null;
                float e = Exposure(c.y * grid.Width + c.x);
                if (e <= 0f) return SafeColor;
                // Шкала до HotThreshold: всё, что видно половину времени и больше, — красное
                return Color.Lerp(WarmColor, HotColor, Mathf.Clamp01(e / HotThreshold));
            }, heatMesh);
        }

        private void DrawHeat()
        {
            if (heatMesh == null) return;
            var material = WalkabilityGrid3D.OverlayMaterial;
            material.SetInt("_ZTest", (int)UnityEngine.Rendering.CompareFunction.LessEqual);
            Graphics.DrawMesh(heatMesh, Matrix4x4.identity, material, 0);
        }

        private void OnDestroy()
        {
            Time.timeScale = 1f;
            if (heatMesh != null) Destroy(heatMesh);
        }

        private void OnGUI()
        {
            if (pieces.Count == 0) return;
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            EnsureStyles();

            GUILayout.BeginArea(new Rect(12f, 12f, 380f, 250f), boxStyle);
            GUILayout.Label($"<b>ЛАБОРАТОРИЯ</b>   {pieces[pieceIndex].name}  ({pieceIndex + 1}/{pieces.Count})", labelStyle);
            GUILayout.Label(IsDone
                ? $"Готово: {simTime:0} с патруля, стражей: {guards.Count}"
                : $"Симуляция {simTime:0}/{simSeconds:0} с  (×{timeScale:0})", labelStyle);
            if (LastResult != null)
            {
                GUILayout.Label(
                    $"Видели хоть раз: {LastResult.coverage:P0} пола\n" +
                    $"Средняя видимость: {LastResult.meanExposure:P0} времени\n" +
                    $"Горячие (видны ≥ {HotThreshold:P0} времени): {LastResult.hotShare:P0}\n" +
                    $"Путь между проёмами: в среднем {LastResult.pathMean:P0}, худшая клетка {LastResult.pathMax:P0}", labelStyle);
            }
            GUILayout.Label("<color=#5AA0FF>синий</color> не видели   <color=#FFE040>жёлтый</color> редко   <color=#FF3020>красный</color> ≥ половины времени", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Button("< Назад")) Load(pieceIndex - 1);
                if (GUILayout.Button("Заново")) Restart();
                if (GUILayout.Button("Далее >")) Load(pieceIndex + 1);
            }
            GUILayout.EndArea();
        }

        private void EnsureStyles()
        {
            if (boxStyle != null) return;
            var background = new Texture2D(1, 1);
            background.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.8f));
            background.Apply();
            boxStyle = new GUIStyle(GUI.skin.box) { padding = new RectOffset(10, 10, 8, 8) };
            boxStyle.normal.background = background;
            labelStyle = new GUIStyle(GUI.skin.label) { richText = true, fontSize = 13 };
            labelStyle.normal.textColor = Color.white;
        }
    }
}
