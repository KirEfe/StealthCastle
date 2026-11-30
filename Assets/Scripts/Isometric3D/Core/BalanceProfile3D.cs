using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Баланс в одном месте: параметры стражей и игрока + кривая сложности по уровням забега.
    /// Ассет лежит в Resources; в игре работает его копия (Active), которую правит панель F1 —
    /// так эксперименты не портят ассет, пока их явно не сохранили.
    /// </summary>
    [CreateAssetMenu(fileName = "BalanceProfile3D", menuName = "StealthCastle/3D Balance Profile")]
    public class BalanceProfile3D : ScriptableObject
    {
        public const string ResourcePath = "BalanceProfile3D";

        [Header("Guards (override Guard.prefab)")]
        public bool overrideGuards = true;
        public float visionRange = 4.5f; // Т3: меньше кадра в любую сторону (вперёд 7,8, назад 4,6 м)
        [Range(10f, 120f)] public float fovDegrees = 70f;
        public float patrolSpeed = 2f;
        public float chaseSpeed = 4.5f;
        public float waitAtWaypoint = 2f;
        public float lookBackDuration = 1f;
        public float turnSpeed = 200f;
        public float loseSightTime = 2f;
        public float searchDuration = 4f;
        public float crawlDetectDistance = 2f;

        [Header("Vision by height (T2): eyes and silhouette")]
        [Tooltip("Высота глаз духа (ростом 2,4 м), м")] public float spiritEyeHeight = 2.0f;
        [Tooltip("Высота глаз стража руин, м")] public float guardEyeHeight = 1.6f;
        [Tooltip("Видит героиню выше или ниже себя не больше чем на, м (у подножия обрыва не видит наверх сквозь край)")]
        public float visionVerticalRange = 3f;
        [Tooltip("Стоя: точка груди, доля роста героини")] [Range(0f, 1f)] public float silhouetteChest = 0.65f;
        [Tooltip("Стоя: точка головы, доля роста")] [Range(0f, 1f)] public float silhouetteHead = 0.85f;
        [Tooltip("Крадучись: нижняя точка, доля роста")] [Range(0f, 1f)] public float crouchLow = 0.35f;
        [Tooltip("Крадучись: верхняя точка, доля роста (0,5 ≈ 0,9 м — бугор 1,5 м прячет)")] [Range(0f, 1f)] public float crouchHigh = 0.5f;
        [Tooltip("Форма-предмет: нижняя точка, доля роста")] [Range(0f, 1f)] public float formLow = 0.35f;
        [Tooltip("Форма-предмет: верхняя точка, доля роста")] [Range(0f, 1f)] public float formHigh = 0.75f;

        [Header("Suspicion (B3): one meter 0..1, check at threshold, chase at 1")]
        [Tooltip("Шкала до полной вблизи, в центре конуса, с")] public float suspicionNear = 0.5f;
        [Tooltip("Шкала до полной на краю дальности, с")] public float suspicionFar = 2.5f;
        [Tooltip("Скорость на краю конуса (доля от центра)")] public float suspicionEdge = 0.5f;
        [Tooltip("Шкала до полной от ползущей формы (ближе crawlDetectDistance), с")] public float suspicionForm = 1.5f;
        [Tooltip("Порог проверки (0..1)")] public float suspicionCheck = 0.25f;
        [Tooltip("Страж замирает и смотрит, прежде чем идти проверять, с")] public float suspicionReaction = 0.6f;
        [Tooltip("Насторожённый страж (проверка, поиск) заполняет шкалу быстрее, ×")] public float suspicionAlerted = 1.5f;
        [Tooltip("Шкала держится, пока героиню не видно, с")] public float suspicionDecayDelay = 1.5f;
        [Tooltip("Спад шкалы в секунду")] public float suspicionDecay = 0.15f;

        [Header("Player")]
        // Лестница скоростей (M1): крадучись < патруль стража < шаг < погоня < бег — страж догоняет крадущуюся героиню
        public float walkSpeed = 2.5f; // Т3: ближняя камера, скорости ближе к клипам
        public float runSpeed = 4.5f;  // Т3: = погоне духа — убежать по прямой нельзя
        public float crawlSpeed = 1.5f;
        [Tooltip("Медленный шаг (Ctrl)")] public float slowSpeed = 1.2f;

        [Header("Noise (GDD 4.6)")]
        [Tooltip("Радиус шума медленного шага, м")] public float noiseSlow = 0.5f;
        [Tooltip("Радиус шума шага, м: страж идёт проверять")] public float noiseWalk = 3.5f;
        [Tooltip("Радиус шума бега, м: услышавший страж сразу в погоне")] public float noiseRun = 6.5f;
        [Tooltip("Страж осматривает точку шума от, с")] public float noiseCheckMin = 5f;
        [Tooltip("до, с")] public float noiseCheckMax = 8f;
        public float breath = 6f;
        [Tooltip("Откат после любой формы, с")] public float formCooldownBase = 2f;
        [Tooltip("+ секунд отката за каждую секунду в форме")] public float formCooldownPerSecond = 1f;
        [Tooltip("+ секунд отката, если форму сорвал таймер")] public float forcedRevealPenalty = 2f;
        [Tooltip("Форма дрожит последние N секунд")] public float shakeWarning = 1.5f;
        public float scanRadius = 2f;

        [Header("Рельеф (L10): ходьба по склонам")]
        [Tooltip("Круче — стена: вдоль склона скользим, вверх и вниз не идём (правило К3), °")] public float maxWalkSlope = 30f;
        [Tooltip("Ступень выше — уступ или край обрыва: не шагаем. = ступени NavMesh-агента (0,75), иначе дух застрянет там, где сетка пускает, м")] public float maxStepHeight = 0.75f;
        [Tooltip("Луч поиска земли: от ног вверх на столько же и вниз на столько же ×2, м")] public float groundProbe = 2f;

        [Header("Day/Night (W2)")]
        [Tooltip("Длина дня, с")] public float dayLength = 480f;
        [Tooltip("Длина ночи, с")] public float nightLength = 360f;
        [Tooltip("Плавная смена света, с")] public float duskTransition = 8f;
        [Tooltip("Часы предупреждают «смеркается / светает» за N секунд")] public float duskWarning = 30f;

        [Header("Переходы (И3): у калитки честно")]
        [Tooltip("После входа в сцену (калитка, пробуждение дома) героиню столько секунд не видят, не слышат и не ловят — духи не караулят выход")]
        public float arrivalGrace = 2f;

        [Header("Mana and firefly")]
        [Tooltip("Запас маны")] public float manaMax = 100f;
        [Tooltip("НЕ ИСПОЛЬЗУЕТСЯ с 2026-11-26: светлячок ману не ест")] public float fireflyDrain = 0.8f;
        [Tooltip("Восстановление на участке у дома, в секунду")] public float manaRegenHome = 25f;
        [Tooltip("Восстановление днём вне дома, в секунду. По концепту (M1a) 0: вне дома ману тянет туман, восполняют сон, дом, места силы и ресурсы")] public float manaRegenDay = 0f;
        [Tooltip("Маны за подобранный лунник")] public float moonflowerMana = 15f;

        [Header("Difficulty curve: level length")]
        [Tooltip("Кусков на первом уровне (вместе со стартом и выходом)")]
        public int piecesFirstLevel = 4;
        [Tooltip("Прибавка кусков за уровень")]
        public float piecesPerLevel = 0.5f;
        public int maxPieces = 9;
        [Tooltip("Случайный разброс длины: ± кусков")]
        public int piecesSpread = 1;

        [Header("Difficulty curve: piece choice")]
        [Tooltip("Целевая сложность кусков (0..1, из Piece Lab) по номеру уровня")]
        public AnimationCurve targetDifficulty = new AnimationCurve(new Keyframe(1f, 0.2f), new Keyframe(6f, 0.75f));
        [Tooltip("Насколько строго держать цель: меньше — строже")]
        public float difficultyFocus = 0.3f;

        [Header("Difficulty curve: guards")]
        [Tooltip("Прибавка к дальности зрения за уровень (доля)")]
        public float visionGrowthPerLevel = 0.04f;
        [Tooltip("Прибавка к скоростям стражей за уровень (доля)")]
        public float speedGrowthPerLevel = 0.03f;
        [Tooltip("После этого уровня стражи больше не усиливаются")]
        public int growthCapLevel = 8;

        /// <summary>Длина уровня (кусков) для номера уровня</summary>
        public int PiecesFor(int level, System.Random rng)
        {
            int baseCount = Mathf.RoundToInt(piecesFirstLevel + piecesPerLevel * (level - 1));
            int count = baseCount + (piecesSpread > 0 ? rng.Next(-piecesSpread, piecesSpread + 1) : 0);
            return Mathf.Clamp(count, 3, Mathf.Max(3, maxPieces));
        }

        /// <summary>Множитель веса куска с измеренной сложностью: колокол вокруг цели уровня</summary>
        public float DifficultyWeight(float pieceDifficulty, int level)
        {
            if (pieceDifficulty < 0f) return 1f; // Кусок ещё не измерен в Piece Lab
            float target = targetDifficulty.Evaluate(level);
            float d = (pieceDifficulty - target) / Mathf.Max(0.05f, difficultyFocus);
            return 0.05f + Mathf.Exp(-d * d);
        }

        public float VisionScale(int level) => 1f + visionGrowthPerLevel * Mathf.Clamp(level - 1, 0, growthCapLevel);
        public float SpeedScale(int level) => 1f + speedGrowthPerLevel * Mathf.Clamp(level - 1, 0, growthCapLevel);

        // --- Активный профиль ---------------------------------------------------------------

        private static BalanceProfile3D active;
        private static BalanceProfile3D source;

        /// <summary>Профиль текущей игры: копия ассета из Resources (или значения по умолчанию)</summary>
        public static BalanceProfile3D Active
        {
            get
            {
                if (active == null)
                {
                    source = Resources.Load<BalanceProfile3D>(ResourcePath);
                    active = source != null ? Instantiate(source) : CreateInstance<BalanceProfile3D>();
                    active.name = source != null ? source.name + " (live)" : "Default (live)";
                }
                return active;
            }
        }

        /// <summary>Ассет, из которого сделана копия (для сохранения правок панели)</summary>
        public static BalanceProfile3D Source => source;

        /// <summary>Базовые параметры игрока; бонусы снаряжения (Loadout3D) прибавляются поверх</summary>
        public void ApplyToPlayer(Player.PlayerController3D player)
        {
            if (player == null) return;
            player.SetMoveSpeed(walkSpeed);
            player.SetRunSpeed(runSpeed);
            player.SetCrawlSpeed(crawlSpeed);
            player.SetSlowSpeed(slowSpeed);
            var noise = player.GetComponent<Player.PlayerNoise3D>();
            if (noise != null) noise.SetRadii(noiseSlow, noiseWalk, noiseRun);
            var disguise = player.GetComponent<Mechanics.DisguiseSystem3D>();
            if (disguise != null)
            {
                disguise.SetDisguiseDuration(breath);
                disguise.SetScanRadius(scanRadius);
                disguise.SetCooldown(formCooldownBase, formCooldownPerSecond, forcedRevealPenalty, shakeWarning);
            }
        }

        /// <summary>
        /// Темп движения: «Стелс» (M1) — страж быстрее крадущейся героини, шаг слышно, бег = тревога;
        /// «Аркада» — прежние значения (до 2026-11-16), для сравнения
        /// </summary>
        public void ApplyTempo(bool stealth)
        {
            if (stealth)
            {
                slowSpeed = 1.2f; walkSpeed = 2.5f; runSpeed = 4.5f; // Т3 (TASK_VISION_SPEED_ZOOM)
                patrolSpeed = 2f; chaseSpeed = 4.5f;
                noiseSlow = 0.5f; noiseWalk = 3.5f; noiseRun = 6.5f; visionRange = 4.5f;
            }
            else
            {
                slowSpeed = 2f; walkSpeed = 5f; runSpeed = 8f;
                patrolSpeed = 2f; chaseSpeed = 5.5f;
                noiseSlow = 0.6f; noiseWalk = 2.5f; noiseRun = 7f;
            }
        }

        /// <summary>Снимок для телеметрии: сессии до и после правок баланса должны быть различимы</summary>
        public string ToJson() => JsonUtility.ToJson(this);

#if UNITY_EDITOR
        /// <summary>Записать правки панели F1 в ассет (только в редакторе). Ассета нет — создаётся в Resources</summary>
        public static string SaveActiveToAsset()
        {
            if (active == null) return "Nothing to save";
            if (source == null)
            {
                const string path = "Assets/Prefabs/Isometric3D/Resources/BalanceProfile3D.asset";
                source = CreateInstance<BalanceProfile3D>();
                UnityEditor.AssetDatabase.CreateAsset(source, path);
            }
            string json = JsonUtility.ToJson(active);
            UnityEditor.Undo.RecordObject(source, "Save balance profile");
            JsonUtility.FromJsonOverwrite(json, source);
            UnityEditor.EditorUtility.SetDirty(source);
            UnityEditor.AssetDatabase.SaveAssets();
            return "Saved to " + UnityEditor.AssetDatabase.GetAssetPath(source);
        }
#endif

        /// <summary>Отбросить правки: снова скопировать ассет</summary>
        public static void ResetActive()
        {
            if (active != null) Destroy(active);
            active = null;
        }
    }

    /// <summary>Отладочные флаги для тестов (панель F1)</summary>
    public static class DebugFlags3D
    {
        /// <summary>Стражи замечают и гонятся, но не ловят</summary>
        public static bool GodMode;
    }
}
