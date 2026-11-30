using System.Text;
using StealthCastle.Isometric3D.World;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEngine;
using UnityEngine.AI;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// L9, правило Д25: проходимость дома проверяет машина. На открытой сцене дома строит временную сетку путей
    /// (NavMesh, агент радиусом 0,5 м — строже героини) и ищет путь от калитки до каждого места сестры, предмета
    /// пролога, комнаты и марша лестницы; проверяет чистую зону у входа (Д21). Сетку после проверки убирает.
    /// </summary>
    public static class HouseValidator3D
    {
        [MenuItem("StealthCastle/3D/World/Validate House (open scene)")]
        public static void ValidateMenu()
        {
            string report = Validate();
            Debug.Log(report);
            EditorUtility.DisplayDialog("Проверка дома", report.Length > 1500 ? report.Substring(0, 1500) + "…\n(полностью — в консоли)" : report, "OK");
        }

        public static string Validate()
        {
            var floors = Object.FindFirstObjectByType<HouseFloors3D>();
            if (floors == null) return "[House] Нет HouseFloors3D — откройте сцену дома";
            var yard = floors.transform.parent;
            var entry = yard.Find("GateInside");
            if (entry == null) return "[House] Нет метки GateInside";

            var sceneRoot = yard.parent != null ? yard.parent : yard; // Земля (Terrain) — под корнем сцены, рядом с участком
            var surface = sceneRoot.gameObject.AddComponent<NavMeshSurface>();
            surface.collectObjects = CollectObjects.Children;
            surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            surface.layerMask = WalkabilityGrid3D.DefaultObstacleMask();
            Physics.SyncTransforms();
            surface.BuildNavMesh();

            var sb = new StringBuilder();
            int problems = 0, checkedCount = 0;
            if (!NavMesh.SamplePosition(entry.position, out var from, 3f, NavMesh.AllAreas))
            {
                surface.RemoveData(); Object.DestroyImmediate(surface);
                return "[House] Калитка не на сетке путей — проверка не состоялась";
            }
            var path = new NavMeshPath();
            foreach (var m in yard.GetComponentsInChildren<LevelMarker3D>())
            {
                if (m.kind != LevelMarker3D.Kind.GhostPlace && m.kind != LevelMarker3D.Kind.Prologue && m.kind != LevelMarker3D.Kind.Room) continue;
                checkedCount++;
                string name = m.kind + " " + (string.IsNullOrEmpty(m.note) ? m.name : m.note);
                if (!NavMesh.SamplePosition(m.transform.position, out var to, 2.5f, NavMesh.AllAreas))
                {
                    sb.AppendLine($"  ✘ {name}: рядом нет пола для прохода"); problems++; continue;
                }
                NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, path);
                if (path.status != NavMeshPathStatus.PathComplete) { sb.AppendLine($"  ✘ {name}: не дойти от калитки"); problems++; }
            }

            // Д21: у входа свободно ≥ 4 м вглубь и ≥ 3 м в ширину (кроме стен)
            // Зона — от пола дома (у дома в пне пол поднят на 0,45): ниже пола — погреб и перекрытия, не помеха у входа
            var door = yard.TransformPoint(new Vector3(HomeStump3D.DoorCenter.x, HomeStump3D.FloorY, HomeStump3D.DoorCenter.y));
            var hits = Physics.OverlapBox(door + new Vector3(0f, 1f, 2.3f), new Vector3(1.5f, 0.8f, 2f), Quaternion.identity, ~0, QueryTriggerInteraction.Ignore);
            int clutter = 0;
            foreach (var h in hits)
            {
                if (h.GetComponentInParent<WallBlock3D>() != null || h.gameObject.layer == LayerMask.NameToLayer("Ground") || h.GetComponentInParent<Player.PlayerController3D>() != null) continue;
                sb.AppendLine($"  ✘ Д21: у входа стоит «{h.name}»"); clutter++;
            }
            problems += clutter;

            surface.RemoveData();
            Object.DestroyImmediate(surface);
            string head = problems == 0 ? $"ВСЁ В ПОРЯДКЕ: {checkedCount} мест достижимы от калитки, вход свободен" : $"ПРОБЛЕМ: {problems} (проверено мест: {checkedCount})";
            return "[House] " + head + "\n" + sb;
        }
    }
}
