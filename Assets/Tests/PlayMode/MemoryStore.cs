using System.Collections.Generic;
using ItRained.Core;

namespace ItRained.Tests {
    /// <summary>Progress kept in memory, so a test's win never reaches the player's PlayerPrefs.</summary>
    public sealed class MemoryStore : IProgressStore {
        private readonly Dictionary<string, object> _values = new Dictionary<string, object>();

        public int GetInt(string key, int fallback) => _values.TryGetValue(key, out object v) ? (int)v : fallback;
        public void SetInt(string key, int value) => _values[key] = value;
        public float GetFloat(string key, float fallback) => _values.TryGetValue(key, out object v) ? (float)v : fallback;
        public void SetFloat(string key, float value) => _values[key] = value;
        public string GetString(string key, string fallback) => _values.TryGetValue(key, out object v) ? (string)v : fallback;
        public void SetString(string key, string value) => _values[key] = value;
        public void Save() { }
    }
}
