namespace ItRained.Core {
    /// <summary>What the menu hands to the Main scene: the level to play (null = the scene's own default).</summary>
    public static class MenuChoice {
        public static LevelConfig Level { get; set; }
    }
}
