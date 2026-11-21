using System;
using ItRained.Core;
using ItRained.UI;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using Blocks = ItRained.EditorTools.MenuSceneBuilder;   // the menu's building blocks and palette

namespace ItRained.EditorTools {
    /// <summary>
    /// Builds the level HUD and its screens (GDD §7; phase 2 plan, task 5) on Main's HUD canvas, wires them to the
    /// GameManager and saves the canvas as Assets/Prefabs/UI/Hud.prefab. Re-run it after layout changes: it rebuilds
    /// only what it owns and moves the existing bars, hint and raincoat bar into place.
    /// </summary>
    public static class HudBuilder {
        private const string MainPath = "Assets/Scenes/Main.unity";
        private const string PrefabPath = "Assets/Prefabs/UI/Hud.prefab";
        private const string TextPath = "Assets/Data/Text/GameText.asset";
        private const string BoldPath = "Assets/Fonts/BeVietnamPro-Bold SDF.asset";
        private const string RegularPath = "Assets/Fonts/BeVietnamPro-Regular SDF.asset";
        private const string ArtFolder = "Assets/Art/UI";
        private const int IconSize = 128;

        // Built here and rebuilt on every run; the first four are the Phase 1 DebugHud's labels.
        private static readonly string[] Owned = { "Time", "Stats", "WeatherInfo", "Message", "Ride", "Countdown", "IntroCard", "PauseScreen", "ResultScreen" };

        private static readonly Color SignRed = new Color32(0xD1, 0x39, 0x2B, 0xFF);         // palette 8
        private static readonly Color SignYellow = new Color32(0xF2, 0xC2, 0x30, 0xFF);      // palette 9
        private static readonly Color LaneWhite = new Color32(0xE6, 0xE6, 0xE1, 0xFF);       // palette 18
        private static readonly Color SkyClear = new Color32(0x8E, 0xC9, 0xEE, 0xFF);        // palette 24
        private static readonly Color NightNavy = new Color32(0x1E, 0x2A, 0x44, 0xFF);       // palette 28
        private static readonly Color RaincoatYellow = new Color32(0xF5, 0xC5, 0x18, 0xFF);  // palette 30

