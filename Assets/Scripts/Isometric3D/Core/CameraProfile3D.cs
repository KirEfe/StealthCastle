using System;
using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Т5: настройки камеры в ассете (правило автора: все настройки доступны, не в коде).
    /// Вид леса и вид дома: наклон, дистанция, сдвиг кадра. Камера сцены берёт свой вид по полю Place
    /// и подхватывает правки ассета сразу, в том числе в Play mode (правки сохраняются в ассете).
    /// Ассет по умолчанию — Resources/CameraProfile3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Camera Profile", fileName = "CameraProfile3D")]
    public class CameraProfile3D : ScriptableObject
    {
        public enum Place { None, Forest, Home }

        [Serializable]
        public class View
        {
            [Tooltip("Наклон камеры, градусы (10 — почти сбоку, 80 — почти сверху)")]
            [Range(10f, 80f)] public float pitch = 38f;
            [Tooltip("Дистанция до героини, м")]
            [Range(5f, 30f)] public float zoom = 15f;
            [Tooltip("Сдвиг кадра по земле вдоль оси камеры, м. Минус — к камере: героиня выше центра, " +
                     "за ней (вниз по экрану) видно больше. Сейчас −1,2: сзади 5,7 м, впереди 15,4 м")]
            [Range(-5f, 5f)] public float frameShift = -1.2f;
            [Tooltip("Поворот камеры вокруг вертикали, градусы (45 — классическая изометрия)")]
            [Range(0f, 360f)] public float yaw = 45f;
        }

        [Tooltip("Лес (Isometric3D_World)")]
        public View forest = new View();
        [Tooltip("Дом и участок (Isometric3D_Home)")]
        public View home = new View();

        public View Get(Place place) => place switch
        {
            Place.Forest => forest,
            Place.Home => home,
            _ => null,
        };

        private static CameraProfile3D active;

        /// <summary>Профиль по умолчанию — ассет из Resources (сам ассет, а не копия: правки в Play mode сохраняются)</summary>
        public static CameraProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<CameraProfile3D>("CameraProfile3D");
                if (active == null)
                {
                    active = CreateInstance<CameraProfile3D>();
                    active.name = "CameraProfile3D (default, no asset)";
                }
                return active;
            }
        }
    }
}
