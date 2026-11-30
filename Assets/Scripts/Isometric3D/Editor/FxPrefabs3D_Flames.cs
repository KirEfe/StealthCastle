using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.EditorTools
{
    public static partial class FxPrefabs3D
    {
        /// <summary>
        /// Предметы, на точки Flame которых ставится огонь. Мебель дома с точками Flame (стол, шкаф, кровать, зеркало,
        /// верстак, стол заклинаний, письменный стол, камин) — пока нет: её ведёт другая сессия, решение за автором
        /// </summary>
        public static readonly string[] CandleProps = { "CandleFirst", "CandleTier1", "CandleTier2", "CandleTier3", "CandleTier4", "CandleSconce", "Candlestick", "LanternHand" };
        public static readonly string[] AltarProps = { "AltarStoneBowl", "AltarWoodShrine", "AltarRootSlab" };

        [MenuItem("StealthCastle/3D/FX/Attach Flames to Prop Flame Points")]
        public static void AttachMenu() => Debug.Log(AttachFlames());

        /// <summary>
        /// В префабы свечей и алтарей на точки Flame, Flame2… ставится вложенный префаб огня (FX_CandleFlame / FX_AltarFire):
        /// правка префаба огня сразу видна во всех предметах. Свет — только у первой точки предмета: несколько точечных
        /// источников в одном месте почти не добавляют света, а стоят дорого. Уже стоящий огонь не трогается
        /// </summary>
        public static string AttachFlames()
        {
            var lib = Library();
            var log = new List<string>();
            foreach (var name in CandleProps) log.Add(Attach(name, lib.candleFlame));
            foreach (var name in AltarProps) log.Add(Attach(name, lib.altarFire));
            log.RemoveAll(string.IsNullOrEmpty);
            return log.Count == 0 ? "[FX] flames: nothing to attach" : "[FX] flames: " + string.Join(", ", log);
        }

        private static string Attach(string prop, GameObject flame)
        {
            if (flame == null) return $"{prop}: no flame prefab";
            string path = $"Assets/Prefabs/Isometric3D/Props/{prop}.prefab";
            if (AssetDatabase.LoadAssetAtPath<GameObject>(path) == null) return $"{prop}: missing";
            var root = PrefabUtility.LoadPrefabContents(path);
            int added = 0;
            bool first = true;
            foreach (Transform socket in root.transform)
            {
                if (!IsFlameSocket(socket.name)) continue;
                bool has = socket.GetComponentInChildren<FxFire3D>(true) != null;
                if (!has)
                {
                    var fx = (GameObject)PrefabUtility.InstantiatePrefab(flame, socket);
                    fx.transform.localPosition = Vector3.zero;
                    fx.transform.localRotation = Quaternion.identity;
                    if (!first)
                    {
                        var light = fx.GetComponentInChildren<Light>(true);
                        if (light != null) light.gameObject.SetActive(false);
                    }
                    added++;
                }
                first = false;
            }
            if (added > 0) PrefabUtility.SaveAsPrefabAsset(root, path);
            PrefabUtility.UnloadPrefabContents(root);
            return added > 0 ? $"{prop} +{added}" : null;
        }

        /// <summary>Flame, Flame2, Flame3… (точки из Blender, FurnitureProps3D)</summary>
        public static bool IsFlameSocket(string name)
        {
            if (!name.StartsWith("Flame")) return false;
            for (int i = 5; i < name.Length; i++) if (!char.IsDigit(name[i])) return false;
            return true;
        }
    }
}