        [MenuItem("It Rained/UI/Build HUD")]
        public static void Build() {
            for (int i = 0; i < SceneManager.sceneCount; i++) {
                if (SceneManager.GetSceneAt(i).isDirty) {   // opening Main below would silently drop unsaved edits
                    Debug.LogError($"Save {SceneManager.GetSceneAt(i).name} before building the HUD.");
                    return;
                }
            }
            Scene scene = EditorSceneManager.OpenScene(MainPath, OpenSceneMode.Single);
            var bold = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(BoldPath);
            var regular = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(RegularPath);
            Blocks.UseStyle(bold);
            Material outlined = Outlined(bold);
            Sprite[] weather = {
                Icon("WeatherClear", Sun),
                Icon("WeatherDrizzle", p => Rain(p, 2, 0.12f)),
                Icon("WeatherRain", p => Rain(p, 3, 0.18f)),
                Icon("WeatherDownpour", p => Rain(p, 4, 0.26f)),
            };
            Sprite storm = Icon("Storm", Bolt);
            Sprite coat = Icon("Raincoat", Poncho);

            var game = Object.FindAnyObjectByType<GameManager>();
            var gameSo = new SerializedObject(game);
            var bars = (StatusBars)gameSo.FindProperty("_statusBars").objectReferenceValue;
            var hint = (HintBar)gameSo.FindProperty("_hintBar").objectReferenceValue;
            GameObject hud = bars.GetComponentInParent<Canvas>().rootCanvas.gameObject;
            if (PrefabUtility.IsPartOfPrefabInstance(hud)) {   // a re-run: edit the plain objects, then save the prefab again
                PrefabUtility.UnpackPrefabInstance(PrefabUtility.GetOutermostPrefabInstanceRoot(hud), PrefabUnpackMode.Completely,
                    InteractionMode.AutomatedAction);
            }
            Clear(hud.transform, bars.transform);
            GameObjectUtility.RemoveMonoBehavioursWithMissingScript(hud);   // the deleted DebugHud

            // Bottom left: the meters (moved from the top), a red mark at each limit (a full bar is the limit), the coat icon.
            Place((RectTransform)bars.transform, new Vector2(0f, 0f), new Vector2(32f, 32f), new Vector2(420f, 84f));
            foreach (string meter in new[] { "Wet", "Embarrassment" }) {
                RectTransform limit = Blocks.Box(bars.transform.Find($"{meter}/Back"), "Limit", SignRed, new Vector2(1f, 0f), Vector2.one);
                limit.offsetMin = new Vector2(-2f, -6f);
                limit.offsetMax = new Vector2(2f, 6f);
            }
            GameObject coatIcon = Image(bars.transform.Find("Embarrassment"), "CoatIcon", coat, new Vector2(0f, 1f), new Vector2(428f, 0f),
                new Vector2(36f, 36f)).gameObject;
            // Bottom centre, above the speedometer and between the mirrors (the 21:9 view brings them closest).
            Place((RectTransform)hint.transform, new Vector2(0.5f, 0.4f), Vector2.zero, new Vector2(600f, 96f));

            // The ride's numbers: level and time top left, weather top right (clear of the PerfOverlay), metres bottom right.
            RectTransform ride = Blocks.Stretch(hud.transform, "Ride", Vector2.zero, Vector2.one);
            TMP_Text title = Text(ride, "Title", bold, 34f, LaneWhite, TextAlignmentOptions.TopLeft, new Vector2(0f, 1f),
                new Vector2(32f, -24f), new Vector2(800f, 48f), outlined);
            TMP_Text time = Text(ride, "Time", bold, 64f, Color.white, TextAlignmentOptions.TopLeft, new Vector2(0f, 1f),
                new Vector2(32f, -72f), new Vector2(320f, 80f), outlined);
            UnityEngine.UI.Image weatherIcon = Image(ride, "Weather", weather[0], new Vector2(1f, 1f), new Vector2(-32f, -24f), new Vector2(80f, 80f));
            UnityEngine.UI.Image stormIcon = Image(ride, "Storm", storm, new Vector2(1f, 1f), new Vector2(-124f, -24f), new Vector2(64f, 80f));
            TMP_Text distance = Text(ride, "Distance", bold, 52f, Color.white, TextAlignmentOptions.BottomRight, new Vector2(1f, 0f),
                new Vector2(-32f, 32f), new Vector2(360f, 70f), outlined);
            TMP_Text countdown = Text(hud.transform, "Countdown", bold, 220f, Color.white, TextAlignmentOptions.Center,
                new Vector2(0.5f, 0.5f), new Vector2(0f, 60f), new Vector2(400f, 300f), outlined);

            // Intro card: the title, then Minh's monologue in the dialogue box (or the level's line), then the goals; Enter starts.
            Transform intro = Screen(hud.transform, "IntroCard", new Vector2(0.2f, 0.2f), new Vector2(0.8f, 0.8f), out GameObject introRoot);
            TMP_Text introTitle = Centred(Blocks.Label(intro, "Title", "", 72f, Blocks.Yellow, 100f));
            TMP_Text introLine = Centred(Blocks.Label(intro, "Line", "", 36f, Blocks.Cream, 130f), regular);
            TMP_Text introGoals = Centred(Blocks.Label(intro, "Goals", "", 34f, Color.white, 100f), regular);
            TMP_Text introStart = Centred(Blocks.Label(intro, "Start", "", 36f, Blocks.Focus, 60f));
            var dialogue = (DialogueBox)gameSo.FindProperty("_dialogue").objectReferenceValue;
            dialogue.transform.SetAsLastSibling();   // over the card's dim; pause and result, built next, go over it

            // Pause: three buttons, the first selected on open (arrows and Enter, or the mouse).
            Transform pause = Screen(hud.transform, "PauseScreen", new Vector2(0.35f, 0.25f), new Vector2(0.65f, 0.75f), out GameObject pauseRoot);
            TMP_Text pauseTitle = Centred(Blocks.Label(pause, "Title", "", 72f, Blocks.Yellow, 100f));
            TMP_Text pauseHint = Centred(Blocks.Label(pause, "Hint", "", 34f, Blocks.Cream, 50f), regular);   // camera mode
            UnityEngine.UI.Button resume = Blocks.Button(pause, "ResumeButton", 84f, 40f);
            UnityEngine.UI.Button pauseRetry = Blocks.Button(pause, "RetryButton", 84f, 40f);
            UnityEngine.UI.Button pauseMenu = Blocks.Button(pause, "MenuButton", 84f, 40f);

            // Result: the outcome's line; after a win the stars and stats; R, Enter (after a win) and M.
            Transform result = Screen(hud.transform, "ResultScreen", new Vector2(0.3f, 0.12f), new Vector2(0.7f, 0.88f), out GameObject resultRoot);
            TMP_Text outcome = Centred(Blocks.Label(result, "Outcome", "", 60f, Blocks.Yellow, 150f));
            var win = Blocks.Stretch(result, "Win", Vector2.zero, Vector2.one);
            win.gameObject.AddComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 180f;
            Blocks.Column(win, 12f, new RectOffset(0, 0, 0, 0));
            var starRow = new GameObject("Stars", typeof(RectTransform), typeof(UnityEngine.UI.HorizontalLayoutGroup), typeof(UnityEngine.UI.LayoutElement));
            starRow.transform.SetParent(win, false);
            starRow.GetComponent<UnityEngine.UI.LayoutElement>().preferredHeight = 100f;
            var row = starRow.GetComponent<UnityEngine.UI.HorizontalLayoutGroup>();
            row.spacing = 16f;
            row.childAlignment = TextAnchor.MiddleCenter;
            row.childControlWidth = row.childControlHeight = false;
            row.childForceExpandWidth = row.childForceExpandHeight = false;
            var stars = new UnityEngine.UI.Image[3];
            for (int i = 0; i < stars.Length; i++) {
                stars[i] = Image(starRow.transform, $"Star{i}", Blocks.StarSprite(), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(96f, 96f));
            }
            TMP_Text stats = Centred(Blocks.Label(win, "Stats", "", 36f, Blocks.Cream, 60f), regular);
            UnityEngine.UI.Button retry = Blocks.Button(result, "RetryButton", 84f, 40f);
            UnityEngine.UI.Button next = Blocks.Button(result, "NextButton", 84f, 40f);
            UnityEngine.UI.Button menu = Blocks.Button(result, "MenuButton", 84f, 40f);

            Hud view = hud.GetComponent<Hud>();
            if (view == null) {
                view = hud.AddComponent<Hud>();
            }
            var so = new SerializedObject(view);
            so.FindProperty("_ride").objectReferenceValue = ride.gameObject;
            so.FindProperty("_title").objectReferenceValue = title;
            so.FindProperty("_time").objectReferenceValue = time;
            so.FindProperty("_distance").objectReferenceValue = distance;
            so.FindProperty("_weather").objectReferenceValue = weatherIcon;
            Blocks.Array(so, "_weatherIcons", weather);
            so.FindProperty("_storm").objectReferenceValue = stormIcon;
            so.FindProperty("_coat").objectReferenceValue = coatIcon;
            so.FindProperty("_countdown").objectReferenceValue = countdown;
            so.FindProperty("_intro").objectReferenceValue = introRoot;
            so.FindProperty("_introTitle").objectReferenceValue = introTitle;
            so.FindProperty("_introLine").objectReferenceValue = introLine;
            so.FindProperty("_introGoals").objectReferenceValue = introGoals;
            so.FindProperty("_introStart").objectReferenceValue = introStart;
            so.FindProperty("_pause").objectReferenceValue = pauseRoot;
            so.FindProperty("_pauseTitle").objectReferenceValue = pauseTitle;
            so.FindProperty("_pauseHint").objectReferenceValue = pauseHint;
            so.FindProperty("_resume").objectReferenceValue = resume;
            so.FindProperty("_pauseRetry").objectReferenceValue = pauseRetry;
            so.FindProperty("_pauseMenu").objectReferenceValue = pauseMenu;
            so.FindProperty("_result").objectReferenceValue = resultRoot;
            so.FindProperty("_outcome").objectReferenceValue = outcome;
            so.FindProperty("_winInfo").objectReferenceValue = win.gameObject;
            Blocks.Array(so, "_stars", stars);
            so.FindProperty("_stats").objectReferenceValue = stats;
            so.FindProperty("_retry").objectReferenceValue = retry;
            so.FindProperty("_next").objectReferenceValue = next;
            so.FindProperty("_menu").objectReferenceValue = menu;
            so.ApplyModifiedPropertiesWithoutUndo();
            gameSo.FindProperty("_hud").objectReferenceValue = view;
            gameSo.FindProperty("_handTuning").objectReferenceValue =
                AssetDatabase.LoadAssetAtPath<ItRained.Player.HandControlTuning>(LevelSeeder.HandTuningPath);   // camera mode
            gameSo.ApplyModifiedPropertiesWithoutUndo();

            // The new lines of GameTextTable get their defaults on load; saving writes them into the asset.
            EditorUtility.SetDirty(AssetDatabase.LoadAssetAtPath<GameTextTable>(TextPath));
            PrefabUtility.SaveAsPrefabAssetAndConnect(hud, PrefabPath, InteractionMode.AutomatedAction);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
        }

