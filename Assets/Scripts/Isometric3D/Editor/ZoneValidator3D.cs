using System.Collections.Generic;
using System.IO;
using System.Text;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;
using UnityEngine.AI;
using static StealthCastle.Isometric3D.EditorTools.MiniJson3D;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// L10: проверка правил левел-дизайна на открытой сцене зоны (ручной — после каждой правки руками).
    /// По меткам LevelMarker3D: пути по NavMesh от входа до мест паспорта и время шагом; духи держатся дальше
    /// 8,5 м от безопасных мест (О5); высокое не стоит у тропы со стороны камеры (К1, тропы — из раскладки зоны).
    /// </summary>
    public static class ZoneValidator3D
    {
        private const string LayoutFile = "Tools/LevelDesign/zones/z1_opushka.json";

        [MenuItem("StealthCastle/3D/World/Validate Zone (open scene)")]
        public static void ValidateMenu()
        {
            string report = Validate();
            Debug.Log(report);
            EditorUtility.DisplayDialog("Проверка зоны", report.Length > 1500 ? report.Substring(0, 1500) + "…\n(полностью — в консоли)" : report, "OK");
        }

        public static string Validate()
        {
            var sb = new StringBuilder("[Zone] Проверка правил\n");
            var markers = Object.FindObjectsByType<LevelMarker3D>(FindObjectsSortMode.None);
            LevelMarker3D entry = null;
            foreach (var m in markers) if (m.kind == LevelMarker3D.Kind.Entry) entry = m;
            if (entry == null) return "[Zone] Нет метки входа (LevelMarker3D Entry)";
            float walk = Core.BalanceProfile3D.Active != null ? Core.BalanceProfile3D.Active.walkSpeed : 2.5f;
            int problems = 0;

            // 1. Пути от входа (Н1: главная тропа ведёт ко всем выходам и алтарю)
            sb.AppendLine($"Пути от входа (шаг {walk} м/с):");
            if (!NavMesh.SamplePosition(entry.transform.position, out var from, 3f, NavMesh.AllAreas))
            {
                sb.AppendLine("  ✘ вход не на NavMesh");
                problems++;
            }
            else
            {
                var path = new NavMeshPath();
                foreach (var m in markers)
                {
                    if (m == entry || m.kind == LevelMarker3D.Kind.MinorLandmark) continue;
                    if (m.kind == LevelMarker3D.Kind.Grave && m.transform.position.y < -0.8f) continue; // За стеной тумана — закрыта нарочно
                    if (m.kind == LevelMarker3D.Kind.Gate && m.id == 0) continue;                      // Сама стена тумана
                    string name = $"{m.id:00} {m.kind}";
                    if (!NavMesh.SamplePosition(m.transform.position, out var to, 4f, NavMesh.AllAreas))
                    {
                        sb.AppendLine($"  ✘ {name}: точка не на NavMesh"); problems++; continue;
                    }
                    NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, path);
                    float len = 0f;
                    for (int i = 0; i + 1 < path.corners.Length; i++) len += Vector3.Distance(path.corners[i], path.corners[i + 1]);
                    bool ok = path.status == NavMeshPathStatus.PathComplete;
                    if (!ok) problems++;
                    sb.AppendLine($"  {(ok ? "✔" : "✘")} {name}: {len:F0} м, {len / walk:F0} с{(ok ? "" : " — путь не полный")}");
                }
            }

            // 2. Духи не караулят безопасные места (О5): петля дальше 8,5 м
            sb.AppendLine("Духи и безопасные места (≥ 8,5 м):");
            foreach (var route in Object.FindObjectsByType<PatrolRoute3D>(FindObjectsSortMode.None))
            {
                if (route.Count < 2) continue;
                foreach (var m in markers)
                {
                    if (!m.protectedFromSpirits) continue;
                    float d = float.MaxValue;
                    for (int i = 0; i < route.Count; i++)
                    {
                        var a = route.GetPoint(i); var b = route.GetPoint((i + 1) % route.Count);
                        d = Mathf.Min(d, SegDist(Flat(m.transform.position), Flat(a), Flat(b)));
                    }
                    if (d < 8.5f) { sb.AppendLine($"  ✘ {route.name} — {m.kind} {m.id}: {d:F1} м"); problems++; }
                }
            }

            // 3. К1: высокое (> 4 м) ближе 3 м к тропе со стороны камеры (юго-запад)
            string layout = Path.Combine(Directory.GetParent(Application.dataPath).FullName, LayoutFile);
            int k1 = 0;
            if (File.Exists(layout))
            {
                var lines = new List<(Vector2[] line, float half)>();
                foreach (var o in Arr(Get(Obj(Parse(File.ReadAllText(layout))), "paths")))
                {
                    string kind = S(Get(Obj(o), "kind"));
                    if (kind == "animal") continue;
                    lines.Add((Line(Get(Obj(o), "pts")), kind == "main" ? 1.5f : 0.9f));
                }
                foreach (var occ in Object.FindObjectsByType<CutawayOccluder3D>(FindObjectsSortMode.None))
                {
                    var rs = occ.GetComponentsInChildren<Renderer>();
                    if (rs.Length == 0) continue;
                    var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
                    if (b.size.y < 4f) continue;
                    var p = Flat(occ.transform.position);
                    foreach (var (line, half) in lines)
                    {
                        for (int i = 0; i + 1 < line.Length; i++)
                        {
                            var c = Closest(p, line[i], line[i + 1]);
                            float d = Vector2.Distance(p, c) - half;
                            if (d < 3f && (p.x - c.x) + (p.y - c.y) < 0f) { k1++; sb.AppendLine($"  ✘ К1: {occ.name} в {d:F1} м ниже тропы, высота {b.size.y:F0} м"); goto nextOcc; }
                        }
                    }
                    nextOcc: ;
                }
            }
            sb.AppendLine(k1 == 0 ? "К1: высокое у тропы со стороны камеры — нет ✔" : $"К1: нарушений {k1}");
            problems += k1;
            sb.Insert(0, problems == 0 ? "ВСЁ В ПОРЯДКЕ. " : $"ПРОБЛЕМ: {problems}. ");
            return sb.ToString();
        }

        private static Vector2 Flat(Vector3 v) => new Vector2(v.x, v.z);

        private static Vector2 Closest(Vector2 p, Vector2 a, Vector2 b)
        {
            var ab = b - a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-4f));
            return a + ab * t;
        }

        private static float SegDist(Vector2 p, Vector2 a, Vector2 b) => Vector2.Distance(p, Closest(p, a, b));
    }
}
