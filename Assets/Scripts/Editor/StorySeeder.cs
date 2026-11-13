using System.Linq;
using ItRained.Core;
using ItRained.Weather;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Creates the lighting presets (Docs/art_direction.md §5), the dusk and night skies, and the seven LevelStory
    /// assets (Docs/story_plan.md, v1 numbering), then applies Story v2 on top (StoryV2Applier). Rerunning overwrites them
    /// with these starting values, keeping their GUIDs, and resets tuned cast poses: prefer StoryV2Applier alone.
    /// </summary>
    public static class StorySeeder {
        private const string LightingFolder = "Assets/Data/Lighting";
        private const string StoryFolder = "Assets/Data/Levels/Story";
        private const string PoseLibraryPath = "Assets/Data/Story/PoseLibrary.asset";
        // Each destination's sign (story_plan.md: invented names; Minh's company is the designer's him3107 studio, a game
        // studio); the family house's sign is its alley's number.
        private static readonly string[] SignTexts = {
            "him3107 studio", "CÔNG NGHỆ MÂY XANH", "CÀ PHÊ VƯỜN HOA GIẤY", "HẺM 42",
            "QUÁN NHẬU BA TÈO\nLẨU - NƯỚNG - BIA", "42", "HẺM 42",
        };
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
        // Shot 1 of every scene (story_plan.md §7): inside the set, eye height, looking out at where the bike parks.
        private static readonly Vector3 InsideCamera = new Vector3(0f, 1.5f, -3f);
        private static readonly Vector3 InsideLookAt = new Vector3(0f, 1f, 4f);
        // The coworkers in OfficeInterior (set space, build_office_interior.py): one on a chair pulled into the aisle,
        // one by the filing cabinets, both turned toward the door Minh comes through.
        private static readonly Vector3 OfficeCoworker1 = new Vector3(0.75f, -0.42f, -0.75f);   // seated: hips down to the chair (seat 0.49 m)
        private static readonly Vector3 OfficeCoworker2 = new Vector3(2.05f, 0f, 0f);
        private const float OfficeCoworker1Yaw = 150f;
        private const float OfficeCoworker2Yaw = 188f;
        private static readonly Vector3 OfficeBoss = new Vector3(1.9f, 0f, -0.8f);   // in the aisle, facing the door Minh comes in by
        private const float OfficeBossYaw = 180f;
        // v1's two story cards; StoryV2Applier replaces them (Story v2: Tuấn's tip after level 1, the offer after level 2).
        private const string JobOffer = "Điện thoại rung.\n\nTin nhắn từ CÔNG NGHỆ MÂY XANH:\n\"Chúc mừng anh Minh đã trúng tuyển.\nHẹn gặp anh thứ Hai tuần sau!\"";
        private const string TheEnd = "Một tuần mưa Sài Gòn.\nĐi làm, phỏng vấn, hẹn hò, về nhà…\n\nMưa ơi, đừng rơi.\nMà có rơi… cũng chẳng sao.";
        private static readonly Vector3 GrandmaOnStool = new Vector3(-0.35f, -0.36f, -0.55f);   // seated: hips down to the stool (seat 0.45 m)
        private static readonly Vector3 OfficeCamera = new Vector3(0.9f, 1.55f, -3.6f);   // by the door, wide across the room
        private static readonly Vector3 OfficeMinh = new Vector3(1.9f, 0f, -2.6f);        // just in from the door

        internal static Color Hex(string hex) => ColorUtility.TryParseHtmlString("#" + hex, out Color c) ? c : Color.magenta;

        [MenuItem("It Rained/Data/Seed Level Stories")]
        public static void Seed() {
            System.IO.Directory.CreateDirectory(LightingFolder);
            System.IO.Directory.CreateDirectory(StoryFolder);
            System.IO.Directory.CreateDirectory("Assets/Data/Story");
            Material clear = AssetDatabase.LoadAssetAtPath<Material>(ClearSky);
            Material dusk = Sky(DuskSky, clear, top: new Color(0.24f, 0.22f, 0.42f), bottom: new Color(0.96f, 0.62f, 0.4f), sun: 1f);
            Material night = Sky(NightSky, clear, top: new Color(0.02f, 0.03f, 0.08f), bottom: new Color(0.1f, 0.12f, 0.2f), sun: 0f);
            NightPalette();
            Poses();

            // Heading: where the sun stands, 0 = ahead of the rider (+Z), 90 = right. Ground and equator ambient follow
            // the Main scene's morning gradient, tinted per preset.
            TimeOfDay morning = Time("Morning", 25f, 225f, Hex("FFE8C8"), 1f, Hex("B8C8D8"), Hex("A8A39E"), Hex("57524D"), clear, false, Color.white);
            TimeOfDay noon = Time("Noon", 70f, 0f, Hex("FFFFFF"), 1.1f, Hex("C8D0D8"), Hex("B0ACA8"), Hex("5C5854"), clear, false, Color.white);
            TimeOfDay afternoon = Time("Afternoon", 40f, 45f, Hex("FFE0B0"), 1f, Hex("C0C0C8"), Hex("B09C88"), Hex("5A4E44"), clear, false, Color.white);
            TimeOfDay sunset = Time("Sunset", 8f, 0f, Hex("F29E5C"), 0.9f, Hex("8A7A88"), Hex("9A7060"), Hex("40343A"), dusk, true, Hex("C8A898"));
            TimeOfDay nightTime = Time("Night", 30f, 0f, Hex("FFD9A0"), 0f, Hex("283048"), Hex("2A2C38"), Hex("15161C"), night, true, Hex("2A3450"));

            // Level 1 follows story_plan.md §7 (designer, 2026-11-06); the other levels say one line each until their
            // scenes are written. Poses are PoseLibrary names (cutscene plan, task D).
            // Level 1: only on time does the boss wait at the door; every failure leaves the door empty and its lines are said
            // inside the office (designer, 2026-11-06).
            GameObject office = LoadOptional<GameObject>($"{DestinationFolder}/OfficeInterior.prefab");
            StoryActor bossInside = Actor("Boss", "Sếp Hùng", OfficeBoss, OfficeBossYaw);
            StoryActor toan = Actor("Coworker1", "Anh Toàn", OfficeCoworker1, OfficeCoworker1Yaw);
            StoryActor mai = Actor("Coworker2", "Chị Mai", OfficeCoworker2, OfficeCoworker2Yaw);
            ArrivalSceneData Inside(StoryActor[] people, string[] poses, params (int Speaker, string Text)[] lines) =>
                new ArrivalSceneData(System.Array.ConvertAll(lines, line => new SceneLine(line.Speaker, line.Text, 0f)), null, office,
                    people, cutFrom: 0, cutCamera: OfficeCamera, cutMinh: OfficeMinh, cutPoses: poses, emptyDoor: true);
            Seed(1, "OfficeEntrance", morning, new[] { Actor("Boss", "Sếp Hùng", 0f, 0f, 2f, 0f) },   // 2 m out: room for the camera behind him
                Say(new[] { "ArmsCrossedSmoking" }, (0, "Thời tiết thế này mà vẫn đến đúng giờ. Đúng là xứng đáng với mức lương 5 triệu!")),
                Inside(new[] { bossInside, toan, mai }, new[] { "Scolding", PoseLibrary.Seated, "" },
                    (0, "Mấy giờ rồi hả? Tháng này trừ lương!")),
                Inside(new[] { toan, mai }, new[] { "SeatedLaughing", "LaughingPointing" },
                    (0, "Ha ha! Minh bơi tới công ty à?"), (1, "Trời ơi, ướt như chuột lột kìa!")),
                Inside(new[] { bossInside, toan, mai }, new[] { "HandsOnHips", "SeatedLaughing", "" },
                    (0, "Hôm nay công ty mình có bão riêng à?")));
            // Levels 2-7: story_plan.md §7, "Levels 2–7" (draft approved by the designer, 2026-11-06). Every scene plays
            // at its destination; Absent hides who has given up waiting.
            Seed(2, "TechLobby", morning,
                new[] { Actor("Thao", "Chị Thảo", -0.7f, 0.3f, -0.6f, 0f), Actor("Guard", "Chú bảo vệ", -3.95f, 0.3f, -0.2f, 20f),
                        Actor("Receptionist", "Lễ tân", 0f, 0.3f, -5.45f, 0f) },
                Say(new[] { "Welcoming", "", "" }, (0, "Đúng giờ ghê! Mời anh vào, mình bắt đầu luôn nhé.")),
                Say(new[] { "", "ArmsCrossed", "" }, new[] { 0 }, (1, "Chị Thảo vừa phỏng vấn người khác rồi cậu ơi.")),
                Say(new[] { "HandsOnHips", "", "HoldingOutTowel" }, (2, "Anh lau tạm đi ạ."), (0, "…Mình dời sang tuần sau nhé.")),
                Say(new[] { "LookingUp", "HoldingOut", "" }, (1, "Trời nắng mà cậu mặc áo mưa đi phỏng vấn à?"),
                    (0, "Cẩn thận là tốt… nhưng không cần đến thế.")));
            Seed(3, "GardenCafe", sunset,
                new[] { Actor("Lan", "Lan", -0.85f, 0.06f, -3.12f, 0f), Actor("Waiter", "Phục vụ", 0.55f, 0.06f, -1.9f, -40f) },
                Say(new[] { "Waving", "" }, (0, "Anh tới rồi! Em gọi sẵn cà phê sữa đá nè.")),
                Say(new[] { "LookingAtPhone", "" }, (0, "Em đợi anh nửa tiếng rồi đó…"), (1, "Chị ấy gọi ly thứ ba rồi anh.")),
                Say(new[] { "HoldingOutTowel", "" }, (0, "Trời ơi, ướt hết rồi! Khăn giấy nè anh.")),
                Say(new[] { "CoveringFaceLaughing", "" }, (0, "Trời có mưa đâu anh… ha ha ha!")));
            Seed(4, "FamilyHouse", afternoon,
                new[] { Actor("Mum", "Mẹ", -1.3f, 0f, 0.75f, 0f), Actor("Grandma", "Bà nội", GrandmaOnStool, 15f) },
                Card(JobOffer, Say(new[] { "Waving", PoseLibrary.Seated }, (0, "Về rồi hả con! Rửa tay rồi ăn cơm, có canh chua."))),
                Say(new[] { "HandsOnHips", PoseLibrary.Seated }, (0, "Cơm nguội hết rồi con ơi!"), (1, "Thôi để bà hâm lại cho.")),
                Say(new[] { "Scolding", PoseLibrary.Seated }, (0, "Đứng đó! Nước nhỏ ướt hết nhà rồi kìa.")),
                Say(new[] { "", "SeatedLookingUp" }, (1, "Trong nhà mưa hay sao mà mặc áo mưa vậy con?")));
            Seed(5, "QuanNhau", noon,
                new[] { Actor("Tuan", "Tuấn", -0.27f, 0f, 1.25f, 0f), Actor("Friend1", "Khoa", 0.63f, 0f, 1.75f, -90f),
                        Actor("Friend2", "Vy", -0.73f, 0f, 1.75f, 90f) },
                Say(new[] { "Cheers", "Cheers", "Cheers" }, (0, "Tới rồi! Dô dô dô!")),
                Say(new[] { "Scolding", "LaughingPointing", "LaughingPointing" }, (0, "Trễ rồi, phạt ba ly!"), (1, "Ba ly, không thương lượng!")),
                Say(new[] { "Cheers", "Cheers", "Cheers" }, (2, "Ướt hết rồi thì nhậu luôn! Dô!")),
                Say(new[] { "", "PhonePhoto", "PhonePhoto" }, (1, "Đứng yên đó, để tụi tao chụp tấm hình!")));
            Seed(6, "LanHouse", sunset,
                new[] { Actor("Lan", "Lan", -0.75f, 0f, 0.65f, 0f), Actor("LanFather", "Ba Lan", -0.6f, 0.06f, -0.55f, 0f) },
                Say(new[] { "Waving", "ArmsCrossed" }, (1, "Ừm. Chở con bé cẩn thận."), (0, "Đi thôi anh!")),
                Say(new[] { "", "ArmsCrossed" }, new[] { 0 }, (1, "Sáu giờ là sáu giờ. Con bé vào nhà rồi.")),
                Say(new[] { "", "HoldingOutTowel" }, (1, "Lau đi. Đừng để con bé ướt.")),
                Say(new[] { "", "HoldingOut" }, (1, "Áo đó cũ rồi, lấy cái của bác mà mặc.")));
            Seed(7, "FamilyHouseNight", nightTime,
                new[] { Actor("Dad", "Bố", -2.2f, 0f, 0.8f, 0f), Actor("Brother", "Bi", -1.2f, 0f, 0.9f, 0f),
                        Actor("Grandma", "Bà nội", GrandmaOnStool, 15f), Actor("Mum", "Mẹ", -0.95f, 0.15f, -5.37f, 0f),
                        Actor("Dog", "Lu", -0.4f, 0f, 1.2f, 0f),
                        Rider("Lan", "Lan", -0.5f, 0f, 2.4f, 0f) },   // rides pillion, then stands by the family (story_plan.md §6.4)
                Card(TheEnd, Say(new[] { "Clapping", "Clapping", PoseLibrary.Seated, "Clapping", "", "" }, (0, "Về rồi! Cả nhà vỗ tay nào!"), (5, "Con chào hai bác ạ."))),
                Say(new[] { "HandsOnHips", "", PoseLibrary.Seated, "", "", "" }, (3, "Cả nhà ăn xong hết rồi…"), (1, "Em ăn luôn phần anh rồi!")),
                Say(new[] { "HoldingOutTowel", "", PoseLibrary.Seated, "HoldingOutTowel", "", "" }, (3, "Lấy khăn! Lấy khăn mau lên!")),
                Say(new[] { "", "PhonePhoto", PoseLibrary.Seated, "", "", "" }, (1, "Anh hai ơi, cho em chụp hình với!")));
            StoryV2Applier.Apply();   // v1's casts and poses above, then Story v2's levels, lights and lines (2026-11-13)
            AssetDatabase.SaveAssets();
            Debug.Log("Level stories seeded");
        }

        // Yaw 0 faces the street: the characters face +Z at rest, like the set's facade.
        private static StoryActor Actor(string prefab, string name, float x, float y, float z, float yaw) =>
            Actor(prefab, name, new Vector3(x, y, z), yaw);

        private static StoryActor Actor(string prefab, string name, Vector3 position, float yaw) =>
            new StoryActor(Load<GameObject>($"{CharacterFolder}/{prefab}.prefab"), name, position, yaw);

        private static ArrivalSceneData Say(string[] poses, params (int Speaker, string Text)[] lines) => Say(poses, null, lines);

        private static ArrivalSceneData Say(string[] poses, int[] absent, params (int Speaker, string Text)[] lines) =>
            new ArrivalSceneData(System.Array.ConvertAll(lines, line => new SceneLine(line.Speaker, line.Text, 0f)), poses, absent: absent);

        private static ArrivalSceneData Card(string card, ArrivalSceneData scene) {
            scene.ConfigureCard(card);
            return scene;
        }

        private static StoryActor Rider(string prefab, string name, float x, float y, float z, float yaw) =>
            new StoryActor(Load<GameObject>($"{CharacterFolder}/{prefab}.prefab"), name, new Vector3(x, y, z), yaw, ridesWithMinh: true);

        private static void Seed(int number, string destination, TimeOfDay time, StoryActor[] cast,
            ArrivalSceneData victory, ArrivalSceneData late, ArrivalSceneData soaked, ArrivalSceneData embarrassed) {
            LevelStory story = LoadOrCreate<LevelStory>($"{StoryFolder}/Level{number:00}Story.asset");
            story.Configure(Load<GameObject>($"{DestinationFolder}/{destination}.prefab"), cast, time, victory, late, soaked, embarrassed);
            story.ConfigureCamera(InsideCamera, InsideLookAt);
            story.ConfigureSign(SignTexts[number - 1]);
            EditorUtility.SetDirty(story);
            var level = Load<LevelConfig>($"{LevelFolder}/Level{number:00}.asset");
            var serialized = new SerializedObject(level);
            serialized.FindProperty("_story").objectReferenceValue = story;
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        internal static TimeOfDay Time(string name, float elevation, float heading, Color sun, float intensity,
            Color sky, Color equator, Color ground, Material skybox, bool lamps, Color tint) {
            TimeOfDay time = LoadOrCreate<TimeOfDay>($"{LightingFolder}/{name}.asset");
            time.Configure(elevation, heading, sun, intensity, sky, equator, ground, skybox, lamps, tint);
            EditorUtility.SetDirty(time);
            return time;
        }

        // The arrival scenes' poses (cutscene plan, task D), for the 11-part rig: X - swings a limb forward, Z +- swings an
        // arm out (- left, + right). Starting values, tuned by eye on renders; edit Data/Story/PoseLibrary.asset after.
        private static void Poses() {
            JointAngle J(string joint, float x, float y = 0f, float z = 0f) => new JointAngle(joint, new Vector3(x, y, z));
            PoseLoop Loop(float period, params JointAngle[] angles) => new PoseLoop(angles, period);
            JointAngle[] seatedLegs = { J("ThighL", -85f), J("ThighR", -85f), J("ShinL", 85f), J("ShinR", 85f) };
            JointAngle[] armsCrossed = { J("UpperArmL", -15f, 0f, -8f), J("UpperArmR", -15f, 0f, 8f), J("ForearmL", -100f, 70f), J("ForearmR", -100f, -70f) };
            var cigarette = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Props/Cigarette.prefab");
            GameObject Prop(string name) => AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Props/{name}.prefab");   // null until built
            var poses = new[] {
                new CharacterPose(PoseLibrary.Seated, seatedLegs.Concat(new[] {
                    J("UpperArmL", -55f), J("UpperArmR", -55f), J("ForearmL", -25f), J("ForearmR", -25f) }).ToArray(), new PoseLoop[0]),
                new CharacterPose("ArmsCrossedSmoking", armsCrossed, new[] {
                        Loop(4f, J("UpperArmR", -40f, -25f, 10f), J("ForearmR", -140f, -30f)),   // the cigarette to his mouth
                        Loop(0.5f, J("ShinR", -10f)) },                                          // the tapping foot
                    cigarette, "ForearmR", new Vector3(0f, -0.27f, 0.03f), Vector3.zero),
                new CharacterPose("Scolding", new[] { J("UpperArmR", -80f), J("ForearmR", -10f), J("UpperArmL", 0f, 0f, -10f), J("Head", 5f) },
                    new[] { Loop(0.5f, J("UpperArmR", -70f)) }),                                 // the wagging finger
                new CharacterPose("HandsOnHips", new[] { J("UpperArmL", 0f, 0f, -35f), J("UpperArmR", 0f, 0f, 35f),
                    J("ForearmL", -30f, 0f, 70f), J("ForearmR", -30f, 0f, -70f) }, new PoseLoop[0]),
                // legs and arms swing opposite each other, there and back once per stride pair
                new CharacterPose(PoseLibrary.Walking, new[] { J("ThighL", 22f), J("ThighR", -22f), J("ShinL", 5f), J("ShinR", 20f),
                        J("UpperArmL", -18f), J("UpperArmR", 18f), J("ForearmL", -15f), J("ForearmR", -15f) },
                    new[] { Loop(0.9f, J("ThighL", -22f), J("ThighR", 22f), J("ShinL", 20f), J("ShinR", 5f),
                        J("UpperArmL", 18f), J("UpperArmR", -18f)) }),
                new CharacterPose("LookingUp", new[] { J("Head", -35f), J("Torso", -5f) }, new PoseLoop[0]),
                new CharacterPose("SeatedLookingUp", seatedLegs.Concat(new[] { J("Head", -35f) }).ToArray(), new PoseLoop[0]),
                new CharacterPose("ArmsCrossed", armsCrossed, new PoseLoop[0]),
                new CharacterPose("Welcoming", new[] { J("UpperArmR", -50f, 0f, 25f), J("ForearmR", -30f) }, new PoseLoop[0]),
                new CharacterPose("Waving", new[] { J("UpperArmR", 0f, 0f, 140f), J("ForearmR", 0f, 0f, 20f) },
                    new[] { Loop(0.6f, J("ForearmR", 0f, 0f, -20f)) }),
                new CharacterPose("HoldingOut", new[] { J("UpperArmL", -70f, 0f, -5f), J("UpperArmR", -70f, 0f, 5f), J("ForearmL", -15f), J("ForearmR", -15f) },
                    new PoseLoop[0]),
                new CharacterPose("HoldingOutTowel", new[] { J("UpperArmL", -70f, 0f, -5f), J("UpperArmR", -70f, 0f, 5f), J("ForearmL", -15f), J("ForearmR", -15f) },
                    new PoseLoop[0], Prop("Towel"), "ForearmR", new Vector3(0f, -0.27f, 0.03f), Vector3.zero),
                new CharacterPose("LookingAtPhone", new[] { J("Head", 20f), J("UpperArmR", -20f, 0f, 5f), J("ForearmR", -95f, -20f) }, new PoseLoop[0],
                    Prop("Phone"), "ForearmR", new Vector3(0f, -0.27f, 0.03f), Vector3.zero),
                new CharacterPose("CoveringFaceLaughing", new[] { J("Head", -10f), J("UpperArmL", -30f, 0f, -5f), J("UpperArmR", -30f, 0f, 5f),
                        J("ForearmL", -130f, 40f), J("ForearmR", -130f, -40f) }, new[] { Loop(0.4f, J("Torso", -8f)) }),
                new CharacterPose("Cheers", new[] { J("UpperArmR", -140f, 0f, 10f), J("ForearmR", -20f) }, new[] { Loop(0.6f, J("UpperArmR", -150f, 0f, 10f)) },
                    Prop("BeerGlass"), "ForearmR", new Vector3(0f, -0.27f, 0.03f), Vector3.zero),
                new CharacterPose("PhonePhoto", new[] { J("UpperArmL", -75f, 0f, -15f), J("UpperArmR", -75f, 0f, 15f), J("ForearmL", -40f, 30f), J("ForearmR", -40f, -30f) },
                    new PoseLoop[0], Prop("Phone"), "ForearmR", new Vector3(0f, -0.27f, 0.03f), Vector3.zero),
                new CharacterPose("Clapping", new[] { J("UpperArmL", -55f, 0f, -5f), J("UpperArmR", -55f, 0f, 5f), J("ForearmL", -50f, 40f), J("ForearmR", -50f, -40f) },
                    new[] { Loop(0.35f, J("ForearmL", -50f, 20f), J("ForearmR", -50f, -20f)) }),
                new CharacterPose("SeatedLaughing", seatedLegs.Concat(new[] { J("Head", -20f), J("UpperArmR", -80f) }).ToArray(),
                    new[] { Loop(0.4f, J("Torso", -12f)) }),
                new CharacterPose("LaughingPointing", new[] { J("Head", -15f), J("UpperArmR", -85f), J("UpperArmL", -20f), J("ForearmL", -90f, 50f) },
                    new[] { Loop(0.4f, J("Torso", -10f)) }),
            };
            PoseLibrary library = LoadOrCreate<PoseLibrary>(PoseLibraryPath);
            library.Configure(poses);
            EditorUtility.SetDirty(library);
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
            // URP keeps _EMISSION only while the GI flags say emissive (BaseShaderGUI.SetMaterialKeywords); None lost it.
            night.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            EditorUtility.SetDirty(night);
        }

        internal static Material Sky(string path, Material from, Color top, Color bottom, float sun) {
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

        private static T LoadOptional<T>(string path) where T : Object => AssetDatabase.LoadAssetAtPath<T>(path);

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
