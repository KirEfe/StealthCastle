using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Подсветка «можно действовать» (В14): FxLibrary3D.interactGlint у предмета, у которого сейчас подсказка E (WorldInteractable3D.Focused).
    /// Один экземпляр на сцену: у низа предмета по центру, масштаб корня = наибольший размер предмета по земле (HudProfile3D.glint*).
    /// Новый предмет — эффект перезапускается. Карточка страницы открыта — подсветки нет. Вешает World3D
    /// </summary>
    public class InteractGlint3D : MonoBehaviour
    {
        private GameObject glint;
        private WorldInteractable3D item;
        private bool missing;

        private void LateUpdate()
        {
            var focused = UI.PageCard3D.IsOpen ? null : WorldInteractable3D.Focused;
            if (focused == item) return;
            item = focused;
            if (glint != null) glint.SetActive(false);
            if (item == null || missing) return;
            if (glint == null)
            {
                var prefab = FxLibrary3D.PickOrPlaceholder(FxLibrary3D.Default.interactGlint, null, nameof(FxLibrary3D.interactGlint));
                if (prefab == null) { missing = true; return; }
                glint = FxLibrary3D.Spawn(prefab, "подсветка предмета", transform, Vector3.zero, Quaternion.identity);
            }
            var p = UI.HudProfile3D.Default;
            var b = item.FocusBounds(p.glintFallbackSize);
            float size = Mathf.Clamp(Mathf.Max(b.size.x, b.size.z) * p.glintSizeFactor, p.glintMinSize, p.glintMaxSize);
            glint.transform.SetPositionAndRotation(new Vector3(b.center.x, b.min.y, b.center.z), Quaternion.identity);
            glint.transform.localScale = Vector3.one * (size / Mathf.Max(0.0001f, transform.lossyScale.x)); // Родитель — World3D
            glint.SetActive(true); // Включение заново перезапускает частицы (playOnAwake)
        }
    }
}
