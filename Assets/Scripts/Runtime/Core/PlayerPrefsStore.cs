using UnityEngine;

namespace ItRained.Core {
    /// <summary>Progress kept in PlayerPrefs: the browser's IndexedDB on the Web build, the registry on Windows.</summary>
    public sealed class PlayerPrefsStore : IProgressStore {
        public int GetInt(string key, int fallback) => PlayerPrefs.GetInt(key, fallback);
        public void SetInt(string key, int value) => PlayerPrefs.SetInt(key, value);
        public float GetFloat(string key, float fallback) => PlayerPrefs.GetFloat(key, fallback);
        public void SetFloat(string key, float value) => PlayerPrefs.SetFloat(key, value);
        public string GetString(string key, string fallback) => PlayerPrefs.GetString(key, fallback);
        public void SetString(string key, string value) => PlayerPrefs.SetString(key, value);
        public void Save() => PlayerPrefs.Save();   // the Web build only writes to IndexedDB on Save
    }
}
