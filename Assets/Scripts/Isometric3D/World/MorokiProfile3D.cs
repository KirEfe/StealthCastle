using System;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Мороки — порождения тумана (docs/03_WORLD §6): бесплотные, везде, сильнее ночью, боятся света; их не убивают —
    /// развеивают (искра). Касание отнимает ману, а не жизнь: проигрыш — только мана на нуле в тумане («морок забирает»).
    /// Активный профиль: Resources/MorokiProfile3D (Assets/Prefabs/Isometric3D/Resources/MorokiProfile3D.asset) —
    /// сам ассет: правки в инспекторе в Play mode применяются сразу и остаются.
    /// Сейчас — анчутки (заглушка вида по концепту Concepts/Creatures/moroki_anchutki.jpg)
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Moroki Profile", fileName = "MorokiProfile3D")]
    public class MorokiProfile3D : ScriptableObject
    {
        [Serializable]
        public class Anchutka
        {
            [Header("Стая")]
            [Tooltip("Сколько бесенят в стае: от и до")]
            public Vector2Int flockSize = new Vector2Int(3, 5);
            [Tooltip("Сколько бесенят бросаются одновременно (остальные кружат)")]
            [Min(1)] public int maxAttackers = 1;
            [Tooltip("Пауза между бросками стаи, с: от и до")]
            public Vector2 attackInterval = new Vector2(1.4f, 2.4f);
            [Tooltip("Стая развеяна целиком — снова соберётся из тумана со сменой суток")]
            public bool regrowOnPhaseChange = true;

            [Header("Чутьё")]
            [Tooltip("Замечают героиню ближе этого, м (туман им не мешает — они из него)")]
            [Min(0f)] public float noticeRadius = 10f;
            [Tooltip("Героиня дальше этого от гнезда — бросают и возвращаются, м")]
            [Min(0f)] public float leashRadius = 22f;
            [Tooltip("Бросаются только бесенята, которых видно в кадре (К12): игрок видит угрозу до первого броска")]
            public bool dashOnlyOnScreen = true;
            [Tooltip("Запас от края кадра внутрь, доля экрана: у самого края бросок ещё не начинается")]
            [Range(0f, 0.3f)] public float onScreenMargin = 0.05f;

            [Header("Движение")]
            [Tooltip("Бродят у гнезда в этом радиусе, м")]
            [Min(0f)] public float wanderRadius = 4f;
            [Min(0f)] public float wanderSpeed = 1.5f;
            [Tooltip("Кружат вокруг героини на этом расстоянии, м")]
            [Min(0.5f)] public float orbitRadius = 3.6f;
            [Tooltip("Каждый кружит на своём расстоянии: ± столько к радиусу, м")]
            [Min(0f)] public float orbitRadiusJitter = 0.5f;
            [Tooltip("Ближе этого к героине не кружат, м")]
            [Min(0f)] public float minOrbitRadius = 0.5f;
            [Tooltip("Скорость кружения, м/с")]
            [Min(0f)] public float orbitSpeed = 3.2f;
            [Tooltip("Догоняя круг, летят быстрее кружения во столько раз")]
            [Min(0f)] public float orbitCatchUp = 1.6f;
            [Tooltip("Отлёт после броска: доля скорости броска")]
            [Min(0f)] public float recoverSpeedFactor = 0.6f;
            [Tooltip("Поворот к цели, чем больше — тем резче")]
            [Min(0f)] public float turnSpeed = 10f;
            [Tooltip("Высота над землёй, м")]
            [Min(0f)] public float hoverHeight = 0.9f;
            [Tooltip("Покачивание вверх-вниз, м")]
            [Min(0f)] public float bob = 0.15f;
            [Tooltip("Частота покачивания, рад/с")]
            [Min(0f)] public float bobSpeed = 3f;
            [Tooltip("Ночью мороки сильнее: скорость умножается")]
            [Min(0f)] public float nightSpeed = 1.25f;

            [Header("Бросок (касание отнимает ману)")]
            [Tooltip("Замах: замирает и разгорается глазами, с. Окно для искры и для шага в сторону")]
            [Min(0f)] public float windup = 0.5f;
            [Tooltip("Скорость броска, м/с — летит туда, где героиня была в конце замаха")]
            [Min(0.1f)] public float dashSpeed = 9f;
            [Tooltip("Пролетает дальше точки, м")]
            [Min(0f)] public float dashOvershoot = 1.5f;
            [Tooltip("Касание ближе этого, м")]
            [Min(0.05f)] public float touchRadius = 0.75f;
            [Tooltip("Сколько маны отнимает касание")]
            [Min(0f)] public float touchMana = 6f;
            [Tooltip("После броска отлетает обратно на круг, с")]
            [Min(0f)] public float recover = 0.8f;
            [Tooltip("Звук замаха (FxLibrary3D.anchutkaWindup) у скольких бесят одновременно, не больше — иначе стая сливается в шум")]
            [Min(0)] public int windupVoiceMax = 2;

            [Header("Боятся света")]
            [Tooltip("Свеча горит — кружат за краем островка света с этим запасом, м")]
            [Min(0f)] public float lightMargin = 0.6f;
            [Tooltip("Свеча горит — бросаются реже во столько раз")]
            [Min(1f)] public float lightAttackSlowdown = 1.8f;

            // Вид (размер, цвета, дымный хвост, объём попадания) — префаб FX_Anchutka, клуб дыма — FX_AnchutkaDispel
            // (Assets/Prefabs/Isometric3D/FX)
            [Header("Глаза в замахе")]
            [Tooltip("Глаза в замахе ярче во столько раз")]
            [Min(1f)] public float windupEyeBoost = 2.5f;

            [Header("Развеивание")]
            [Tooltip("Развеянный бесёнок удаляется через столько секунд (успевает дым)")]
            [Min(0f)] public float dispelRemoveDelay = 2f;
        }

        public Anchutka anchutka = new Anchutka();

        private static MorokiProfile3D active;

        /// <summary>Профиль по умолчанию — ассет из Resources; в редакторе создаётся, если его нет</summary>
        public static MorokiProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<MorokiProfile3D>("MorokiProfile3D");
#if UNITY_EDITOR
                if (active == null)
                {
                    active = CreateInstance<MorokiProfile3D>();
                    const string path = "Assets/Prefabs/Isometric3D/Resources/MorokiProfile3D.asset";
                    UnityEditor.AssetDatabase.CreateAsset(active, path);
                    UnityEditor.AssetDatabase.SaveAssets();
                    Debug.Log("[MorokiProfile3D] Created " + path);
                }
#endif
                if (active == null)
                {
                    active = CreateInstance<MorokiProfile3D>();
                    active.name = "MorokiProfile3D (default, no asset)";
                }
                return active;
            }
        }
    }
}
