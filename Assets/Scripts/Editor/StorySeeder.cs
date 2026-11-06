using ItRained.Core;
using ItRained.Weather;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Creates the lighting presets (Docs/art_direction.md §5), the dusk and night skies, and the seven LevelStory
    /// assets (Docs/story_plan.md), and links each story to its level. Rerunning overwrites them with these starting
    /// values, keeping their GUIDs; after that, tune them in the Inspector.
    /// </summary>
    public static class StorySeeder {
        private const string LightingFolder = "Assets/Data/Lighting";
        private const string StoryFolder = "Assets/Data/Levels/Story";
        private const string LevelFolder = "Assets/Data/Levels";
        private const string CharacterFolder = "Assets/Prefabs/Characters";
        private const string DestinationFolder = "Assets/Prefabs/Destinations";
        private const string ClearSky = "Assets/Art/Materials/SkyMorning.mat";
        private const string DuskSky = "Assets/Art/Materials/SkyDusk.mat";
        private const string NightSky = "Assets/Art/Materials/SkyNight.mat";

        private static Color Hex(string hex) => ColorUtility.TryParseHtmlString("#" + hex, out Color c) ? c : Color.magenta;

        [MenuItem("It Rained/Data/Seed Level Stories")]
        public static void Seed() {
            System.IO.Directory.CreateDirectory(LightingFolder);
            System.IO.Directory.CreateDirectory(StoryFolder);
            Material clear = AssetDatabase.LoadAssetAtPath<Material>(ClearSky);
            Material dusk = Sky(DuskSky, clear, top: new Color(0.24f, 0.22f, 0.42f), bottom: new Color(0.96f, 0.62f, 0.4f), sun: 1f);
            Material night = Sky(NightSky, clear, top: new Color(0.02f, 0.03f, 0.08f), bottom: new Color(0.1f, 0.12f, 0.2f), sun: 0f);

            // Heading: where the sun stands, 0 = ahead of the rider (+Z), 90 = right. Ground and equator ambient follow
            // the Main scene's morning gradient, tinted per preset.
            TimeOfDay morning = Time("Morning", 25f, 225f, Hex("FFE8C8"), 1f, Hex("B8C8D8"), Hex("A8A39E"), Hex("57524D"), clear, false);
            TimeOfDay noon = Time("Noon", 70f, 0f, Hex("FFFFFF"), 1.1f, Hex("C8D0D8"), Hex("B0ACA8"), Hex("5C5854"), clear, false);
            TimeOfDay afternoon = Time("Afternoon", 40f, 45f, Hex("FFE0B0"), 1f, Hex("C0C0C8"), Hex("B09C88"), Hex("5A4E44"), clear, false);
            TimeOfDay sunset = Time("Sunset", 8f, 0f, Hex("F29E5C"), 0.9f, Hex("8A7A88"), Hex("9A7060"), Hex("40343A"), dusk, true);
            TimeOfDay nightTime = Time("Night", 30f, 0f, Hex("FFD9A0"), 0f, Hex("283048"), Hex("2A2C38"), Hex("15161C"), night, true);

            Seed(1, "OfficeEntrance", morning,
                new[] { Actor("Boss", 0f, 0f, 1f, 0f) },
                "Đúng giờ đấy. Vào làm đi.", "Cậu bơi tới công ty đấy à?", "Trời nắng chang chang mà… thôi, vào đi.");
            Seed(2, "TechLobby", morning,
                new[] { Actor("Thao", -0.7f, 0.3f, -0.6f, 0f), Actor("Guard", -3.95f, 0.3f, -0.2f, 20f),
                        Actor("Receptionist", 0f, 0.3f, -5.45f, 0f) },
                "Mời anh vào, mình bắt đầu nhé.", "Anh lau tạm bằng khăn này rồi mình phỏng vấn.", "Để chú giúp cậu cởi áo mưa ra.");
            Seed(3, "GardenCafe", sunset,
                new[] { Actor("Lan", -0.85f, 0.06f, -3.12f, 0f), Actor("Waiter", 0.55f, 0.06f, -1.9f, -40f) },
                "Anh tới rồi! Em gọi sẵn cà phê sữa đá nè.", "Trời ơi, ướt hết rồi! Khăn giấy nè anh.", "Trời có mưa đâu anh… ha ha ha!");
            Seed(4, "FamilyHouse", afternoon,
                new[] { Actor("Mum", -1.3f, 0f, 0.75f, 0f), Actor("Grandma", -0.35f, 0.15f, -0.55f, 15f) },
                "Về rồi hả con! Rửa tay rồi ăn cơm.", "Đứng đó! Nước nhỏ ướt hết nhà rồi kìa.", "Trong nhà mưa hay sao mà mặc áo mưa vậy con?");
            Seed(5, "QuanNhau", noon,
                new[] { Actor("Tuan", -0.27f, 0f, 1.25f, 0f), Actor("Friend1", 0.63f, 0f, 1.75f, -90f),
                        Actor("Friend2", -0.73f, 0f, 1.75f, 90f) },
                "Tới rồi! Dô dô dô!", "Ướt hết rồi thì nhậu luôn! Dô!", "Đứng yên đó, để tụi tao chụp tấm hình!");
            Seed(6, "LanHouse", sunset,
                new[] { Actor("Lan", -0.75f, 0f, 0.65f, 0f), Actor("LanFather", -0.6f, 0.06f, -0.55f, 0f) },
                "Ừm. Chở con bé cẩn thận.", "Lau đi. Đừng để con bé ướt.", "Áo đó cũ rồi, lấy cái của bác mà mặc.");
            Seed(7, "FamilyHouseNight", nightTime,
                new[] { Actor("Dad", -2.2f, 0f, 0.8f, 0f), Actor("Brother", -1.2f, 0f, 0.9f, 0f),
                        Actor("Grandma", -0.35f, 0.15f, -0.55f, 15f), Actor("Mum", -0.95f, 0.15f, -5.37f, 0f),
                        Actor("Dog", -0.4f, 0f, 1.2f, 0f) },
                "Về rồi! Cả nhà vỗ tay nào!", "Lấy khăn! Lấy khăn mau lên!", "Anh hai ơi, cho em chụp hình với!");
            AssetDatabase.SaveAssets();
            Debug.Log("Level stories seeded");
        }

        // Yaw 0 faces the street: the characters face +Z at rest, like the set's facade.
        private static StoryActor Actor(string prefab, float x, float y, float z, float yaw) =>
            new StoryActor(Load<GameObject>($"{CharacterFolder}/{prefab}.prefab"), new Vector3(x, y, z), yaw);

        private static void Seed(int number, string destination, TimeOfDay time, StoryActor[] cast,
            string perfect, string wet, string coated) {
            LevelStory story = LoadOrCreate<LevelStory>($"{StoryFolder}/Level{number:00}Story.asset");
            story.Configure(Load<GameObject>($"{DestinationFolder}/{destination}.prefab"), cast, time, perfect, wet, coated);
            EditorUtility.SetDirty(story);
            var level = Load<LevelConfig>($"{LevelFolder}/Level{number:00}.asset");
            var serialized = new SerializedObject(level);
            serialized.FindProperty("_story").objectReferenceValue = story;
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        private static TimeOfDay Time(string name, float elevation, float heading, Color sun, float intensity,
            Color sky, Color equator, Color ground, Material skybox, bool lamps) {
            TimeOfDay time = LoadOrCreate<TimeOfDay>($"{LightingFolder}/{name}.asset");
            time.Configure(elevation, heading, sun, intensity, sky, equator, ground, skybox, lamps);
            EditorUtility.SetDirty(time);
            return time;
        }

        private static Material Sky(string path, Material from, Color top, Color bottom, float sun) {
            var sky = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (sky == null) {
                sky = new Material(from);
                AssetDatabase.CreateAsset(sky, path);
            }
            sky.SetColor("_SkyGradientTop", top);
            sky.SetColor("_SkyGradientBottom", bottom);
            sky.SetColor("_HorizonLineColor", Color.Lerp(top, bottom, 0.5f));
            sky.SetFloat("_SunDiscContribution", sun);
            sky.SetFloat("_SunHaloContribution", sun * 0.5f);
            EditorUtility.SetDirty(sky);
            return sky;
        }

        private static T Load<T>(string path) where T : Object {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            Debug.Assert(asset != null, $"missing {path}; run It Rained/Art/Build Story Prefabs first");
            return asset;
        }

        private static T LoadOrCreate<T>(string path) where T : ScriptableObject {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset == null) {
                asset = ScriptableObject.CreateInstance<T>();
                AssetDatabase.CreateAsset(asset, path);
            }
            return asset;
        }
    }
}
