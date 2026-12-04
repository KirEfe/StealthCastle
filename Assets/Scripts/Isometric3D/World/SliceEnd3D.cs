using System.Collections;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Конец среза у порога Бора (К28, В15). Вешает SliceProfile3D.Bind на метку 15_threshold.
    /// Звук Бора — 2D-петля, громкость по расстоянию героини до порога (тишина у оврага, полная у порога).
    /// Героиня на пороге: управление выключено (World3D.Hold), медальон горит (UI.Medallion3D.Burning), голос Земляники,
    /// звук Бора громче → затемнение → флаг «срез пройден» → карточка UI.EndCard3D. «Вернуться домой» — дорога домой
    /// без потерь (сумка, день, мана как были); «В меню» — сцена меню или выход. После флага порог только говорит
    /// «ещё не сейчас», карточки нет. Числа и ключи — SliceProfile3D.sliceEnd
    /// </summary>
    public class SliceEnd3D : MonoBehaviour
    {
        private SliceProfile3D.SliceEnd data;
        private Player.PlayerController3D player;
        private AudioSource ambience;
        private bool running, inside;
        private float saidAt = -100f;

        public void Init(SliceProfile3D.SliceEnd end) => data = end;

        private void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            if (data == null) { enabled = false; return; }
            if (data.ambience == null) { Debug.LogWarning("[SliceEnd3D] SliceProfile3D.sliceEnd.ambience не задан — звука Бора не будет"); return; }
            ambience = gameObject.AddComponent<AudioSource>();
            ambience.clip = data.ambience;
            ambience.loop = true;
            ambience.playOnAwake = false;
            ambience.spatialBlend = 0f; // Громкость считаем сами — от героини, а не от камеры
            ambience.volume = 0f;
            ambience.Play();
        }

        private void OnDestroy()
        {
            if (running) UI.Medallion3D.Burning = false;
        }

        private float Distance()
        {
            if (player == null) return float.MaxValue;
            var d = player.transform.position - transform.position;
            return new Vector2(d.x, d.z).magnitude;
        }

        private void Update()
        {
            if (data == null) return;
            float dist = Distance();
            if (ambience != null)
            {
                float target = running ? data.ambienceEndVolume
                    : data.ambienceVolume * Mathf.InverseLerp(data.ambienceSilentRadius, data.ambienceFullRadius, dist);
                ambience.volume = Mathf.MoveTowards(ambience.volume, target, Time.unscaledDeltaTime / data.ambienceFadeSeconds);
            }
            if (running) return;

            bool now = dist <= data.radius;
            bool entered = now && !inside;
            inside = now;
            if (!now) return;
            var s = GameSession3D.Instance;
            var world = World3D.Current;
            if (s.HasFlag(data.doneFlag))
            {
                // Срез пройден: дальше не пускаем — реплика при входе на порог, не чаще blockedCooldown
                if (entered && Time.unscaledTime - saidAt >= data.blockedCooldown)
                {
                    saidAt = Time.unscaledTime;
                    UI.SpeechView3D.Say(DialogueSet3D.Speaker(data.blockedKey), DialogueSet3D.Text(data.blockedKey));
                }
                return;
            }
            if ((world != null && world.Busy) || UI.PageCard3D.IsOpen || s.Traveling) return;
            StartCoroutine(Run(world, s));
        }

        private IEnumerator Run(World3D world, GameSession3D s)
        {
            running = true;
            InventoryWindow3D.Close();
            world?.Hold(true);
            UI.Medallion3D.Burning = true;
            UI.SpeechView3D.Say(DialogueSet3D.Speaker(data.voiceKey), DialogueSet3D.Text(data.voiceKey));
            Core.Telemetry3D.Event("slice_end").Int("day", s.Day).Num("mana", s.Mana).Int("bag", s.Bag.Total)
                .At(player != null ? player.transform.position : transform.position).Send();

            for (float t = 0f; t < data.beforeFadeSeconds; t += Time.unscaledDeltaTime) yield return null;
            for (float t = 0f; t < data.fadeSeconds; t += Time.unscaledDeltaTime)
            {
                UI.ScreenFade3D.Set(this, data.fadeAlpha * t / data.fadeSeconds);
                yield return null;
            }
            UI.ScreenFade3D.Set(this, data.fadeAlpha);
            s.SetFlag(data.doneFlag);
            s.Save();
            if (!UI.EndCard3D.Open(GoHome, ToMenu)) GoHome(); // Нет карточки — сразу домой (предупреждение уже было)
        }

        /// <summary>«Вернуться домой»: Светлячок уводит домой без потерь — одно затемнение до дома, ничего не отнимаем</summary>
        private void GoHome()
        {
            UI.Medallion3D.Burning = false;
            var world = World3D.Current;
            string scene = world != null ? world.HomeScene : null;
            string spawn = !string.IsNullOrEmpty(data.homeSpawn) ? data.homeSpawn : world != null ? world.HomeWakeSpawn : null;
            if (string.IsNullOrEmpty(scene) || scene == gameObject.scene.name)
            {
                // Дом — эта же сцена (отладка): просто вернуть управление
                UI.ScreenFade3D.Set(this, 0f);
                world?.Hold(false);
                running = false;
                return;
            }
            GameSession3D.Instance.ReturnHome(scene, spawn, data.homeFadeSeconds, data.homeHoldSeconds, null, null, "slice_end");
        }

        /// <summary>«В меню»: сцены меню пока нет — выход из игры (в редакторе — стоп Play). Сохранение не сбрасывается</summary>
        private void ToMenu()
        {
            UI.Medallion3D.Burning = false;
            GameSession3D.Instance.Save();
            if (!string.IsNullOrEmpty(data.menuScene))
            {
                UnityEngine.SceneManagement.SceneManager.LoadScene(data.menuScene);
                return;
            }
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
