using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Ходьба по рельефу без гравитации (L10): каждый шаг физики луч вниз находит землю (слой Ground) там,
    /// куда тело сдвинется, и тело ставится на её высоту. Раньше высота была заморожена (FreezePositionY):
    /// без гравитации толчок об угол ящика уносил капсулу вверх. Теперь высоту каждый шаг задаёт земля,
    /// а там, где земли на слое Ground нет (полы кусков замка), держится прежняя высота — как при заморозке.
    /// Склон круче maxWalkSlope и ступень выше maxStepHeight — стена (правило К3): вдоль склона скользим,
    /// с обрыва не шагаем. Настройки — в профиле баланса, раздел «Рельеф».
    /// </summary>
    public static class GroundFollow3D
    {
        private static int groundMask = -1;
        public static int GroundMask
        {
            get
            {
                if (groundMask == -1) groundMask = LayerMask.GetMask("Ground");
                return groundMask;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => groundMask = -1;

        /// <summary>
        /// velocity — желаемая скорость по полу (y не важен). centerOffset — от низа тела до rb.position.
        /// refCenterY — высота центра, которую держим (обновляется по земле). Возвращает скорость с вертикалью
        /// </summary>
        public static Vector3 Follow(Rigidbody rb, Vector3 velocity, float centerOffset, ref float refCenterY, float bodyRadius = 0.3f)
        {
            var profile = BalanceProfile3D.Active; // Всегда есть: ассет или значения по умолчанию
            float maxSlope = profile.maxWalkSlope;
            float maxStep = profile.maxStepHeight;
            float probe = profile.groundProbe;
            float dt = Time.fixedDeltaTime;

            Vector3 pos = rb.position;
            float feet = pos.y - centerOffset;
            var flat = new Vector3(velocity.x, 0f, velocity.z);

            bool groundHere = Probe(pos, feet, probe, out _);
            bool groundAhead = Probe(pos + flat * dt, feet, probe, out var ahead);
            // Под ногами земля есть, впереди нет (обрыв глубже луча) — край: не шагаем.
            // Нет земли и под ногами (пол куска замка не на слое Ground) — как раньше, просто идём
            if (flat.sqrMagnitude > 1e-6f && groundHere && !groundAhead) flat = Vector3.zero;
            else if (flat.sqrMagnitude > 1e-6f && groundAhead)
            {
                float rise = ahead.point.y - feet;
                float slope = Vector3.Angle(ahead.normal, Vector3.up);
                // Уклон по двум точкам на расстоянии радиуса тела, а не по грани под лучом: на стыке пола и пандуса
                // луч попадает в торец (узкая полоска 60°+), и одна грань врёт. Настоящий крутой склон — круто и по двум точкам
                if (bodyRadius > 0f && Probe(pos + flat * dt + flat.normalized * bodyRadius, feet, probe, out var further))
                    slope = Mathf.Atan2(Mathf.Abs(further.point.y - ahead.point.y), bodyRadius) * Mathf.Rad2Deg;
                if (Mathf.Abs(rise) > maxStep)
                {
                    flat = Vector3.zero; // Край обрыва или уступ выше ступени
                }
                else if (slope > maxSlope)
                {
                    // Крутой склон: убрать движение поперёк склона, вдоль — скользим
                    var down = new Vector3(ahead.normal.x, 0f, ahead.normal.z);
                    if (down.sqrMagnitude > 1e-4f)
                    {
                        down.Normalize();
                        flat -= Vector3.Dot(flat, down) * down;
                    }
                    else flat = Vector3.zero;
                }
            }

            if (Probe(pos + flat * dt, feet, probe, out var ground))
            {
                float groundY = ground.point.y;
                // Стык пола и пандуса (лестница): передний край тела касается подъёма раньше центра и упирается.
                // Берём высоту и под передним краем, если она выше и проходима — тело поднимается заранее
                if (flat.sqrMagnitude > 1e-6f && bodyRadius > 0f
                    && Probe(pos + flat * dt + flat.normalized * bodyRadius, feet, probe, out var edge)
                    && edge.point.y > groundY && edge.point.y - feet <= maxStep
                    && Vector3.Angle(edge.normal, Vector3.up) <= maxSlope)
                    groundY = edge.point.y;
                refCenterY = groundY + centerOffset;
            }
            float vy = (refCenterY - pos.y) / dt;
            vy *= 1f + dt * rb.linearDamping; // Сопротивление тела не должно отставать от земли
            vy = Mathf.Clamp(vy, -profile.maxVerticalSpeed, profile.maxVerticalSpeed);
            return new Vector3(flat.x, vy, flat.z);
        }

        /// <summary>Земля под точкой at: луч сверху (ноги + probe) вниз на 2·probe</summary>
        public static bool Probe(Vector3 at, float feet, float probe, out RaycastHit hit)
        {
            var origin = new Vector3(at.x, feet + probe, at.z);
            return Physics.Raycast(origin, Vector3.down, out hit, probe * 2f, GroundMask, QueryTriggerInteraction.Ignore);
        }
    }
}
