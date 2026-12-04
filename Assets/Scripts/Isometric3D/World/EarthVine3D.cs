using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Лоза дара Земля на одного пойманного морока (К9, В5): префаб FxLibrary3D.earthRootsVine на земле под ним.
    /// Клип префаба «Grab» доигрывает сам (темп — под earthRootsHold); морок развеян раньше срока — клип отпускания
    /// (WitchcraftProfile3D.earthVineReleaseClip) и удаление. Новая хватка того же морока — лоза заново. Вешает EarthGift3D
    /// </summary>
    public class EarthVine3D : MonoBehaviour
    {
        private static readonly Dictionary<Morok3D, EarthVine3D> live = new Dictionary<Morok3D, EarthVine3D>();

        private Morok3D morok;
        private float until;
        private bool done;

        /// <summary>Корни схватили морока на hold секунд — лоза под ним</summary>
        public static void Grab(Morok3D target, float hold)
        {
            if (target == null) return;
            var prefab = FxLibrary3D.PickOrPlaceholder(FxLibrary3D.Default.earthRootsVine, null, nameof(FxLibrary3D.earthRootsVine));
            if (prefab == null) return;
            if (live.TryGetValue(target, out var old) && old != null) Destroy(old.gameObject);
            var go = FxLibrary3D.Spawn(prefab, "лоза корней", null, Ground(target.transform.position), Quaternion.identity);
            if (go == null) return;
            FxLibrary3D.Fit(go, 1f, WitchcraftProfile3D.Default.earthFxBaseHold / Mathf.Max(0.01f, hold));
            var vine = go.AddComponent<EarthVine3D>();
            vine.morok = target;
            vine.until = Time.time + hold;
            live[target] = vine;
        }

        private static Vector3 Ground(Vector3 p)
        {
            float probe = WitchcraftProfile3D.Default.earthVineGroundProbe;
            return Physics.Raycast(p + Vector3.up * probe, Vector3.down, out var hit, probe * 3f, Core.GroundFollow3D.GroundMask, QueryTriggerInteraction.Ignore)
                ? hit.point : p;
        }

        private void Update()
        {
            if (done) return;
            if (Time.time >= until) { done = true; return; } // Срок вышел: «Grab» сам уводит лозу в землю
            if (morok != null && !morok.Dispelled) return;
            Release();
        }

        /// <summary>Морок развеян раньше: лоза разворачивается и уходит (клип отпускания), без него — сразу</summary>
        private void Release()
        {
            done = true;
            var anim = GetComponent<Animation>();
            var clipName = WitchcraftProfile3D.Default.earthVineReleaseClip;
            var state = anim != null && !string.IsNullOrEmpty(clipName) ? anim[clipName] : null;
            if (state == null)
            {
                Debug.LogWarning($"[FX] В лозе {name} нет клипа «{clipName}» (WitchcraftProfile3D.earthVineReleaseClip) — удаляю сразу");
                Destroy(gameObject);
                return;
            }
            anim.Stop();
            state.speed = 1f;
            anim.Play(clipName);
            foreach (var ps in GetComponentsInChildren<ParticleSystem>()) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
            Destroy(gameObject, state.length);
        }

        private void OnDestroy()
        {
            if (!ReferenceEquals(morok, null) && live.TryGetValue(morok, out var v) && v == this) live.Remove(morok);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => live.Clear();
    }
}