        private static void Clear(Transform hud, Transform bars) {
            for (int i = hud.childCount - 1; i >= 0; i--) {
                if (Array.IndexOf(Owned, hud.GetChild(i).name) >= 0) {
                    Object.DestroyImmediate(hud.GetChild(i).gameObject);
                }
            }
            foreach (string path in new[] { "Wet/Back/Limit", "Embarrassment/Back/Limit", "Embarrassment/CoatIcon" }) {
                Transform old = bars.Find(path);
                if (old != null) {
                    Object.DestroyImmediate(old.gameObject);
                }
            }
        }

        // A full-screen dim with a centred column for the screen's content; starts hidden (Hud shows it).
        private static Transform Screen(Transform hud, string name, Vector2 min, Vector2 max, out GameObject root) {
            RectTransform screen = Blocks.Stretch(hud, name, Vector2.zero, Vector2.one);
            Blocks.Box(screen, "Dim", Blocks.Panel, Vector2.zero, Vector2.one);
            Transform column = Blocks.Column(Blocks.Stretch(screen, "Content", min, max), 24f, new RectOffset(0, 0, 0, 0));
            column.GetComponent<UnityEngine.UI.VerticalLayoutGroup>().childAlignment = TextAnchor.MiddleCenter;
            root = screen.gameObject;
            root.SetActive(false);
            return column;
        }

