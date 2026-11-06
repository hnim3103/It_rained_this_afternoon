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
        private const string Palette = "Assets/Art/Materials/Palette.mat";
        private const string PaletteTexture = "Assets/Art/Textures/Palette.png";
        private const string PaletteNight = "Assets/Art/Materials/PaletteNight.mat";
        private const string PaletteGlow = "Assets/Art/Textures/PaletteNightGlow.png";
        private const int SwatchColumns = 8;      // swatch i sits in column i % 8, row i / 8 of the grid (art_direction.md §4)
        private const int SwatchGrid = 32;        // cells across the texture
        // Night glow per swatch: windows light up warm, shop sign colours glow at half their own colour.
        private static readonly Color WindowGlow = new Color(1f, 0.84f, 0.59f);
        private const int WindowSwatch = 6;
        private static readonly int[] SignSwatches = { 8, 9, 10, 11 };
        private const float SignGlow = 0.5f;

        private static Color Hex(string hex) => ColorUtility.TryParseHtmlString("#" + hex, out Color c) ? c : Color.magenta;

        [MenuItem("It Rained/Data/Seed Level Stories")]
        public static void Seed() {
            System.IO.Directory.CreateDirectory(LightingFolder);
            System.IO.Directory.CreateDirectory(StoryFolder);
            Material clear = AssetDatabase.LoadAssetAtPath<Material>(ClearSky);
            Material dusk = Sky(DuskSky, clear, top: new Color(0.24f, 0.22f, 0.42f), bottom: new Color(0.96f, 0.62f, 0.4f), sun: 1f);
            Material night = Sky(NightSky, clear, top: new Color(0.02f, 0.03f, 0.08f), bottom: new Color(0.1f, 0.12f, 0.2f), sun: 0f);
            NightPalette();

            // Heading: where the sun stands, 0 = ahead of the rider (+Z), 90 = right. Ground and equator ambient follow
            // the Main scene's morning gradient, tinted per preset.
            TimeOfDay morning = Time("Morning", 25f, 225f, Hex("FFE8C8"), 1f, Hex("B8C8D8"), Hex("A8A39E"), Hex("57524D"), clear, false, Color.white);
            TimeOfDay noon = Time("Noon", 70f, 0f, Hex("FFFFFF"), 1.1f, Hex("C8D0D8"), Hex("B0ACA8"), Hex("5C5854"), clear, false, Color.white);
            TimeOfDay afternoon = Time("Afternoon", 40f, 45f, Hex("FFE0B0"), 1f, Hex("C0C0C8"), Hex("B09C88"), Hex("5A4E44"), clear, false, Color.white);
            TimeOfDay sunset = Time("Sunset", 8f, 0f, Hex("F29E5C"), 0.9f, Hex("8A7A88"), Hex("9A7060"), Hex("40343A"), dusk, true, Hex("C8A898"));
            TimeOfDay nightTime = Time("Night", 30f, 0f, Hex("FFD9A0"), 0f, Hex("283048"), Hex("2A2C38"), Hex("15161C"), night, true, Hex("2A3450"));

            Seed(1, "OfficeEntrance", morning,
                new[] { Actor("Boss", 0f, 0f, 1f, 0f) },
                "Thời tiết thế này mà vẫn đến đúng giờ. Đúng là xứng đáng với mức lương 5 triệu!",
                "Mấy giờ rồi hả? Tháng này trừ lương!",
                "Ha ha! Minh bơi tới công ty à?",
                "Hôm nay công ty mình có bão riêng à?");
            Seed(2, "TechLobby", morning,
                new[] { Actor("Thao", -0.7f, 0.3f, -0.6f, 0f), Actor("Guard", -3.95f, 0.3f, -0.2f, 20f),
                        Actor("Receptionist", 0f, 0.3f, -5.45f, 0f) },
                "Mời anh vào, mình bắt đầu nhé.", "Rất tiếc, chúng tôi đã phỏng vấn người khác rồi.", "Anh lau tạm bằng khăn này rồi mình phỏng vấn.", "Để chú giúp cậu cởi áo mưa ra.");
            Seed(3, "GardenCafe", sunset,
                new[] { Actor("Lan", -0.85f, 0.06f, -3.12f, 0f), Actor("Waiter", 0.55f, 0.06f, -1.9f, -40f) },
                "Anh tới rồi! Em gọi sẵn cà phê sữa đá nè.", "Em đợi anh nửa tiếng rồi đó…", "Trời ơi, ướt hết rồi! Khăn giấy nè anh.", "Trời có mưa đâu anh… ha ha ha!");
            Seed(4, "FamilyHouse", afternoon,
                new[] { Actor("Mum", -1.3f, 0f, 0.75f, 0f), Actor("Grandma", -0.35f, 0.15f, -0.55f, 15f) },
                "Về rồi hả con! Rửa tay rồi ăn cơm.", "Cơm nguội hết rồi con ơi!", "Đứng đó! Nước nhỏ ướt hết nhà rồi kìa.", "Trong nhà mưa hay sao mà mặc áo mưa vậy con?");
            Seed(5, "QuanNhau", noon,
                new[] { Actor("Tuan", -0.27f, 0f, 1.25f, 0f), Actor("Friend1", 0.63f, 0f, 1.75f, -90f),
                        Actor("Friend2", -0.73f, 0f, 1.75f, 90f) },
                "Tới rồi! Dô dô dô!", "Trễ rồi, phạt ba ly!", "Ướt hết rồi thì nhậu luôn! Dô!", "Đứng yên đó, để tụi tao chụp tấm hình!");
            Seed(6, "LanHouse", sunset,
                new[] { Actor("Lan", -0.75f, 0f, 0.65f, 0f), Actor("LanFather", -0.6f, 0.06f, -0.55f, 0f) },
                "Ừm. Chở con bé cẩn thận.", "Sáu giờ là sáu giờ. Con bé đợi nãy giờ.", "Lau đi. Đừng để con bé ướt.", "Áo đó cũ rồi, lấy cái của bác mà mặc.");
            Seed(7, "FamilyHouseNight", nightTime,
                new[] { Actor("Dad", -2.2f, 0f, 0.8f, 0f), Actor("Brother", -1.2f, 0f, 0.9f, 0f),
                        Actor("Grandma", -0.35f, 0.15f, -0.55f, 15f), Actor("Mum", -0.95f, 0.15f, -5.37f, 0f),
                        Actor("Dog", -0.4f, 0f, 1.2f, 0f) },
                "Về rồi! Cả nhà vỗ tay nào!", "Cả nhà ăn xong hết rồi…", "Lấy khăn! Lấy khăn mau lên!", "Anh hai ơi, cho em chụp hình với!");
            AssetDatabase.SaveAssets();
            Debug.Log("Level stories seeded");
        }

        // Yaw 0 faces the street: the characters face +Z at rest, like the set's facade.
        private static StoryActor Actor(string prefab, float x, float y, float z, float yaw) =>
            new StoryActor(Load<GameObject>($"{CharacterFolder}/{prefab}.prefab"), new Vector3(x, y, z), yaw);

        private static void Seed(int number, string destination, TimeOfDay time, StoryActor[] cast,
            string victory, string late, string soaked, string embarrassed) {
            LevelStory story = LoadOrCreate<LevelStory>($"{StoryFolder}/Level{number:00}Story.asset");
            story.Configure(Load<GameObject>($"{DestinationFolder}/{destination}.prefab"), cast, time, victory, late, soaked, embarrassed);
            EditorUtility.SetDirty(story);
            var level = Load<LevelConfig>($"{LevelFolder}/Level{number:00}.asset");
            var serialized = new SerializedObject(level);
            serialized.FindProperty("_story").objectReferenceValue = story;
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        private static TimeOfDay Time(string name, float elevation, float heading, Color sun, float intensity,
            Color sky, Color equator, Color ground, Material skybox, bool lamps, Color tint) {
            TimeOfDay time = LoadOrCreate<TimeOfDay>($"{LightingFolder}/{name}.asset");
            time.Configure(elevation, heading, sun, intensity, sky, equator, ground, skybox, lamps, tint);
            EditorUtility.SetDirty(time);
            return time;
        }

        /// <summary>PaletteNight.mat: Palette.mat plus an emission map where only the window and sign swatches glow.</summary>
        private static void NightPalette() {
            var source = new Texture2D(2, 2);
            source.LoadImage(System.IO.File.ReadAllBytes(PaletteTexture));
            var glow = new Texture2D(source.width, source.height, TextureFormat.RGBA32, false);
            var pixels = new Color[source.width * source.height];   // black: nothing glows
            int cell = source.width / SwatchGrid;
            void Fill(int swatch, Color colour) {
                int x0 = (swatch % SwatchColumns) * cell, y0 = source.height - (swatch / SwatchColumns + 1) * cell;   // rows run down from the top
                for (int y = y0; y < y0 + cell; y++) {
                    for (int x = x0; x < x0 + cell; x++) {
                        pixels[y * source.width + x] = colour;
                    }
                }
            }
            Fill(WindowSwatch, WindowGlow);
            foreach (int swatch in SignSwatches) {
                int cx = (swatch % SwatchColumns) * cell + cell / 2, cy = source.height - (swatch / SwatchColumns) * cell - cell / 2;
                Fill(swatch, source.GetPixel(cx, cy) * SignGlow);
            }
            glow.SetPixels(pixels);
            System.IO.File.WriteAllBytes(PaletteGlow, glow.EncodeToPNG());
            Object.DestroyImmediate(source);
            Object.DestroyImmediate(glow);
            AssetDatabase.ImportAsset(PaletteGlow);
            var importer = (TextureImporter)AssetImporter.GetAtPath(PaletteGlow);
            importer.filterMode = FilterMode.Point;   // swatches: no bleeding between cells, like Palette.png
            importer.mipmapEnabled = false;
            importer.SaveAndReimport();

            var night = AssetDatabase.LoadAssetAtPath<Material>(PaletteNight);
            if (night == null) {
                night = new Material(AssetDatabase.LoadAssetAtPath<Material>(Palette));
                AssetDatabase.CreateAsset(night, PaletteNight);
            }
            night.CopyPropertiesFromMaterial(AssetDatabase.LoadAssetAtPath<Material>(Palette));
            night.EnableKeyword("_EMISSION");
            night.SetTexture("_EmissionMap", AssetDatabase.LoadAssetAtPath<Texture2D>(PaletteGlow));
            night.SetColor("_EmissionColor", Color.white);
            night.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(night);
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
