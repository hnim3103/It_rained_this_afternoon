using ItRained.Cameras;
using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using ItRained.Traffic;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>Creates GameTuning, CameraTuning, HandControlTuning and the seven LevelConfig assets from the GDD tables; never overwrites an existing asset.</summary>
    public static class LevelSeeder {
        private const string TuningPath = "Assets/Data/Tuning/GameTuning.asset";
        private const string LevelFolder = "Assets/Data/Levels";
        private const string CameraTuningPath = "Assets/Data/Tuning/CameraTuning.asset";
        internal const string HandTuningPath = "Assets/Data/Tuning/HandControlTuning.asset";
        private const string WeatherLookPath = "Assets/Data/Weather/WeatherLook.asset";
        private const string TextPath = "Assets/Data/Text/GameText.asset";

        private const float CloudLingerTime = 6f;   // s, every level (development plan §4.3)
        private const int RushHourLevel = 4;                // development plan §4.4
        private const float RushHourBehindShare = 0.45f;

        // GDD §6 as tuned in development plan §4.3 (task 3.3, balance simulator). Starting values only: once an asset exists, tune it in the Inspector.
        // Titles and intros: Story v2 (Docs/story_plan.md §2a); StoryV2Applier writes them into existing levels.
        private static readonly LevelRow[] Levels = {
            new LevelRow(1, "Sáng thứ Hai đi chợ", "Mẹ sai đi chợ sớm. Trời xanh trong, mà mẹ vẫn dặn đem theo áo mưa.",
                800f, 120f, 70f, 60f, 0.8f, Weather(25f, 35f, 8f, 35f, 5f, 0.10f, 0f, 1f, 0f, 0f, 0)),
            new LevelRow(2, "Đi phỏng vấn", "Phỏng vấn lúc một giờ rưỡi. Ướt nhẹp mà bước vào sảnh là coi như xong.",
                1000f, 110f, 40f, 50f, 1.0f, Weather(15f, 25f, 8f, 35f, 4f, 0.10f, 1f, 2f, 1f, 0.10f, 2)),
            new LevelRow(3, "Đi hẹn hò", "Hẹn Lan sáu rưỡi ở quán cà phê phố cũ. Trùm áo mưa lúc trời tạnh là hết cơ hội.",
                1000f, 90f, 70f, 25f, 1.0f, Weather(15f, 25f, 4f, 25f, 4f, 0.15f, 3f, 1f, 0f, 0.20f, 0)),
            new LevelRow(4, "Ngày đầu đi làm", "Ngày đầu đi làm, tám giờ đúng. Mà cả Sài Gòn cũng đang ra đường cùng lúc.",
                1200f, 108f, 70f, 50f, 2.0f, Weather(20f, 30f, 6f, 30f, 4f, 0.15f, 1f, 2f, 1f, 0.15f, 0)),
            new LevelRow(5, "Cơn rào bất chợt", "Sinh nhật Tuấn ở quán nhậu. Trời chiều Sài Gòn đổi mặt nhanh hơn người yêu cũ.",
                1300f, 115f, 50f, 50f, 1.4f, Weather(25f, 35f, 5f, 35f, 2f, 0.10f, 0f, 1f, 2f, 0.20f, 0)),
            new LevelRow(6, "Đón người yêu", "Đón Lan lúc sáu giờ, ra mắt bố Lan lần đầu. Mây đen dọa hoài mà chẳng chịu mưa.",
                1500f, 130f, 45f, 35f, 1.5f, Weather(25f, 35f, 8f, 35f, 3f, 0.35f, 1f, 2f, 1f, 0.15f, 0)),
            new LevelRow(7, "Bão về", "Bão về thật rồi. Chở Lan về ăn cơm Chủ nhật, cả nhà đang đợi.",
                1800f, 160f, 55f, 60f, 1.8f, Weather(25f, 35f, 8f, 35f, 2f, 0.25f, 0f, 1f, 2f, 0.40f, 0)),
        };

        [MenuItem("It Rained/Data/Create Missing Level Assets")]
        public static void CreateMissingAssets() {
            if (AssetDatabase.LoadAssetAtPath<GameTuning>(TuningPath) == null) {
                AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<GameTuning>(), TuningPath);
            }

            if (AssetDatabase.LoadAssetAtPath<CameraTuning>(CameraTuningPath) == null) {
                AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<CameraTuning>(), CameraTuningPath);
            }

            if (AssetDatabase.LoadAssetAtPath<HandControlTuning>(HandTuningPath) == null) {
                AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<HandControlTuning>(), HandTuningPath);
            }

            if (!AssetDatabase.IsValidFolder("Assets/Data/Weather")) {
                AssetDatabase.CreateFolder("Assets/Data", "Weather");
            }
            if (AssetDatabase.LoadAssetAtPath<WeatherLook>(WeatherLookPath) == null) {
                AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<WeatherLook>(), WeatherLookPath);
            }

            if (!AssetDatabase.IsValidFolder("Assets/Data/Text")) {
                AssetDatabase.CreateFolder("Assets/Data", "Text");
            }
            if (AssetDatabase.LoadAssetAtPath<GameTextTable>(TextPath) == null) {
                AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<GameTextTable>(), TextPath);
            }

            foreach (LevelRow row in Levels) {
                string path = $"{LevelFolder}/Level{row.Number:00}.asset";
                if (AssetDatabase.LoadAssetAtPath<LevelConfig>(path) != null) {
                    continue;   // never overwrite a level someone has tuned
                }

                var level = ScriptableObject.CreateInstance<LevelConfig>();
                level.Configure(row.Number, row.Title, row.Intro, row.Distance, row.TimeLimit,
                    row.WetLimit, row.EmbarrassmentLimit, row.TrafficDensity, row.Weather,
                    row.Number == RushHourLevel ? new TrafficSettings(RushHourBehindShare) : new TrafficSettings());
                AssetDatabase.CreateAsset(level, path);
            }

            AssetDatabase.SaveAssets();
        }

        // seed > 0 = fixed seed (level 2, GDD §10 as changed in development plan §0); 0 = a new random seed each attempt.
        private static WeatherSettings Weather(float clearMin, float clearMax, float rainMin, float rainMax,
            float warning, float falseAlarm, float drizzle, float rain, float downpour, float change, int seed) {
            return new WeatherSettings(new FloatRange(clearMin, clearMax), new FloatRange(rainMin, rainMax), warning,
                falseAlarm, change, drizzle, rain, downpour, CloudLingerTime, seed > 0, seed);
        }

        private readonly struct LevelRow {
            public LevelRow(int number, string title, string intro, float distance, float timeLimit, float wetLimit,
                float embarrassmentLimit, float trafficDensity, WeatherSettings weather) {
                Number = number;
                Title = title;
                Intro = intro;
                Distance = distance;
                TimeLimit = timeLimit;
                WetLimit = wetLimit;
                EmbarrassmentLimit = embarrassmentLimit;
                TrafficDensity = trafficDensity;
                Weather = weather;
            }

            public int Number { get; }
            public string Title { get; }
            public string Intro { get; }
            public float Distance { get; }
            public float TimeLimit { get; }
            public float WetLimit { get; }
            public float EmbarrassmentLimit { get; }
            public float TrafficDensity { get; }
            public WeatherSettings Weather { get; }
        }
    }
}