        private static void Place(RectTransform rt, Vector2 anchor, Vector2 position, Vector2 size) {
            rt.anchorMin = rt.anchorMax = rt.pivot = anchor;
            rt.anchoredPosition = position;
            rt.sizeDelta = size;
        }

        private static TMP_Text Text(Transform parent, string name, TMP_FontAsset font, float size, Color color,
            TextAlignmentOptions alignment, Vector2 anchor, Vector2 position, Vector2 box, Material material) {
            TMP_Text label = Blocks.Label(parent, name, "", size, color, box.y);
            label.font = font;
            label.fontSharedMaterial = material;
            label.alignment = alignment;
            label.textWrappingMode = TextWrappingModes.NoWrap;
            Place(label.rectTransform, anchor, position, box);
            return label;
        }

        private static TMP_Text Centred(TMP_Text label, TMP_FontAsset font = null) {
            if (font != null) {
                label.font = font;
            }
            label.alignment = TextAlignmentOptions.Center;
            return label;
        }

        private static UnityEngine.UI.Image Image(Transform parent, string name, Sprite sprite, Vector2 anchor, Vector2 position, Vector2 size) {
            var image = new GameObject(name, typeof(RectTransform), typeof(UnityEngine.UI.Image)).GetComponent<UnityEngine.UI.Image>();
            image.transform.SetParent(parent, false);
            image.sprite = sprite;
            image.preserveAspect = true;
            image.raycastTarget = false;
            Place(image.rectTransform, anchor, position, size);
            return image;
        }

