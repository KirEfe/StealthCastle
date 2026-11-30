using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Этажи дома (L9, правила Д9 и Д19). Пока героиня в доме (над его площадью):
    /// всё выше её этажа и крыша не рисуются (остаются тени — в доме не становится светло, как на улице);
    /// на её этаже стены из группы «опускаемых» показаны цоколем (верх Visual_Upper скрыт) — видно весь пол.
    /// Снаружи дом целый. Этаж — по высоте ног героини. Настройки — в инспекторе.
    /// </summary>
    public class HouseFloors3D : MonoBehaviour
    {
        [Serializable]
        public class Level
        {
            public string name;
            [Tooltip("Высота пола этажа, м (мировая)")] public float baseY;
            [Tooltip("Всё содержимое этажа: пол, стены, мебель")] public Transform root;
            [Tooltip("Стены, которые на своём этаже опускаются до цоколя (все, кроме северных и восточных наружных)")]
            public Transform lowWalls;
        }

        /// <summary>Галерея над полом (Д26, полати): видна, но скрывается, пока героиня под ней</summary>
        [Serializable]
        public class Overhead
        {
            public string name;
            public Transform root;
            [Tooltip("Центр кольца (мировые X, Z)")] public Vector2 center;
            [Tooltip("Кольцо от–до, м")] public float rMin, rMax;
            [Tooltip("Дуга от–до, градусы от +X против часовой (мировые)")] public float angleFrom, angleTo;
            [Tooltip("Высота настила (мировая), м: ноги ниже — героиня под галереей")] public float deckY;
            [Tooltip("Индекс этажа, к которому относится галерея: на этажах ниже — скрыта (Д9)")] public int level;
            [NonSerialized] public bool hidden;
        }

        public List<Level> levels = new();
        public List<Overhead> overheads = new();
        [Tooltip("Круглый дом (пень): радиус площади вокруг circleCenter, м; 0 — только прямоугольник footprint")]
        public float circleRadius;
        public Vector2 circleCenter;
        [Tooltip("Крыша — скрывается на любом этаже внутри дома")] public Transform roof;
        [Tooltip("Площадь дома по полу (мировые X, Z): внутри — этажность работает")] public Rect footprint;
        [Tooltip("Запас к площади дома, м")] public float margin = 0.3f;
        [Tooltip("Ноги выше пола этажа на столько — уже этот этаж (лестница), м")] public float levelTolerance = 0.6f;
        [Tooltip("Нет коллайдера героини: ноги ниже её центра на столько, м")] public float feetBelowPivot = 0.9f;
        [Tooltip("Под галереей: запас к кольцу по радиусу, м")] public float overheadRingMargin = 0.4f;
        [Tooltip("Под галереей: ноги ниже настила хотя бы на столько, м")] public float overheadClearance = 0.5f;

        private Transform player;
        private Collider playerCollider;
        private int current = int.MinValue;
        private readonly Dictionary<Renderer, ShadowCastingMode> original = new();

        private void Update()
        {
            if (player == null)
            {
                var pc = FindFirstObjectByType<Player.PlayerController3D>();
                if (pc == null) return;
                player = pc.transform;
                playerCollider = pc.GetComponent<Collider>();
            }
            var p = player.position;
            var area = new Rect(footprint.x - margin, footprint.y - margin, footprint.width + margin * 2f, footprint.height + margin * 2f);
            var p2 = new Vector2(p.x, p.z);
            bool insideHouse = area.Contains(p2) || circleRadius > 0f && (p2 - circleCenter).magnitude <= circleRadius + margin;
            int level = -1;
            if (insideHouse)
            {
                float feet = playerCollider != null ? playerCollider.bounds.min.y : p.y - feetBelowPivot;
                for (int i = 0; i < levels.Count; i++) if (feet + levelTolerance >= levels[i].baseY) level = i;
                if (level < 0) level = 0;
            }
            if (level != current) Apply(level);
            UpdateOverheads(p2, playerCollider != null ? playerCollider.bounds.min.y : p.y - feetBelowPivot);
        }

        private void UpdateOverheads(Vector2 p, float feet)
        {
            foreach (var o in overheads)
            {
                if (o.root == null) continue;
                var d = p - o.center;
                float r = d.magnitude, a = Mathf.Repeat(Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg, 360f);
                bool inArc = Mathf.Repeat(a - o.angleFrom, 360f) <= Mathf.Repeat(o.angleTo - o.angleFrom, 360f);
                bool under = inArc && r >= o.rMin - overheadRingMargin && r <= o.rMax + overheadRingMargin && feet < o.deckY - overheadClearance;
                bool below = current >= 0 && current < o.level;
                bool hide = under || below;
                if (hide == o.hidden) continue;
                o.hidden = hide;
                SetVisible(o.root, !hide);
            }
        }

        /// <summary>Текущий этаж героини (−1 — снаружи)</summary>
        public int CurrentLevel => current;

        private void Apply(int level)
        {
            current = level;
            bool inside = level >= 0;
            for (int i = 0; i < levels.Count; i++)
            {
                var l = levels[i];
                if (l.root != null) SetVisible(l.root, !(inside && i > level));
                if (l.lowWalls != null && !(inside && i > level))
                {
                    bool lowered = inside && i == level;
                    foreach (var r in l.lowWalls.GetComponentsInChildren<Renderer>(true))
                        if (r.transform.name == "Visual_Upper" || r.transform.parent != null && r.transform.parent.name == "Visual_Upper")
                            SetVisible(r, !lowered);
                }
            }
            if (roof != null) SetVisible(roof, !inside);
        }

        private void SetVisible(Transform root, bool visible)
        {
            foreach (var r in root.GetComponentsInChildren<Renderer>(true)) SetVisible(r, visible);
        }

        /// <summary>Скрыть = только тень (ShadowsOnly), показать — как было</summary>
        private void SetVisible(Renderer r, bool visible)
        {
            if (!original.ContainsKey(r)) original[r] = r.shadowCastingMode;
            r.shadowCastingMode = visible ? original[r] : ShadowCastingMode.ShadowsOnly;
        }
    }
}
