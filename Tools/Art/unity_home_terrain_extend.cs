// Террейн Home длиннее на север (просьба ЛД, ЛД16, 2026-12-04): был 70 × 56 м, к северу от плетня 11,5 м —
// с северной кромки двора в кадре видна пустота. Новый размер по Z — NEW_Z; начало террейна на месте, двор не сдвигается.
// Высоты и раскраска пересэмплированы по метрам (север за старой кромкой — продолжение кромки), трава — без изменений по метрам.
// После — снова Tools/Art/unity_home_ground_from_z1.cs: он кладёт землю Z1 и на новую полосу.
// Сцена не открывается. Копия до — ArtSource/Look/home_vs_z1/Home_Terrain_before_extend.asset.
if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isCompiling) return "editor busy (Play/compile) — ждать";
const string HOME = "Assets/Scenes/Isometric3D_Home/Terrain.asset";
const float NEW_Z = 64f;   // до z ≈ 62 (ЛД) с запасом
var td = UnityEditor.AssetDatabase.LoadAssetAtPath<TerrainData>(HOME);
var old = td.size;
if (Mathf.Approximately(old.z, NEW_Z)) return "уже " + NEW_Z;
System.IO.File.Copy(HOME, "ArtSource/Look/home_vs_z1/Home_Terrain_before_extend.asset", true);
int hr = td.heightmapResolution;
var oh = td.GetHeights(0, 0, hr, hr);
int aw = td.alphamapWidth, ah = td.alphamapHeight, L = td.alphamapLayers;
var oa = td.GetAlphamaps(0, 0, aw, ah);
float k = NEW_Z / old.z;   // новая доля по Z → старая: z_old = z_new * k
td.size = new Vector3(old.x, old.y, NEW_Z);
var nh = new float[hr, hr];
for (int y = 0; y < hr; y++)
{
    float t = Mathf.Min(1f, (float)y / (hr - 1) * k) * (hr - 1);
    int y0 = Mathf.FloorToInt(t), y1 = Mathf.Min(hr - 1, y0 + 1); float f = t - y0;
    for (int x = 0; x < hr; x++) nh[y, x] = Mathf.Lerp(oh[y0, x], oh[y1, x], f);
}
td.SetHeights(0, 0, nh);
var na = new float[ah, aw, L];
for (int y = 0; y < ah; y++)
{
    int oy = Mathf.Min(ah - 1, Mathf.FloorToInt((y + 0.5f) * k));
    for (int x = 0; x < aw; x++) for (int l = 0; l < L; l++) na[y, x, l] = oa[oy, x, l];
}
td.SetAlphamaps(0, 0, na);
UnityEditor.EditorUtility.SetDirty(td);
UnityEditor.AssetDatabase.SaveAssets();
return $"Home terrain {old} → {td.size}";
