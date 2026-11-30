using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Небольшой разбор JSON для раскладок зон (Tools/LevelDesign/zones/*.json): объект → Dictionary,
    /// массив → List, число → double. JsonUtility не умеет массивы массивов ([[x, y], …]).
    /// </summary>
    public static class MiniJson3D
    {
        public static object Parse(string text)
        {
            int i = 0;
            var value = Value(text, ref i);
            return value;
        }

        // --- Удобные чтения
        public static Dictionary<string, object> Obj(object o) => o as Dictionary<string, object>;
        public static List<object> Arr(object o) => o as List<object> ?? new List<object>();
        public static float F(object o) => o is double d ? (float)d : 0f;
        public static string S(object o) => o as string ?? "";
        public static object Get(Dictionary<string, object> o, string key) => o != null && o.TryGetValue(key, out var v) ? v : null;
        public static Vector2 V2(object o) { var a = Arr(o); return a.Count >= 2 ? new Vector2(F(a[0]), F(a[1])) : Vector2.zero; }
        public static Vector2[] Line(object o)
        {
            var a = Arr(o); var r = new Vector2[a.Count];
            for (int i = 0; i < a.Count; i++) r[i] = V2(a[i]);
            return r;
        }

        private static void Skip(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }

        private static object Value(string s, ref int i)
        {
            Skip(s, ref i);
            char c = s[i];
            if (c == '{')
            {
                var o = new Dictionary<string, object>(); i++;
                Skip(s, ref i);
                if (s[i] == '}') { i++; return o; }
                while (true)
                {
                    Skip(s, ref i);
                    string key = Str(s, ref i);
                    Skip(s, ref i); i++; // ':'
                    o[key] = Value(s, ref i);
                    Skip(s, ref i);
                    if (s[i++] == '}') return o; // иначе ','
                }
            }
            if (c == '[')
            {
                var a = new List<object>(); i++;
                Skip(s, ref i);
                if (s[i] == ']') { i++; return a; }
                while (true)
                {
                    a.Add(Value(s, ref i));
                    Skip(s, ref i);
                    if (s[i++] == ']') return a;
                }
            }
            if (c == '"') return Str(s, ref i);
            if (s.Substring(i).StartsWith("true")) { i += 4; return true; }
            if (s.Substring(i).StartsWith("false")) { i += 5; return false; }
            if (s.Substring(i).StartsWith("null")) { i += 4; return null; }
            int start = i;
            while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            return double.Parse(s.Substring(start, i - start), CultureInfo.InvariantCulture);
        }

        private static string Str(string s, ref int i)
        {
            var sb = new StringBuilder(); i++; // '"'
            while (s[i] != '"')
            {
                if (s[i] == '\\')
                {
                    i++;
                    char e = s[i];
                    if (e == 'n') sb.Append('\n');
                    else if (e == 't') sb.Append('\t');
                    else if (e == 'u') { sb.Append((char)int.Parse(s.Substring(i + 1, 4), NumberStyles.HexNumber)); i += 4; }
                    else sb.Append(e);
                }
                else sb.Append(s[i]);
                i++;
            }
            i++;
            return sb.ToString();
        }
    }
}