        /// <summary>One outlined copy of the bold font's material for the numbers over the open sky: Assets/Art/UI/HudOutline.mat.</summary>
        private static Material Outlined(TMP_FontAsset font) {
            string path = $"{ArtFolder}/HudOutline.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null) {
                material = new Material(font.material);
                AssetDatabase.CreateAsset(material, path);
            }
            material.CopyPropertiesFromMaterial(font.material);
            material.EnableKeyword(ShaderUtilities.Keyword_Outline);
            material.SetFloat(ShaderUtilities.ID_OutlineWidth, 0.2f);
            material.SetColor(ShaderUtilities.ID_OutlineColor, NightNavy);
            EditorUtility.SetDirty(material);
            return material;
        }

        // ---- icons: flat shapes in palette colours, drawn into 128 px sprites under Assets/Art/UI ----------------------

        /// <summary>Draws a sprite from a colour per point of the unit square (4 × 4 supersampled), overwriting the PNG.</summary>
        private static Sprite Icon(string name, Func<Vector2, Color> paint) {
            string path = $"{ArtFolder}/{name}.png";
            var texture = new Texture2D(IconSize, IconSize, TextureFormat.RGBA32, false);
            for (int y = 0; y < IconSize; y++) {
                for (int x = 0; x < IconSize; x++) {
                    Color sum = Color.clear;   // premultiplied
                    for (int s = 0; s < 16; s++) {
                        Color c = paint(new Vector2(x + (s % 4 + 0.5f) / 4f, y + (s / 4 + 0.5f) / 4f) / IconSize);
                        sum += new Color(c.r * c.a, c.g * c.a, c.b * c.a, c.a) / 16f;
                    }
                    texture.SetPixel(x, y, sum.a > 0f ? new Color(sum.r / sum.a, sum.g / sum.a, sum.b / sum.a, sum.a) : Color.clear);
                }
            }
            System.IO.File.WriteAllBytes(path, texture.EncodeToPNG());
            Object.DestroyImmediate(texture);
            AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = false;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        private static Color Sun(Vector2 p) {
            var centre = new Vector2(0.5f, 0.5f);
            bool sun = (p - centre).magnitude < 0.2f;
            for (int i = 0; i < 8 && !sun; i++) {
                float angle = i * Mathf.PI / 4f;
                var direction = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle));
                sun = Segment(p, centre + direction * 0.29f, centre + direction * 0.43f) < 0.035f;
            }
            return sun ? SignYellow : Color.clear;
        }

        // A cloud with `drops` slanted streaks under it, longer for heavier rain.
        private static Color Rain(Vector2 p, int drops, float length) {
            bool cloud = Disc(p, 0.32f, 0.56f, 0.15f) || Disc(p, 0.52f, 0.64f, 0.2f) || Disc(p, 0.71f, 0.55f, 0.14f)
                || (p.x > 0.32f && p.x < 0.71f && p.y > 0.41f && p.y < 0.6f);
            if (cloud) {
                return LaneWhite;
            }
            for (int i = 0; i < drops; i++) {
                float x = 0.3f + (i + 0.5f) * 0.45f / drops;
                if (Segment(p, new Vector2(x, 0.35f), new Vector2(x - 0.06f, 0.35f - length)) < 0.035f) {
                    return SkyClear;
                }
            }
            return Color.clear;
        }

        private static Color Bolt(Vector2 p) {
            Vector2[] bolt = {
                new Vector2(0.62f, 0.95f), new Vector2(0.24f, 0.45f), new Vector2(0.47f, 0.45f), new Vector2(0.36f, 0.05f),
                new Vector2(0.78f, 0.58f), new Vector2(0.55f, 0.58f), new Vector2(0.74f, 0.95f),
            };
            return Blocks.Inside(bolt, p) ? SignYellow : Color.clear;
        }

        private static Color Poncho(Vector2 p) {
            Vector2[] body = { new Vector2(0.5f, 0.8f), new Vector2(0.12f, 0.12f), new Vector2(0.88f, 0.12f) };
            return Disc(p, 0.5f, 0.74f, 0.15f) || Blocks.Inside(body, p) ? RaincoatYellow : Color.clear;
        }

        private static bool Disc(Vector2 p, float x, float y, float radius) => (p - new Vector2(x, y)).sqrMagnitude < radius * radius;

        private static float Segment(Vector2 p, Vector2 a, Vector2 b) {
            Vector2 ab = b - a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
            return Vector2.Distance(p, a + ab * t);
        }
    }
}
