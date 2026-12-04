// «Дом и опушка в одном облике» (решение автора 2026-12-04, В14): земля за оградой Home = земля Z1 вокруг того же дома.
// Раскладка дома одинаковая: центр плетня Home (35, 30) = Z1 (55, 55), калитка там же → сдвиг Z1 − Home = (20, 25).
// Скрипт переносит в TerrainData Home (Assets/Scenes/Isometric3D_Home/Terrain.asset) снаружи плетня:
//   слои террейна (набор Z1; первые четыре совпадают — двор не меняется), раскраску и траву (detail) с тех же мест Z1.
// Внутри плетня (радиус R_IN) — как было; полоса R_IN…R_OUT — плавный переход. Высоты не трогаются.
// Сцена не открывается и не сохраняется. Копия прежнего ассета — ArtSource/Look/home_vs_z1/Home_Terrain_before.asset.
// Запуск вне Play: unity command script eval_file --file Tools/Art/unity_home_ground_from_z1.cs
if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isCompiling) return "editor busy (Play/compile) — ждать";
const string HOME = "Assets/Scenes/Isometric3D_Home/Terrain.asset";
const string Z1 = "Assets/Scenes/Isometric3D_Z1_v2test/Ground.asset";
var offset = new Vector2(20f, 25f);            // Z1 = Home + offset (по центрам плетня)
var center = new Vector2(35f, 30f);            // центр плетня Home
const float R_IN = 13.6f, R_OUT = 15.2f;       // плетень — 14,2 м (FogProfile3D.homePlots Z1)
var home = UnityEditor.AssetDatabase.LoadAssetAtPath<TerrainData>(HOME);
var z1 = UnityEditor.AssetDatabase.LoadAssetAtPath<TerrainData>(Z1);
var homePos = Vector3.zero; var z1Pos = new Vector3(-24f, 0f, -24f);   // позиции террейнов в сценах (Home (0, −0,5, 0), Z1 (−24, −4, −24) — проверено в preview-сцене)
System.IO.File.Copy(HOME, "ArtSource/Look/home_vs_z1/Home_Terrain_before.asset", true);
var log = new System.Text.StringBuilder();

// 1. Слои: набор Z1 (порядок первых четырёх совпадает с Home — проверено)
var oldLayers = home.terrainLayers;
for (int i = 0; i < oldLayers.Length; i++) if (oldLayers[i] != z1.terrainLayers[i]) return $"слой {i} не совпадает: {oldLayers[i]?.name} / {z1.terrainLayers[i]?.name}";
int hw = home.alphamapWidth, hh = home.alphamapHeight;
var oldA = home.GetAlphamaps(0, 0, hw, hh);
home.terrainLayers = z1.terrainLayers;
int L = z1.terrainLayers.Length;
var za = z1.GetAlphamaps(0, 0, z1.alphamapWidth, z1.alphamapHeight);
var na = new float[hh, hw, L];
float W(float x, float z) { float r = Vector2.Distance(new Vector2(x, z), center); return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(R_IN, R_OUT, r)); }
for (int y = 0; y < hh; y++)
    for (int x = 0; x < hw; x++)
    {
        float wx = homePos.x + (x + 0.5f) / hw * home.size.x, wz = homePos.z + (y + 0.5f) / hh * home.size.z;
        float w = W(wx, wz);
        int zx = Mathf.Clamp(Mathf.FloorToInt((wx + offset.x - z1Pos.x) / z1.size.x * z1.alphamapWidth), 0, z1.alphamapWidth - 1);
        int zy = Mathf.Clamp(Mathf.FloorToInt((wz + offset.y - z1Pos.z) / z1.size.z * z1.alphamapHeight), 0, z1.alphamapHeight - 1);
        for (int k = 0; k < L; k++)
        {
            float o = k < oldLayers.Length ? oldA[y, x, k] : 0f;
            na[y, x, k] = Mathf.Lerp(o, za[zy, zx, k], w);
        }
    }
home.SetAlphamaps(0, 0, na);
log.Append($"alphamap {hw}×{hh}, слоёв {oldLayers.Length} → {L}\n");

// 2. Трава: прототипы Z1, плотность на метр как в Z1; число в ячейке — по площади ячейки
home.detailPrototypes = z1.detailPrototypes;
float perM = z1.detailResolution / z1.size.x;
int res = Mathf.RoundToInt(perM * Mathf.Max(home.size.x, home.size.z) / 8f) * 8;
home.SetDetailScatterMode(z1.detailScatterMode);
home.SetDetailResolution(res, z1.detailResolutionPerPatch);
float areaK = (home.size.x / res) * (home.size.z / res) / ((z1.size.x / z1.detailResolution) * (z1.size.z / z1.detailResolution));
var rnd = new System.Random(7);
long total = 0;
for (int l = 0; l < z1.detailPrototypes.Length; l++)
{
    var zl = z1.GetDetailLayer(0, 0, z1.detailWidth, z1.detailHeight, l);
    var hl = new int[res, res];
    for (int y = 0; y < res; y++)
        for (int x = 0; x < res; x++)
        {
            float wx = (x + 0.5f) / res * home.size.x, wz = (y + 0.5f) / res * home.size.z;
            float w = W(wx, wz);
            if (w <= 0f) continue;
            int zx = Mathf.Clamp(Mathf.FloorToInt((wx + offset.x - z1Pos.x) / z1.size.x * z1.detailWidth), 0, z1.detailWidth - 1);
            int zy = Mathf.Clamp(Mathf.FloorToInt((wz + offset.y - z1Pos.z) / z1.size.z * z1.detailHeight), 0, z1.detailHeight - 1);
            float v = zl[zy, zx] * w * (home.detailScatterMode == UnityEngine.DetailScatterMode.CoverageMode ? 1f : areaK);
            int n = Mathf.FloorToInt(v); if (rnd.NextDouble() < v - n) n++;
            hl[y, x] = n; total += n;
        }
    home.SetDetailLayer(0, 0, l, hl);
}
log.Append($"detail {res}×{res}, прототипов {z1.detailPrototypes.Length}, сумма {total}, режим {home.detailScatterMode}\n");
UnityEditor.EditorUtility.SetDirty(home);
UnityEditor.AssetDatabase.SaveAssets();
return log.ToString();
