using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Баланс в одном месте: героиня (скорости, шум), рельеф, сутки, переходы, мана.
    /// 2026-11-30: поля стража (зрение, подозрение), формы-предмета и кривой сложности роглайта удалены (Р12, Р13).
    /// Имена оставшихся полей не менялись — ассет сохраняет значения. Ассет лежит в Resources; в игре работает его копия (Active), которую правит панель F1 —
    /// так эксперименты не портят ассет, пока их явно не сохранили.
    /// </summary>
    [CreateAssetMenu(fileName = "BalanceProfile3D", menuName = "StealthCastle/3D Balance Profile")]
    public class BalanceProfile3D : ScriptableObject
    {
        public const string ResourcePath = "BalanceProfile3D";

        [Header("Player")]
        public float walkSpeed = 2.5f; // Т3: ближняя камера, скорости ближе к клипам
        public float runSpeed = 4.5f;
        [Tooltip("Крадучись (Ctrl): медленный тихий шаг")] public float slowSpeed = 1.2f;

        [Header("Noise (кольцо шума; слушать будут Сова и Лихо)")]
        [Tooltip("Радиус шума крадучись, м")] public float noiseSlow = 0.5f;
        [Tooltip("Радиус шума шага, м")] public float noiseWalk = 3.5f;
        [Tooltip("Радиус шума бега, м")] public float noiseRun = 6.5f;
        [Tooltip("Показывать кольцо шума вокруг героини (отладка). Шум считается всегда (К12: с экрана убрано)")] public bool showNoiseRing = false;

        [Header("Рельеф (L10): ходьба по склонам")]
        [Tooltip("Круче — стена: вдоль склона скользим, вверх и вниз не идём (правило К3), °")] public float maxWalkSlope = 30f;
        [Tooltip("Ступень выше — уступ или край обрыва: не шагаем. = ступени NavMesh-агента (0,75), иначе морок застрянет там, где сетка пускает, м")] public float maxStepHeight = 0.75f;
        [Tooltip("Луч поиска земли: от ног вверх на столько же и вниз на столько же ×2, м")] public float groundProbe = 2f;
        [Tooltip("Предел вертикальной скорости, когда тело держится земли (вверх и вниз), м/с")] public float maxVerticalSpeed = 30f;

        [Header("Day/Night (W2)")]
        [Tooltip("Длина дня, с")] public float dayLength = 480f;
        [Tooltip("Длина ночи, с")] public float nightLength = 360f;
        [Tooltip("Плавная смена света, с")] public float duskTransition = 8f;
        [Tooltip("Часы предупреждают «смеркается / светает» за N секунд")] public float duskWarning = 30f;
        [Tooltip("Отладка (F10): скорости часов по кругу, ×")] public float[] clockSpeeds = { 1f, 10f, 60f };

        [Header("Переходы (И3): у калитки честно")]
        [Tooltip("После входа в сцену (калитка, пробуждение дома) героиню столько секунд не видят, не слышат и не ловят — мороки не караулят выход")]
        public float arrivalGrace = 2f;
        [Tooltip("Затемнение при переходе через калитку, с")] public float travelFade = 0.35f;

        [Header("Mana")]
        [Tooltip("Запас маны")] public float manaMax = 100f;
        [Tooltip("Восстановление на участке у дома, в секунду")] public float manaRegenHome = 25f;
        [Tooltip("Восстановление днём вне дома, в секунду. По концепту (M1a) 0: вне дома ману тянет туман, восполняют сон, дом, места силы и ресурсы")] public float manaRegenDay = 0f;
        [Tooltip("Восстановление ночью вне дома, в секунду")] public float manaRegenNight = 0f;
        [Tooltip("Маны за подобранный лунник")] public float moonflowerMana = 15f;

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

        /// <summary>Параметры героини: скорости и радиусы шума</summary>
        public void ApplyToPlayer(Player.PlayerController3D player)
        {
            if (player == null) return;
            player.SetMoveSpeed(walkSpeed);
            player.SetRunSpeed(runSpeed);
            player.SetSlowSpeed(slowSpeed);
            var noise = player.GetComponent<Player.PlayerNoise3D>();
            if (noise != null) noise.SetRadii(noiseSlow, noiseWalk, noiseRun);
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
}
