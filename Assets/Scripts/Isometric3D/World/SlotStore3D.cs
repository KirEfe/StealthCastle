using System;
using System.Collections.Generic;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ячейки со стопками (К18 сумка, К19 сундук) — только логика, без отрисовки и без Unity-объектов.
    /// В ячейке — стопка одного вида до предела. Добавление: сначала в стопки того же вида, потом в первые свободные ячейки.
    /// Сохраняется строками «вид|число» по ячейкам (пустая — «-1|0»)
    /// </summary>
    [Serializable]
    public class SlotStore3D
    {
        public struct Slot
        {
            public int kind;   // ResourceKind3D; -1 — пусто
            public int count;
            public bool Empty => kind < 0 || count <= 0;
        }

        private readonly List<Slot> slots = new List<Slot>();
        public int StackLimit { get; private set; }
        public int SlotCount => slots.Count;
        public Slot this[int i] => slots[i];

        /// <summary>Что-то поменялось (окна перерисовываются, сохранение)</summary>
        public event Action Changed;

        public SlotStore3D(int slotCount, int stackLimit) => Fit(slotCount, stackLimit);

        /// <summary>Число ячеек и предел из профиля. Ячеек меньше, чем занято, не становится — лишнее не пропадает</summary>
        public void Fit(int slotCount, int stackLimit)
        {
            StackLimit = Math.Max(1, stackLimit);
            int used = 0;
            for (int i = 0; i < slots.Count; i++) if (!slots[i].Empty) used = i + 1;
            int n = Math.Max(Math.Max(1, slotCount), used);
            while (slots.Count < n) slots.Add(new Slot { kind = -1 });
            while (slots.Count > n) slots.RemoveAt(slots.Count - 1);
        }

        public void Clear()
        {
            for (int i = 0; i < slots.Count; i++) slots[i] = new Slot { kind = -1 };
            Changed?.Invoke();
        }

        public int Count(int kind)
        {
            int n = 0;
            foreach (var s in slots) if (!s.Empty && s.kind == kind) n += s.count;
            return n;
        }

        public int Total
        {
            get { int n = 0; foreach (var s in slots) if (!s.Empty) n += s.count; return n; }
        }

        /// <summary>Сколько единиц этого вида ещё влезет</summary>
        public int Room(int kind)
        {
            int n = 0;
            foreach (var s in slots) n += s.Empty ? StackLimit : s.kind == kind ? Math.Max(0, StackLimit - s.count) : 0;
            return n;
        }

        /// <summary>Положить: в стопки того же вида, затем в первые свободные. Возвращает, сколько легло</summary>
        public int Add(int kind, int amount)
        {
            if (kind < 0 || amount <= 0) return 0;
            int left = amount;
            for (int i = 0; i < slots.Count && left > 0; i++)
            {
                var s = slots[i];
                if (s.Empty || s.kind != kind || s.count >= StackLimit) continue;
                int put = Math.Min(left, StackLimit - s.count);
                s.count += put; left -= put; slots[i] = s;
            }
            for (int i = 0; i < slots.Count && left > 0; i++)
            {
                if (!slots[i].Empty) continue;
                int put = Math.Min(left, StackLimit);
                slots[i] = new Slot { kind = kind, count = put };
                left -= put;
            }
            if (left != amount) Changed?.Invoke();
            return amount - left;
        }

        /// <summary>Забрать до amount единиц вида (с последних ячеек). Возвращает, сколько забрано</summary>
        public int Remove(int kind, int amount)
        {
            int left = amount;
            for (int i = slots.Count - 1; i >= 0 && left > 0; i--)
            {
                var s = slots[i];
                if (s.Empty || s.kind != kind) continue;
                int take = Math.Min(left, s.count);
                s.count -= take; left -= take;
                slots[i] = s.count > 0 ? s : new Slot { kind = -1 };
            }
            if (left != amount) Changed?.Invoke();
            return amount - left;
        }

        /// <summary>Выбросить стопку целиком (выброшенное пропадает)</summary>
        public Slot Discard(int index)
        {
            var s = slots[index];
            slots[index] = new Slot { kind = -1 };
            if (!s.Empty) Changed?.Invoke();
            return s;
        }

        /// <summary>
        /// Перенести из ячейки в ячейку (в том числе между хранилищами): целиком или одну единицу.
        /// В пустую или такую же стопку — сколько влезет; в чужую стопку целиком — местами (если обе влезают). Возвращает, сколько ушло
        /// </summary>
        public static int Move(SlotStore3D from, int fromIndex, SlotStore3D to, int toIndex, bool one)
        {
            if (from == to && fromIndex == toIndex) return 0;
            var a = from.slots[fromIndex];
            if (a.Empty) return 0;
            var b = to.slots[toIndex];
            int want = one ? 1 : a.count;
            if (b.Empty || b.kind == a.kind)
            {
                int room = to.StackLimit - (b.Empty ? 0 : b.count);
                int put = Math.Min(want, room);
                if (put <= 0) return 0;
                to.slots[toIndex] = new Slot { kind = a.kind, count = (b.Empty ? 0 : b.count) + put };
                a.count -= put;
                from.slots[fromIndex] = a.count > 0 ? a : new Slot { kind = -1 };
                from.Changed?.Invoke();
                if (to != from) to.Changed?.Invoke();
                return put;
            }
            if (one || a.count > to.StackLimit || b.count > from.StackLimit) return 0; // Поменять местами можно только целиком
            from.slots[fromIndex] = b;
            to.slots[toIndex] = a;
            from.Changed?.Invoke();
            if (to != from) to.Changed?.Invoke();
            return a.count;
        }

        /// <summary>«Выложить всё»: каждая стопка — к таким же, затем в свободные; что не влезло, остаётся. Возвращает, сколько ушло</summary>
        public static int MoveAll(SlotStore3D from, SlotStore3D to)
        {
            int moved = 0;
            for (int i = 0; i < from.slots.Count; i++)
            {
                var s = from.slots[i];
                if (s.Empty) continue;
                int put = to.Add(s.kind, s.count);
                s.count -= put; moved += put;
                from.slots[i] = s.count > 0 ? s : new Slot { kind = -1 };
            }
            if (moved > 0) from.Changed?.Invoke();
            return moved;
        }

        /// <summary>Количества по видам (для узелка и телеметрии)</summary>
        public int[] ToCounts(int kinds)
        {
            var counts = new int[kinds];
            foreach (var s in slots) if (!s.Empty && s.kind < kinds) counts[s.kind] += s.count;
            return counts;
        }

        public List<string> Save()
        {
            var list = new List<string>();
            foreach (var s in slots) list.Add(s.Empty ? "-1|0" : $"{s.kind}|{s.count}");
            return list;
        }

        /// <summary>Восстановить ячейки как были (раскладка игрока сохраняется). Убранные виды отбрасываются</summary>
        public void Load(List<string> saved, Func<int, bool> keepKind)
        {
            if (saved == null) return;
            if (saved.Count > slots.Count) Fit(saved.Count, StackLimit);
            for (int i = 0; i < slots.Count; i++)
            {
                var s = new Slot { kind = -1 };
                if (i < saved.Count)
                {
                    var parts = saved[i].Split('|');
                    if (parts.Length == 2 && int.TryParse(parts[0], out int k) && int.TryParse(parts[1], out int n) && k >= 0 && n > 0 && keepKind(k))
                        s = new Slot { kind = k, count = n };
                }
                slots[i] = s;
            }
        }
    }
}
