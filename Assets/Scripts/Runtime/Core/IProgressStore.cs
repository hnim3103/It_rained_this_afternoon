namespace ItRained.Core {
    /// <summary>Where Progress keeps its values: PlayerPrefs in the game (the Web build has no file saves), memory in tests.</summary>
    public interface IProgressStore {
        int GetInt(string key, int fallback);
        void SetInt(string key, int value);
        float GetFloat(string key, float fallback);
        void SetFloat(string key, float value);
        string GetString(string key, string fallback);
        void SetString(string key, string value);
        void Save();
    }
}
