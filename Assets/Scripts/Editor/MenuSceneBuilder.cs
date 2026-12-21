using ItRained.Core;
using ItRained.Player;
using ItRained.UI;
using ItRained.Weather;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ItRained.EditorTools {
    /// <summary>
    /// Builds Assets/Scenes/Menu.unity: the menu's own street (StreetSegmentBuilder.BuildMenuStreet) framed like the menu reference under Main's sky and
    /// light, and a uGUI menu (title, level select, bike select, settings, the input choice, the keyboard card, camera setup) scaled from 1920 × 1080, keyboard and gamepad
    /// navigable. Re-run it after layout changes; it recreates the scene and keeps the data assets.
    /// </summary>
    public static class MenuSceneBuilder {
        private const string ScenePath = "Assets/Scenes/Menu.unity";
        private const string MainPath = "Assets/Scenes/Main.unity";
        internal const string FunRacePath = "Assets/Data/Levels/FunRace.asset";   // SpeedAndFunRaceWiring creates it
        private const string TextPath = "Assets/Data/Text/MenuText.asset";
        private const string BikesPath = "Assets/Data/Bikes/BikeCatalog.asset";
        private const string FontPath = "Assets/Fonts/BeVietnamPro-Bold SDF.asset";
        private const string CubPath = "Assets/Art/Models/Traffic/TrafficCubParked.fbx";   // build_traffic_bikes.py
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";
        private const string BikePath = "Assets/Prefabs/Player/Bike.prefab";
        private const string LightPath = "Assets/Data/Lighting/Menu.asset";
        private const string SkyPath = "Assets/Art/Materials/SkyMenu.mat";
        private const string StormCloudPath = "Assets/Art/Materials/CloudStorm.mat";
        private const string WeatherLookPath = "Assets/Data/Weather/WeatherLook.asset";
        private const float CubScale = 1.84f;

        internal static readonly Color Navy = new Color(0.118f, 0.165f, 0.267f, 0.9f);       // palette 28
        internal static readonly Color Panel = new Color(0.06f, 0.08f, 0.13f, 0.72f);
        internal static readonly Color Focus = new Color(0.878f, 0.478f, 0.184f, 1f);        // palette 13, tarp orange
        internal static readonly Color Cream = new Color(0.91f, 0.863f, 0.769f, 1f);         // palette 0
        internal static readonly Color Yellow = new Color(0.961f, 0.773f, 0.094f, 1f);       // palette 30
        // The reference menu (designer, 2026-11-22).
        private static readonly Color TitleNavy = new Color32(0x1B, 0x26, 0x42, 0xFF);
        private static readonly Color ButtonNavy = new Color32(0x2B, 0x3A, 0x5E, 0xFF);
        private static readonly Color TitleCream = new Color32(0xF6, 0xEE, 0xDE, 0xFF);
        private static readonly Color DropBlue = new Color32(0x3B, 0x8E, 0xDB, 0xFF);

        private static TMP_FontAsset _font;
        private static Sprite _sprite;

        [MenuItem("It Rained/UI/Build Menu Scene")]
        public static void Build() {
            for (int i = 0; i < SceneManager.sceneCount; i++) {
                if (SceneManager.GetSceneAt(i).isDirty) {   // switching scenes below would silently drop unsaved edits
                    Debug.LogError($"Save {SceneManager.GetSceneAt(i).name} before building the menu scene.");
                    return;
                }
            }
            _font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            _sprite = AssetDatabase.GetBuiltinExtraResource<Sprite>("UI/Skin/UISprite.psd");

            // Main's ambient mode, sun shadows and post-processing, read before the new scene replaces it in the editor.
            Scene main = EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);
            AmbientMode ambientMode = RenderSettings.ambientMode;
            // the sun, not any light: Main also holds lamps and headlights far brighter than a directional light
            Light mainSun = System.Array.Find(Object.FindObjectsByType<Light>(FindObjectsSortMode.None), l => l.type == LightType.Directional);
            var shadows = (type: mainSun.shadows, strength: mainSun.shadowStrength);
            VolumeProfile post = Object.FindAnyObjectByType<Volume>().sharedProfile;
            string[] levelPaths = System.Array.ConvertAll(LevelsIn(main), AssetDatabase.GetAssetPath);

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            // Loaded only now: switching scenes unloads assets, which left stale (null) references behind.
            LevelConfig[] levels = System.Array.ConvertAll(levelPaths, AssetDatabase.LoadAssetAtPath<LevelConfig>);
            MenuText text = LoadOrCreate<MenuText>(TextPath);
            BikeCatalog bikes = Bikes();
            _font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            // The menu reference's light (Data/Lighting/Menu.asset): a low golden sun down the street, a warm haze.
            TimeOfDay light = MenuLight();
            var weather = AssetDatabase.LoadAssetAtPath<WeatherLook>(WeatherLookPath);
            RenderSettings.skybox = light.Sky;
            RenderSettings.ambientMode = ambientMode;
            RenderSettings.ambientSkyColor = light.AmbientSky;
            RenderSettings.ambientEquatorColor = light.AmbientEquator;
            RenderSettings.ambientGroundColor = light.AmbientGround;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogDensity = weather.Fog.Min;
            RenderSettings.fogColor = weather.ClearFogColor * light.SkyTint;   // as the levels tint it (WeatherGreybox)

            var sun = new GameObject("Directional Light").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.transform.rotation = light.SunRotation;
            sun.color = light.SunColor;
            sun.intensity = light.SunIntensity;
            sun.shadows = shadows.type;
            sun.shadowStrength = shadows.strength;
            var volume = new GameObject("PostProcessing").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = post;

            Backdrop(weather);
            MainMenu menu = Canvas(text, bikes, levels);
            EventSystemFor(menu);

            EditorSceneManager.SaveScene(scene, ScenePath);
            AddToBuildFirst();
            AssetDatabase.SaveAssets();
            EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);   // back where the designer was working
        }

        private static LevelConfig[] LevelsIn(Scene main) {
            var game = Object.FindAnyObjectByType<GameManager>();
            var levels = new SerializedObject(game).FindProperty("_levels");
            var result = new LevelConfig[levels.arraySize];
            for (int i = 0; i < result.Length; i++) {
                result[i] = (LevelConfig)levels.GetArrayElementAtIndex(i).objectReferenceValue;
            }
            return result;
        }

        private static BikeCatalog Bikes() {
            BikeCatalog catalog = LoadOrCreate<BikeCatalog>(BikesPath);
            var so = new SerializedObject(catalog);
            SerializedProperty list = so.FindProperty("_bikes");
            // Adds each bike the catalog lacks, so a catalog seeded before the Wave and the Vision gets them too.
            // Body swatches: the cockpit's (build_player_bike.py) and the traffic look's (build_traffic_bikes.py).
            (string id, string name, string prefab, int cockpit, int standIn)[] bikes = {
                ("Dream", "Honda Dream", "Assets/Prefabs/Player/CockpitDream.prefab", 64, 15),
                ("Cub", "Honda Cub", "Assets/Prefabs/Player/CockpitCub.prefab", 66, 48),
                ("Wave", "Honda Wave", "Assets/Prefabs/Player/CockpitWave.prefab", 68, 14),
                ("Vision", "Honda Vision", "Assets/Prefabs/Player/CockpitVision.prefab", 62, 14),
            };
            foreach (var bike in bikes) {
                bool present = false;
                for (int i = 0; i < list.arraySize; i++) {
                    present |= list.GetArrayElementAtIndex(i).FindPropertyRelative("Id").stringValue == bike.id;
                }
                var cockpit = AssetDatabase.LoadAssetAtPath<Cockpit>(bike.prefab);
                if (present || cockpit == null) {   // no prefab yet: run It Rained/Art/Build Bike Cockpits first
                    continue;
                }
                list.arraySize++;
                SerializedProperty entry = list.GetArrayElementAtIndex(list.arraySize - 1);
                entry.FindPropertyRelative("Id").stringValue = bike.id;
                entry.FindPropertyRelative("Name").stringValue = bike.name;
                entry.FindPropertyRelative("Cockpit").objectReferenceValue = cockpit;
                entry.FindPropertyRelative("CockpitBody").intValue = bike.cockpit;
                entry.FindPropertyRelative("StandInBody").intValue = bike.standIn;
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            SerializedProperty colours = so.FindProperty("_colours");
            if (colours.arraySize == 0) {   // palette swatches (Docs/art_direction.md §4); names are drafts
                (string name, int swatch, string hex)[] paints = {
                    ("Màu gốc", -1, "#5A5F66"), ("Đỏ", 8, "#D1392B"), ("Xanh dương", 10, "#2F6DB5"), ("Xanh biển", 12, "#3A7CA5"),
                    ("Xanh lá", 11, "#2E9E5B"), ("Xanh than", 28, "#1E2A44"), ("Đen", 23, "#1C1C1E"), ("Kem", 0, "#E8DCC4"),
                    ("Vàng", 9, "#F2C230"), ("Nâu", 15, "#7A5233"),
                };
                colours.arraySize = paints.Length;
                for (int i = 0; i < paints.Length; i++) {
                    SerializedProperty paint = colours.GetArrayElementAtIndex(i);
                    paint.FindPropertyRelative("Name").stringValue = paints[i].name;
                    paint.FindPropertyRelative("Swatch").intValue = paints[i].swatch;
                    ColorUtility.TryParseHtmlString(paints[i].hex, out Color shown);
                    paint.FindPropertyRelative("Shown").colorValue = shown;
                }
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            return catalog;
        }

        /// <summary>The menu's light, made once from the menu reference; afterwards the asset is the designer's to tune.</summary>
        private static TimeOfDay MenuLight() {
            var light = AssetDatabase.LoadAssetAtPath<TimeOfDay>(LightPath);
            if (light != null) {
                return light;
            }
            var sky = AssetDatabase.LoadAssetAtPath<Material>(SkyPath);
            if (sky == null) {   // the dusk sky's gradient shader, recoloured: pale cream overhead, peach at the horizon
                sky = new Material(AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Materials/SkyDusk.mat"));
                sky.SetColor("_SkyGradientTop", new Color32(0xCD, 0xCB, 0xB8, 0xFF));
                sky.SetColor("_SkyGradientBottom", new Color32(0xEA, 0xCB, 0x94, 0xFF));
                sky.SetFloat("_SkyGradientExponent", 2f);
                AssetDatabase.CreateAsset(sky, SkyPath);
            }
            // The sun low (24°) down the street and over the far row (208°): it lights the shop fronts and the parked Cub,
            // and the far row's shadows reach across the road, leaving the lane by the curb in the sun as in the reference. The tint
            // turns the levels' fog colour into the reference's tan haze.
            light = ScriptableObject.CreateInstance<TimeOfDay>();
            light.Configure(24f, 208f, new Color32(0xFF, 0xD6, 0xA4, 0xFF), 1.6f, new Color32(0xAB, 0xA9, 0x9E, 0xFF),
                new Color32(0xA0, 0x84, 0x70, 0xFF), new Color32(0x4E, 0x40, 0x34, 0xFF), sky, false, new Color(0.88f, 0.7f, 0.52f));
            AssetDatabase.CreateAsset(light, LightPath);
            return light;
        }

        private static void Backdrop(WeatherLook weather) {
            var street = new GameObject("Street").transform;
            string[] segments = { "MenuStreetA", "MenuStreetB", "MenuStreetA", "MenuStreetB", "MenuStreetA", "MenuStreetB" };
            // The power poles and wires stand only in the menu's street, as in the menu reference (the ride has none).
            var poles = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Environment/StreetPoles.prefab");
            for (int i = 0; i < segments.Length; i++) {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Environment/{segments[i]}.prefab");
                var segment = (GameObject)PrefabUtility.InstantiatePrefab(prefab, street);
                segment.transform.position = new Vector3(0f, 0f, i * 50f);
                // The houses have no backs, and the low sun stands behind the far row: two-sided, they still throw
                // their long shadows across the road.
                foreach (MeshRenderer renderer in segment.GetComponentsInChildren<MeshRenderer>()) {
                    if (renderer.shadowCastingMode == ShadowCastingMode.On) {
                        renderer.shadowCastingMode = ShadowCastingMode.TwoSided;
                    }
                }
                ((GameObject)PrefabUtility.InstantiatePrefab(poles, street)).transform.position = segment.transform.position;
            }
            // The menu reference's still shot (reference_menu.jpg, fitted on its kerb, vanishing point and poles, 2026-11-22):
            // from the outer lane 1.28 m up, 9 m short of a pole, looking back down the street turned 41° toward the shops,
            // level and 67° tall with the lens shifted up so the horizon sits low (row 408 of 572).
            float pole = 100f;   // StreetSegmentBuilder.PoleZ's first, in the third segment (MenuStreetA: nothing behind the Cub)
            var camera = new GameObject("Main Camera") { tag = "MainCamera" };
            Camera cam = camera.AddComponent<Camera>();
            cam.usePhysicalProperties = true;
            cam.gateFit = Camera.GateFitMode.Vertical;   // wider screens see more street sideways, never less height
            cam.fieldOfView = 67f;
            cam.lensShift = new Vector2(0f, 0.2135f);
            cam.farClipPlane = 400f;
            camera.AddComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>().renderPostProcessing = true;
            camera.AddComponent<AudioListener>();
            camera.transform.SetPositionAndRotation(new Vector3(1.79f, 1.28f, pole + 8.97f), Quaternion.Euler(0f, 139f, 0f));
            // The reference's parked Cub, on the sidewalk facing the camera; drawn 1.84 times real size against the street.
            var cub = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(CubPath), street);
            cub.transform.SetPositionAndRotation(new Vector3(5.92f, 0.15f, pole + 4.99f), Quaternion.Euler(0f, -4.9f, 0f));
            cub.transform.localScale = Vector3.one * CubScale;
            cub.GetComponentInChildren<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
            StormClouds(cam, weather);
            // The street's far end, closed by big blocks fading into the haze as in the reference: far houses scaled up,
            // fronts to the camera, 40 m past the first segment's start.
            var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
            (string house, float x)[] blocks = { ("FarHouseB", -16.9f), ("FarHouseE", -5.85f), ("FarHouseD", 5.85f), ("FarHouseG", 16.9f) };
            foreach (var block in blocks) {
                var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/Models/Houses/{block.house}.fbx"), street);
                go.transform.SetPositionAndRotation(new Vector3(block.x, 0f, -40f), Quaternion.identity);
                go.transform.localScale = Vector3.one * 2.9f;
                foreach (MeshRenderer renderer in go.GetComponentsInChildren<MeshRenderer>()) {
                    renderer.sharedMaterial = palette;
                }
            }
            // Rain as the rider sees it: the bike's own rain (Bike.prefab) under the camera, at the levels' "rain" rate.
            Transform source = AssetDatabase.LoadAssetAtPath<GameObject>(BikePath).GetComponentsInChildren<ParticleSystem>(true)
                .First(p => p.name == "Rain").transform;
            var rain = Object.Instantiate(source.gameObject, street);
            rain.name = "Rain";
            rain.transform.SetPositionAndRotation(new Vector3(camera.transform.position.x, 0f, camera.transform.position.z), camera.transform.rotation);
            ParticleSystem.EmissionModule emission = rain.GetComponent<ParticleSystem>().emission;
            emission.rateOverTime = weather.RainPerSecond(WeatherLevel.Rain);
        }

        /// <summary>
        /// The reference's storm clouds, massed over the far end of the street in the upper right: each where the shot
        /// shows it (a point on the 1024 × 572 reference), its distance and width in metres, and which storm mesh.
        /// </summary>
        private static void StormClouds(Camera cam, WeatherLook weather) {
            (float u, float v, float distance, float width, string mesh, float yaw)[] clouds = {
                (790f, 30f, 140f, 70f, "Cloud05", 20f), (950f, 50f, 150f, 80f, "Cloud06", 140f), (870f, 150f, 170f, 75f, "Cloud05", 250f),
                (750f, 170f, 180f, 55f, "Cloud06", 70f), (1020f, 160f, 160f, 60f, "Cloud05", 310f),
            };
            var material = AssetDatabase.LoadAssetAtPath<Material>(StormCloudPath);
            if (material == null) {   // the levels' cloud material in the look's darkest cloud colour, made once
                material = new Material(AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Materials/Cloud.mat"));
                material.SetColor("_BaseColor", weather.Evaluate(1f, WeatherLevel.Downpour).CloudColor);
                AssetDatabase.CreateAsset(material, StormCloudPath);
            }
            var root = new GameObject("Clouds").transform;
            cam.aspect = 1024f / 572f;   // the reference's frame, for the rays below
            foreach (var cloud in clouds) {
                var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"Assets/Art/Models/Sky/{cloud.mesh}.fbx");
                var go = new GameObject(cloud.mesh, typeof(MeshFilter), typeof(MeshRenderer));
                go.transform.SetParent(root, false);
                go.GetComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = go.GetComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                Ray ray = cam.ViewportPointToRay(new Vector3(cloud.u / 1024f, 1f - cloud.v / 572f, 0f));
                go.transform.SetPositionAndRotation(ray.GetPoint(cloud.distance), Quaternion.Euler(0f, cloud.yaw, 0f));
                go.transform.localScale = Vector3.one * (cloud.width / mesh.bounds.size.x);
            }
            cam.ResetAspect();
        }

        private static MainMenu Canvas(MenuText text, BikeCatalog bikes, LevelConfig[] levels) {
            var canvasGo = new GameObject("Menu", typeof(RectTransform), typeof(Canvas), typeof(UnityEngine.UI.CanvasScaler),
                typeof(UnityEngine.UI.GraphicRaycaster));
            canvasGo.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGo.GetComponent<UnityEngine.UI.CanvasScaler>();
            scaler.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;
            RectTransform root = (RectTransform)canvasGo.transform;
            MainMenu menu = canvasGo.AddComponent<MainMenu>();

            // Title, as in the reference menu (designer, 2026-11-22): an opaque navy panel down the left, the title in cream
            // with a blue drop after it, four pill buttons (the selected one yellow and glowing), a speaker bottom right.
            Sprite rounded = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Art/UI/Rounded.png");   // HudBuilder's
            Sprite glow = HudBuilder.Icon("Glow", Glow, 56);
            RectTransform title = Screen(root, "TitleScreen");
            RectTransform side = Box(title, "Panel", TitleNavy, new Vector2(0f, 0f), new Vector2(0.366f, 1f));
            var column = Column(side, 32f, new RectOffset(110, 110, 120, 110));
            column.GetComponent<UnityEngine.UI.VerticalLayoutGroup>().childAlignment = TextAnchor.UpperCenter;
            TMP_Text gameTitle = Label(column, "GameTitle", text.GameTitle, 84f, TitleCream, 220f);
            gameTitle.alignment = TextAlignmentOptions.Center;
            gameTitle.enableAutoSizing = true;   // two lines, as large as fit
            gameTitle.fontSizeMin = 56f;
            gameTitle.fontSizeMax = 84f;
            var drop = new GameObject("Drop", typeof(RectTransform), typeof(UnityEngine.UI.Image)).GetComponent<UnityEngine.UI.Image>();
            drop.transform.SetParent(gameTitle.transform, false);
            drop.sprite = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Art/UI/Drop.png");
            drop.color = DropBlue;
            drop.raycastTarget = false;
            drop.rectTransform.sizeDelta = new Vector2(40f, 40f);
            Spacer(column, 30f);
            UnityEngine.UI.Button play = TitleButton(column, "PlayButton", rounded, glow);
            UnityEngine.UI.Button levelsButton = TitleButton(column, "LevelsButton", rounded, glow);
            UnityEngine.UI.Button bikeButton = TitleButton(column, "BikeButton", rounded, glow);
            UnityEngine.UI.Button settingsButton = TitleButton(column, "SettingsButton", rounded, glow);
            Sprite soundOn = HudBuilder.Icon("SoundOn", p => Speaker(p, muted: false));
            Sprite soundOff = HudBuilder.Icon("SoundOff", p => Speaker(p, muted: true));
            UnityEngine.UI.Button mute = Button(title, "MuteButton", 92f, 30f);
            Object.DestroyImmediate(mute.GetComponentInChildren<TMP_Text>().gameObject);
            var muteRt = (RectTransform)mute.transform;
            muteRt.anchorMin = muteRt.anchorMax = muteRt.pivot = new Vector2(1f, 0f);
            muteRt.anchoredPosition = new Vector2(-36f, 36f);
            muteRt.sizeDelta = new Vector2(92f, 92f);
            // The children's race: a pill of its own beside the mute button, so the title column keeps its four.
            UnityEngine.UI.Button funRaceButton = TitleButton(title, "FunRaceButton", rounded, glow);
            var funRaceRt = (RectTransform)funRaceButton.transform;
            funRaceRt.anchorMin = funRaceRt.anchorMax = funRaceRt.pivot = new Vector2(1f, 0f);
            funRaceRt.anchoredPosition = new Vector2(-36f - 92f - 30f, 36f);
            funRaceRt.sizeDelta = new Vector2(360f, 92f);
            var muteImage = mute.GetComponent<UnityEngine.UI.Image>();
            muteImage.sprite = rounded;
            muteImage.pixelsPerUnitMultiplier = 2f;
            UnityEngine.UI.ColorBlock muteColors = mute.colors;
            muteColors.normalColor = TitleNavy;
            muteColors.highlightedColor = muteColors.selectedColor = ButtonNavy;
            muteColors.pressedColor = ButtonNavy * 0.85f;
            mute.colors = muteColors;
            var muteIcon = new GameObject("Icon", typeof(RectTransform), typeof(UnityEngine.UI.Image)).GetComponent<UnityEngine.UI.Image>();
            muteIcon.transform.SetParent(mute.transform, false);
            muteIcon.sprite = soundOn;
            muteIcon.raycastTarget = false;
            muteIcon.rectTransform.sizeDelta = new Vector2(54f, 54f);

            // Levels: a 4 + 3 grid of cards over a full-screen dim panel.
            RectTransform levelScreen = Screen(root, "LevelScreen");
            Box(levelScreen, "Dim", Panel, Vector2.zero, Vector2.one);
            RectTransform levelColumn = (RectTransform)Column(Stretch(levelScreen, "Content", new Vector2(0.08f, 0.08f), new Vector2(0.92f, 0.92f)),
                30f, new RectOffset(0, 0, 0, 0)).transform;
            Label(levelColumn, "Heading", text.Levels, 64f, Yellow, 90f);
            var gridGo = new GameObject("Grid", typeof(RectTransform), typeof(UnityEngine.UI.GridLayoutGroup), typeof(UnityEngine.UI.LayoutElement));
            gridGo.transform.SetParent(levelColumn, false);
            var grid = gridGo.GetComponent<UnityEngine.UI.GridLayoutGroup>();
            grid.cellSize = new Vector2(360f, 230f);
            grid.spacing = new Vector2(28f, 28f);
            grid.constraint = UnityEngine.UI.GridLayoutGroup.Constraint.FixedColumnCount;
            grid.constraintCount = 4;
            grid.childAlignment = TextAnchor.UpperCenter;
            gridGo.GetComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 500f;
            var cards = new LevelCard[7];
            for (int i = 0; i < cards.Length; i++) {
                cards[i] = Card(gridGo.transform, i + 1);
            }
            UnityEngine.UI.Button levelBack = Button(levelColumn, "BackButton", 80f, 36f, 420f);

            // Bike: one wide button per bike, with the look-only hint.
            RectTransform bikeScreen = Screen(root, "BikeScreen");
            Box(bikeScreen, "Dim", Panel, Vector2.zero, Vector2.one);
            var bikeColumn = Column(Stretch(bikeScreen, "Content", new Vector2(0.3f, 0.2f), new Vector2(0.7f, 0.85f)), 26f, new RectOffset(0, 0, 0, 0));
            Label(bikeColumn, "Heading", text.Bike, 64f, Yellow, 90f);
            TMP_Text bikeHint = Label(bikeColumn, "Hint", text.BikeHint, 30f, Cream, 60f);
            var bikeButtons = new UnityEngine.UI.Button[4];
            for (int i = 0; i < bikeButtons.Length; i++) {
                bikeButtons[i] = Button(bikeColumn, $"Bike{i}", 84f, 40f);
            }
            UnityEngine.UI.Button colourChoice = Button(bikeColumn, "ColourButton", 84f, 40f);
            UnityEngine.UI.Button bikeBack = Button(bikeColumn, "BackButton", 80f, 36f);

            // Settings: volume slider and the low-quality toggle.
            RectTransform settingsScreen = Screen(root, "SettingsScreen");
            Box(settingsScreen, "Dim", Panel, Vector2.zero, Vector2.one);
            var settingsColumn = Column(Stretch(settingsScreen, "Content", new Vector2(0.3f, 0.15f), new Vector2(0.7f, 0.88f)), 26f, new RectOffset(0, 0, 0, 0));
            Label(settingsColumn, "Heading", text.Settings, 64f, Yellow, 90f);
            TMP_Text volumeLabel = Label(settingsColumn, "VolumeLabel", text.Volume, 36f, Cream, 50f);
            UnityEngine.UI.Slider volume = Slider(settingsColumn);
            (UnityEngine.UI.Toggle lowQuality, TMP_Text lowQualityLabel) = Toggle(settingsColumn, text.LowQuality);
            UnityEngine.UI.Button inputSetting = Button(settingsColumn, "InputButton", 72f, 34f);
            UnityEngine.UI.Button replayGuide = Button(settingsColumn, "ReplayGuideButton", 72f, 34f);
            UnityEngine.UI.Button settingsBack = Button(settingsColumn, "BackButton", 80f, 36f);

            // Input choice (camera-control plan §12): keyboard or camera, asked on the first Play, changed in the settings.
            RectTransform inputScreen = Screen(root, "InputScreen");
            Box(inputScreen, "Dim", Panel, Vector2.zero, Vector2.one);
            var inputColumn = Column(Stretch(inputScreen, "Content", new Vector2(0.3f, 0.2f), new Vector2(0.7f, 0.85f)), 26f, new RectOffset(0, 0, 0, 0));
            TMP_Text inputHeading = Label(inputColumn, "Heading", text.InputHeading, 64f, Yellow, 90f);
            UnityEngine.UI.Button keyboardChoice = Button(inputColumn, "KeyboardButton", 96f, 44f);
            UnityEngine.UI.Button cameraChoice = Button(inputColumn, "CameraButton", 96f, 44f);
            TMP_Text inputHint = Label(inputColumn, "Hint", text.InputHint, 30f, Cream, 100f);
            UnityEngine.UI.Button inputBack = Button(inputColumn, "BackButton", 80f, 36f);

            // The keyboard's controls card, shown before the first keyboard ride.
            RectTransform keyboardScreen = Screen(root, "KeyboardScreen");
            Box(keyboardScreen, "Dim", Panel, Vector2.zero, Vector2.one);
            var keyboardColumn = Column(Stretch(keyboardScreen, "Content", new Vector2(0.28f, 0.15f), new Vector2(0.72f, 0.88f)), 24f, new RectOffset(0, 0, 0, 0));
            TMP_Text keyboardHeading = Label(keyboardColumn, "Heading", text.KeyboardHeading, 64f, Yellow, 90f);
            TMP_Text keyboardControls = Label(keyboardColumn, "Controls", text.KeyboardControls, 34f, Cream, 300f);
            UnityEngine.UI.Button keyboardStart = Button(keyboardColumn, "StartButton", 90f, 42f);
            UnityEngine.UI.Button keyboardBack = Button(keyboardColumn, "BackButton", 80f, 36f);

            // Camera setup: why and privacy, the browser's prompt, loading, calibration, the practice; the preview is the
            // page's own canvas, bottom right.
            RectTransform cameraRoot = Screen(root, "CameraScreen");
            Box(cameraRoot, "Dim", Panel, Vector2.zero, Vector2.one);
            var cameraColumn = Column(Stretch(cameraRoot, "Content", new Vector2(0.22f, 0.1f), new Vector2(0.72f, 0.9f)), 18f, new RectOffset(0, 0, 0, 0));
            TMP_Text cameraTitle = Label(cameraColumn, "Heading", text.CameraHeading, 64f, Yellow, 90f);
            TMP_Text cameraBody = Label(cameraColumn, "Body", "", 32f, Cream, 170f);
            RectTransform barBack = Box(cameraColumn, "Bar", new Color(1f, 1f, 1f, 0.15f), Vector2.zero, Vector2.one);
            barBack.gameObject.AddComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 24f;
            UnityEngine.UI.Image bar = Box(barBack, "Fill", Focus, Vector2.zero, Vector2.one).GetComponent<UnityEngine.UI.Image>();
            bar.sprite = _sprite;
            bar.type = UnityEngine.UI.Image.Type.Filled;
            bar.fillMethod = UnityEngine.UI.Image.FillMethod.Horizontal;
            var practice = new TMP_Text[text.Practice.Length];
            for (int i = 0; i < practice.Length; i++) {
                practice[i] = Label(cameraColumn, $"Practice{i}", text.Practice[i], 32f, Cream, 44f);
            }
            UnityEngine.UI.Button cameraPrimary = Button(cameraColumn, "PrimaryButton", 84f, 40f);
            UnityEngine.UI.Button cameraKeyboard = Button(cameraColumn, "KeyboardButton", 84f, 40f);
            UnityEngine.UI.Button cameraBack = Button(cameraColumn, "BackButton", 80f, 36f);
            CameraSetupScreen cameraScreen = cameraRoot.gameObject.AddComponent<CameraSetupScreen>();
            var cameraSo = new SerializedObject(cameraScreen);
            cameraSo.FindProperty("_title").objectReferenceValue = cameraTitle;
            cameraSo.FindProperty("_body").objectReferenceValue = cameraBody;
            cameraSo.FindProperty("_bar").objectReferenceValue = bar;
            Array(cameraSo, "_practice", practice);
            cameraSo.FindProperty("_primary").objectReferenceValue = cameraPrimary;
            cameraSo.FindProperty("_keyboard").objectReferenceValue = cameraKeyboard;
            cameraSo.ApplyModifiedPropertiesWithoutUndo();

            var so = new SerializedObject(menu);
            so.FindProperty("_text").objectReferenceValue = text;
            Array(so, "_levels", levels);
            so.FindProperty("_bikes").objectReferenceValue = bikes;
            so.FindProperty("_mix").objectReferenceValue = AssetDatabase.LoadAssetAtPath<ItRained.Audio.AudioMix>(AudioWiring.MixPath);
            so.FindProperty("_titleScreen").objectReferenceValue = title.gameObject;
            so.FindProperty("_levelScreen").objectReferenceValue = levelScreen.gameObject;
            so.FindProperty("_bikeScreen").objectReferenceValue = bikeScreen.gameObject;
            so.FindProperty("_settingsScreen").objectReferenceValue = settingsScreen.gameObject;
            so.FindProperty("_gameTitle").objectReferenceValue = gameTitle;
            so.FindProperty("_titleDrop").objectReferenceValue = drop.rectTransform;
            so.FindProperty("_mute").objectReferenceValue = mute;
            so.FindProperty("_muteIcon").objectReferenceValue = muteIcon;
            so.FindProperty("_soundOn").objectReferenceValue = soundOn;
            so.FindProperty("_soundOff").objectReferenceValue = soundOff;
            so.FindProperty("_playButton").objectReferenceValue = play;
            so.FindProperty("_levelsButton").objectReferenceValue = levelsButton;
            so.FindProperty("_bikeButton").objectReferenceValue = bikeButton;
            so.FindProperty("_settingsButton").objectReferenceValue = settingsButton;
            so.FindProperty("_funRaceButton").objectReferenceValue = funRaceButton;
            so.FindProperty("_funRace").objectReferenceValue = AssetDatabase.LoadAssetAtPath<LevelConfig>(FunRacePath);
            Array(so, "_levelCards", cards);
            Array(so, "_bikeChoices", bikeButtons);
            so.FindProperty("_bikeHint").objectReferenceValue = bikeHint;
            so.FindProperty("_colourChoice").objectReferenceValue = colourChoice;
            so.FindProperty("_volume").objectReferenceValue = volume;
            so.FindProperty("_lowQuality").objectReferenceValue = lowQuality;
            so.FindProperty("_volumeLabel").objectReferenceValue = volumeLabel;
            so.FindProperty("_lowQualityLabel").objectReferenceValue = lowQualityLabel;
            Array(so, "_backButtons", new Object[] { levelBack, bikeBack, settingsBack, inputBack, keyboardBack, cameraBack });
            so.FindProperty("_inputScreen").objectReferenceValue = inputScreen.gameObject;
            so.FindProperty("_keyboardScreen").objectReferenceValue = keyboardScreen.gameObject;
            so.FindProperty("_cameraScreen").objectReferenceValue = cameraScreen;
            so.FindProperty("_handTuning").objectReferenceValue = AssetDatabase.LoadAssetAtPath<HandControlTuning>(LevelSeeder.HandTuningPath);
            so.FindProperty("_inputHeading").objectReferenceValue = inputHeading;
            so.FindProperty("_inputHint").objectReferenceValue = inputHint;
            so.FindProperty("_keyboardChoice").objectReferenceValue = keyboardChoice;
            so.FindProperty("_cameraChoice").objectReferenceValue = cameraChoice;
            so.FindProperty("_keyboardHeading").objectReferenceValue = keyboardHeading;
            so.FindProperty("_keyboardControls").objectReferenceValue = keyboardControls;
            so.FindProperty("_keyboardStart").objectReferenceValue = keyboardStart;
            so.FindProperty("_inputSetting").objectReferenceValue = inputSetting;
            so.FindProperty("_replayGuide").objectReferenceValue = replayGuide;
            EditorUtility.SetDirty(text);   // the new lines' defaults get written into MenuText.asset
            InputActionAsset actions = InputSystem.actions;
            InputAction cancel = actions != null ? actions.FindAction("UI/Cancel") : null;
            if (cancel != null) {
                so.FindProperty("_cancel").objectReferenceValue = InputActionReference.Create(cancel);
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            return menu;
        }

        private static void EventSystemFor(MainMenu menu) {
            var go = new GameObject("EventSystem", typeof(UnityEngine.EventSystems.EventSystem), typeof(InputSystemUIInputModule));
            go.GetComponent<UnityEngine.EventSystems.EventSystem>().firstSelectedGameObject =
                new SerializedObject(menu).FindProperty("_playButton").objectReferenceValue is UnityEngine.UI.Button b ? b.gameObject : null;
        }

        // ---- building blocks ------------------------------------------------------------------------------------------

        /// <summary>For other builders (HudBuilder): the font and button sprite the blocks below use.</summary>
        internal static void UseStyle(TMP_FontAsset font) {
            _font = font;
            _sprite = AssetDatabase.GetBuiltinExtraResource<Sprite>("UI/Skin/UISprite.psd");
        }

        private static RectTransform Screen(RectTransform parent, string name) => Stretch(parent, name, Vector2.zero, Vector2.one);

        internal static RectTransform Stretch(Transform parent, string name, Vector2 min, Vector2 max) {
            var rt = new GameObject(name, typeof(RectTransform)).GetComponent<RectTransform>();
            rt.SetParent(parent, false);
            rt.anchorMin = min;
            rt.anchorMax = max;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            return rt;
        }

        internal static RectTransform Box(Transform parent, string name, Color color, Vector2 min, Vector2 max) {
            RectTransform rt = Stretch(parent, name, min, max);
            var image = rt.gameObject.AddComponent<UnityEngine.UI.Image>();
            image.color = color;
            image.raycastTarget = false;
            return rt;
        }

        internal static Transform Column(Transform parent, float spacing, RectOffset padding) {
            var layout = parent.gameObject.AddComponent<UnityEngine.UI.VerticalLayoutGroup>();
            layout.spacing = spacing;
            layout.padding = padding;
            layout.childAlignment = TextAnchor.UpperLeft;
            layout.childControlWidth = true;
            layout.childControlHeight = true;
            layout.childForceExpandWidth = true;
            layout.childForceExpandHeight = false;
            return parent;
        }

        internal static TMP_Text Label(Transform parent, string name, string content, float size, Color color, float height) {
            var go = new GameObject(name, typeof(RectTransform), typeof(TextMeshProUGUI), typeof(UnityEngine.UI.LayoutElement));
            go.transform.SetParent(parent, false);
            var label = go.GetComponent<TextMeshProUGUI>();
            label.font = _font;
            label.text = content;
            label.fontSize = size;
            label.color = color;
            label.raycastTarget = false;
            label.textWrappingMode = TextWrappingModes.Normal;
            go.GetComponent<UnityEngine.UI.LayoutElement>().preferredHeight = height;
            return label;
        }

        private static void Spacer(Transform parent, float height) {
            var go = new GameObject("Spacer", typeof(RectTransform), typeof(UnityEngine.UI.LayoutElement));
            go.transform.SetParent(parent, false);
            go.GetComponent<UnityEngine.UI.LayoutElement>().preferredHeight = height;
        }

        internal static UnityEngine.UI.Button Button(Transform parent, string name, float height, float fontSize, float width = -1f) {
            var go = new GameObject(name, typeof(RectTransform), typeof(UnityEngine.UI.Image), typeof(UnityEngine.UI.Button),
                typeof(UnityEngine.UI.LayoutElement));
            go.transform.SetParent(parent, false);
            var image = go.GetComponent<UnityEngine.UI.Image>();
            image.sprite = _sprite;
            image.type = UnityEngine.UI.Image.Type.Sliced;
            image.color = Color.white;
            var button = go.GetComponent<UnityEngine.UI.Button>();
            UnityEngine.UI.ColorBlock colors = button.colors;
            colors.normalColor = Navy;
            colors.highlightedColor = Focus;
            colors.selectedColor = Focus;
            colors.pressedColor = Focus * 0.85f;
            colors.disabledColor = new Color(0.3f, 0.3f, 0.32f, 0.6f);
            colors.fadeDuration = 0.08f;
            button.colors = colors;
            var element = go.GetComponent<UnityEngine.UI.LayoutElement>();
            element.preferredHeight = height;
            if (width > 0f) {
                element.preferredWidth = width;
            }
            TMP_Text label = Label(go.transform, "Label", name, fontSize, Color.white, height);
            label.alignment = TextAlignmentOptions.Center;
            RectTransform rt = label.rectTransform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            Object.DestroyImmediate(label.GetComponent<UnityEngine.UI.LayoutElement>());
            return button;
        }

        // A title-menu pill: navy, yellow with navy text and a glow while selected (MenuButtonLook).
        private static UnityEngine.UI.Button TitleButton(Transform parent, string name, Sprite rounded, Sprite glow) {
            UnityEngine.UI.Button button = Button(parent, name, 113f, 44f, 470f);
            var image = button.GetComponent<UnityEngine.UI.Image>();
            image.sprite = rounded;
            image.pixelsPerUnitMultiplier = 0.7f;   // corners of half the button's height: a pill
            UnityEngine.UI.ColorBlock colors = button.colors;
            colors.normalColor = ButtonNavy;
            colors.highlightedColor = colors.selectedColor = Yellow;
            colors.pressedColor = Yellow * 0.9f;
            button.colors = colors;
            var halo = new GameObject("Glow", typeof(RectTransform), typeof(UnityEngine.UI.Image)).GetComponent<UnityEngine.UI.Image>();
            halo.transform.SetParent(button.transform, false);
            halo.transform.SetAsFirstSibling();   // under the label
            halo.sprite = glow;
            halo.type = UnityEngine.UI.Image.Type.Sliced;
            halo.color = new Color(Yellow.r, Yellow.g, Yellow.b, 0.5f);
            halo.raycastTarget = false;
            halo.rectTransform.anchorMin = Vector2.zero;
            halo.rectTransform.anchorMax = Vector2.one;
            halo.rectTransform.offsetMin = new Vector2(-26f, -26f);
            halo.rectTransform.offsetMax = new Vector2(26f, 26f);
            halo.gameObject.SetActive(false);
            var look = button.gameObject.AddComponent<MenuButtonLook>();
            var so = new SerializedObject(look);
            so.FindProperty("_label").objectReferenceValue = button.GetComponentInChildren<TMP_Text>(true);
            so.FindProperty("_glow").objectReferenceValue = halo.gameObject;
            so.ApplyModifiedPropertiesWithoutUndo();
            return button;
        }

        // A soft rounded halo, opaque inside and fading over its outer edge.
        private static Color Glow(Vector2 p) {
            const float inset = 0.42f;
            var inner = new Vector2(Mathf.Clamp(p.x, inset, 1f - inset), Mathf.Clamp(p.y, inset, 1f - inset));
            float fade = Mathf.Clamp01(1f - Vector2.Distance(p, inner) / inset);
            return new Color(1f, 1f, 1f, fade * fade);
        }

        // A speaker; sound waves beside it, or a cross when muted.
        private static Color Speaker(Vector2 p, bool muted) {
            Vector2[] cone = { new Vector2(0.14f, 0.38f), new Vector2(0.3f, 0.38f), new Vector2(0.5f, 0.2f), new Vector2(0.5f, 0.8f),
                new Vector2(0.3f, 0.62f), new Vector2(0.14f, 0.62f) };
            bool mark;
            if (muted) {
                mark = HudBuilder.Segment(p, new Vector2(0.62f, 0.36f), new Vector2(0.86f, 0.64f)) < 0.04f
                    || HudBuilder.Segment(p, new Vector2(0.62f, 0.64f), new Vector2(0.86f, 0.36f)) < 0.04f;
            }
            else {
                float r = Vector2.Distance(p, new Vector2(0.5f, 0.5f));
                bool right = p.x > 0.56f && Mathf.Abs(p.y - 0.5f) < (p.x - 0.5f) * 1.2f;
                mark = right && (Mathf.Abs(r - 0.17f) < 0.035f || Mathf.Abs(r - 0.3f) < 0.035f);
            }
            return Inside(cone, p) || mark ? Color.white : Color.clear;
        }

        private static LevelCard Card(Transform parent, int number) {
            UnityEngine.UI.Button button = Button(parent, $"Level{number}", 230f, 30f);
            Object.DestroyImmediate(button.GetComponentInChildren<TMP_Text>().gameObject);
            var column = button.gameObject.AddComponent<UnityEngine.UI.VerticalLayoutGroup>();
            column.padding = new RectOffset(24, 24, 18, 18);
            column.spacing = 6f;
            column.childControlWidth = column.childControlHeight = true;
            column.childForceExpandWidth = true;
            column.childForceExpandHeight = false;
            TMP_Text numberLabel = Label(button.transform, "Number", "", 30f, Yellow, 40f);
            TMP_Text titleLabel = Label(button.transform, "Title", "", 34f, Color.white, 90f);
            var starRow = new GameObject("Stars", typeof(RectTransform), typeof(UnityEngine.UI.HorizontalLayoutGroup), typeof(UnityEngine.UI.LayoutElement));
            starRow.transform.SetParent(button.transform, false);
            starRow.GetComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 44f;
            var row = starRow.GetComponent<UnityEngine.UI.HorizontalLayoutGroup>();
            row.spacing = 8f;
            row.childAlignment = TextAnchor.MiddleLeft;
            row.childControlWidth = row.childControlHeight = false;
            row.childForceExpandWidth = row.childForceExpandHeight = false;
            var stars = new UnityEngine.UI.Image[3];
            for (int i = 0; i < stars.Length; i++) {
                stars[i] = new GameObject($"Star{i}", typeof(RectTransform), typeof(UnityEngine.UI.Image)).GetComponent<UnityEngine.UI.Image>();
                stars[i].transform.SetParent(starRow.transform, false);
                stars[i].rectTransform.sizeDelta = new Vector2(40f, 40f);
                stars[i].sprite = StarSprite();
                stars[i].raycastTarget = false;
            }
            // locked: the card dims and says so along its bottom edge, under the title
            RectTransform lockRt = Box(button.transform, "Lock", new Color(0f, 0f, 0f, 0.55f), Vector2.zero, Vector2.one);
            lockRt.gameObject.AddComponent<UnityEngine.UI.LayoutElement>().ignoreLayout = true;
            TMP_Text lockLabel = Label(lockRt, "LockLabel", "", 28f, Cream, 0f);
            Object.DestroyImmediate(lockLabel.GetComponent<UnityEngine.UI.LayoutElement>());
            lockLabel.alignment = TextAlignmentOptions.BottomRight;
            RectTransform lockText = lockLabel.rectTransform;
            lockText.anchorMin = Vector2.zero;
            lockText.anchorMax = Vector2.one;
            lockText.offsetMin = new Vector2(20f, 16f);
            lockText.offsetMax = new Vector2(-20f, -16f);

            LevelCard card = button.gameObject.AddComponent<LevelCard>();
            var so = new SerializedObject(card);
            so.FindProperty("_button").objectReferenceValue = button;
            so.FindProperty("_number").objectReferenceValue = numberLabel;
            so.FindProperty("_title").objectReferenceValue = titleLabel;
            Array(so, "_stars", stars);
            so.FindProperty("_lock").objectReferenceValue = lockRt.gameObject;
            so.FindProperty("_lockLabel").objectReferenceValue = lockLabel;
            so.ApplyModifiedPropertiesWithoutUndo();
            return card;
        }

        /// <summary>A white five-point star, drawn once into Assets/Art/UI/Star.png (the font has no star glyph).</summary>
        internal static Sprite StarSprite() {
            const string path = "Assets/Art/UI/Star.png";
            var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(path);
            if (sprite != null) {
                return sprite;
            }
            const int size = 128;
            var points = new Vector2[10];
            for (int i = 0; i < points.Length; i++) {
                float radius = i % 2 == 0 ? 0.48f : 0.2f;
                float angle = Mathf.PI / 2f + i * Mathf.PI / 5f;
                points[i] = new Vector2(0.5f + radius * Mathf.Cos(angle), 0.5f + radius * Mathf.Sin(angle)) * size;
            }
            var texture = new Texture2D(size, size, TextureFormat.RGBA32, false);
            for (int y = 0; y < size; y++) {
                for (int x = 0; x < size; x++) {
                    float coverage = 0f;   // 4 × 4 supersampling for a smooth edge
                    for (int s = 0; s < 16; s++) {
                        var p = new Vector2(x + (s % 4 + 0.5f) / 4f, y + (s / 4 + 0.5f) / 4f);
                        coverage += Inside(points, p) ? 1f / 16f : 0f;
                    }
                    texture.SetPixel(x, y, new Color(1f, 1f, 1f, coverage));
                }
            }
            System.IO.File.WriteAllBytes(path, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
            AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;   // Multiple would give no loadable sprite
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = false;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        internal static bool Inside(Vector2[] polygon, Vector2 p) {   // even-odd rule
            bool inside = false;
            for (int i = 0, j = polygon.Length - 1; i < polygon.Length; j = i++) {
                if ((polygon[i].y > p.y) != (polygon[j].y > p.y)
                    && p.x < (polygon[j].x - polygon[i].x) * (p.y - polygon[i].y) / (polygon[j].y - polygon[i].y) + polygon[i].x) {
                    inside = !inside;
                }
            }
            return inside;
        }

        private static UnityEngine.UI.Slider Slider(Transform parent) {
            var go = UnityEngine.UI.DefaultControls.CreateSlider(new UnityEngine.UI.DefaultControls.Resources { standard = _sprite, knob = _sprite, background = _sprite });
            go.transform.SetParent(parent, false);
            go.AddComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 44f;
            var slider = go.GetComponent<UnityEngine.UI.Slider>();
            slider.minValue = 0f;
            slider.maxValue = 1f;
            UnityEngine.UI.ColorBlock colors = slider.colors;
            colors.selectedColor = colors.highlightedColor = Focus;
            slider.colors = colors;
            return slider;
        }

        private static (UnityEngine.UI.Toggle, TMP_Text) Toggle(Transform parent, string content) {
            var go = UnityEngine.UI.DefaultControls.CreateToggle(new UnityEngine.UI.DefaultControls.Resources { standard = _sprite, checkmark = _sprite });
            go.transform.SetParent(parent, false);
            go.AddComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 56f;
            Object.DestroyImmediate(go.GetComponentInChildren<UnityEngine.UI.Text>().gameObject);   // the legacy label
            var toggle = go.GetComponent<UnityEngine.UI.Toggle>();
            UnityEngine.UI.ColorBlock colors = toggle.colors;
            colors.selectedColor = colors.highlightedColor = Focus;
            toggle.colors = colors;
            RectTransform box = (RectTransform)toggle.targetGraphic.transform;
            box.sizeDelta = new Vector2(44f, 44f);
            TMP_Text label = Label(go.transform, "Label", content, 34f, Cream, 0f);
            Object.DestroyImmediate(label.GetComponent<UnityEngine.UI.LayoutElement>());
            RectTransform rt = label.rectTransform;
            rt.anchorMin = new Vector2(0f, 0f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.offsetMin = new Vector2(64f, 0f);
            rt.offsetMax = Vector2.zero;
            label.alignment = TextAlignmentOptions.MidlineLeft;
            return (toggle, label);
        }

        internal static void Array(SerializedObject so, string property, Object[] values) {
            SerializedProperty list = so.FindProperty(property);
            list.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++) {
                list.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
            }
        }

        private static T LoadOrCreate<T>(string path) where T : ScriptableObject {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset != null) {
                return asset;
            }
            string folder = System.IO.Path.GetDirectoryName(path).Replace('\\', '/');
            if (!AssetDatabase.IsValidFolder(folder)) {
                AssetDatabase.CreateFolder(System.IO.Path.GetDirectoryName(folder).Replace('\\', '/'), System.IO.Path.GetFileName(folder));
            }
            asset = ScriptableObject.CreateInstance<T>();
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }

        private static void AddToBuildFirst() {
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene> { new EditorBuildSettingsScene(ScenePath, true) };
            foreach (EditorBuildSettingsScene existing in EditorBuildSettings.scenes) {
                if (existing.path != ScenePath) {
                    scenes.Add(existing);
                }
            }
            EditorBuildSettings.scenes = scenes.ToArray();
        }
    }
}
