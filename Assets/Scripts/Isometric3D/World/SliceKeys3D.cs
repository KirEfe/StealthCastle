namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Имена флагов и счётчиков хода игры (К1, срез). Это ключи сохранения, а не настройки:
    /// задания (QuestDef3D), реплики (DialogueSet3D) и предметы мира ссылаются на них строкой из ассета.
    /// Новый ключ — сюда, чтобы код и ассеты писали одно и то же имя
    /// </summary>
    public static class SliceKeys3D
    {
        // Задание Лешего (02 §14, шаги 1–7)
        public const string LeshyQuestStarted = "leshy.quest_started"; // Рябина у калитки рассказала про Лешего
        public const string LeshyMeadowFound = "leshy.meadow_found";   // Героиня дошла до луга
        public const string LeshyBeacons = "leshy.beacons";            // Счётчик: зажжённые маяки луга
        public const string LeshyLoopOff = "leshy.loop_off";           // Кружение снято (3 маяка)
        public const string LeshyOakTold = "leshy.oak_told";           // Рябина рассказала про дуб
        public const string LeshyNonameHeard = "leshy.noname_heard";   // Первый разговор после кружения («не помню»)
        public const string LeshyNameKnown = "leshy.name_known";       // Прочитана зарубка на дубе
        public const string LeshyKeeperCounted = "leshy.keeper_counted"; // Туман уже ослаблен за Лешего (SaveKeeper один раз)
        public const string LeshySaved = "leshy.saved";                // Леший пришёл в себя
        public const string HeroineLoopSaid = "heroine.loop_said";     // Героиня уже сказала про пень при возврате кружением
        public const string HintGiftSwitchShown = "hint.gift_switch_shown"; // Подсказка про Q показана
        /// <summary>Префикс флага «маяк горит»: beacon.&lt;имя метки&gt;</summary>
        public const string BeaconLitPrefix = "beacon.";

        // Страница Земляники и дар Земля (шаги 8–10)
        public const string PageEarth = "page.earth";
        public const string BridgeZ1Ravine = "bridge.z1_ravine";
        public const string MedallionRavineFelt = "medallion.ravine_felt";
        public const string SliceDone = "slice.done";                 // Конец среза у порога Бора пройден (К28)

        // Пролог в доме (02 §14.1, К21–К27)
        public const string PrologueStarted = "prologue.started";     // Новая игра: героиня поставлена у калитки
        public const string PrologueDiary = "prologue.diary";         // 0.1 дневник прочитан
        public const string PrologueCandle = "prologue.candle";       // 0.4 первая свеча сделана у камина
        public const string PrologueRjabina = "prologue.rjabina";     // 0.5 Рябина призвана (медальон, ветвь цветёт)
        public const string PrologueNicheSaid = "prologue.niche_said"; // Рябина сказала про нишу
        public const string PrologueGrimoire = "prologue.grimoire";   // 0.6 ниша открыта, страница Огня, дар Огонь
        public const string PrologueHearth = "prologue.hearth";       // Очаг зажжён искрой — дом тёплый
        public const string PrologueDone = "prologue.done";           // Пролог завершён: калитка открыта
        public const string HintCandleShown = "hint.candle_shown";    // Подсказка «F — зажечь свечу» показана
        /// <summary>Все флаги пролога: пропуск (F1, К27) и старые сохранения (до v6) ставят их разом</summary>
        public static readonly string[] PrologueAll =
            { PrologueStarted, PrologueDiary, PrologueCandle, PrologueRjabina, PrologueNicheSaid, PrologueGrimoire, PrologueHearth, PrologueDone, HintCandleShown };

        // Дары (id для реестра даров, этап 4)
        public const string GiftFire = "fire";
        public const string GiftEarth = "earth";
    }
}
