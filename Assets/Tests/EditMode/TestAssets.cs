using System.Linq;
using ItRained.Core;
using UnityEditor;

namespace ItRained.Tests {
    public static class TestAssets {
        public static LevelConfig[] Levels() =>
            AssetDatabase.FindAssets("t:LevelConfig", new[] { "Assets/Data/Levels" })
                .Select(guid => AssetDatabase.LoadAssetAtPath<LevelConfig>(AssetDatabase.GUIDToAssetPath(guid)))
                .OrderBy(level => level.Number)
                .ToArray();

        public static GameTuning Tuning() =>
            AssetDatabase.LoadAssetAtPath<GameTuning>("Assets/Data/Tuning/GameTuning.asset");

        public static ItRained.Cameras.CameraTuning Camera() =>
            AssetDatabase.LoadAssetAtPath<ItRained.Cameras.CameraTuning>("Assets/Data/Tuning/CameraTuning.asset");

        public static QualityProfile Quality(string name) =>
            AssetDatabase.LoadAssetAtPath<QualityProfile>($"Assets/Data/Tuning/{name}.asset");
    }
}
