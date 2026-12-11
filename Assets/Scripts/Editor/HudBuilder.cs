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
        private static readonly Color RaincoatBlue = new Color32(0x2F, 0x80, 0xD1, 0xFF);    // palette 29
        // The reference HUD (designer, 2026-11-22): navy panels, a blue wet bar, an orange-red embarrassment bar.
        private static readonly Color PanelNavy = new Color32(0x1E, 0x2A, 0x44, 0xE6);       // palette 28 at 90 %
        private static readonly Color BarBack = new Color32(0x16, 0x20, 0x36, 0xE6);
        private static readonly Color WetFill = new Color32(0x3B, 0x8E, 0xDB, 0xFF);
        private static readonly Color ShameFill = new Color32(0xE5, 0x64, 0x3A, 0xFF);
        private static readonly Color CoatBlue = new Color32(0x6F, 0xB2, 0xEC, 0xFF);
        private static readonly Color FaceOrange = new Color32(0xF2, 0x9A, 0x3A, 0xFF);
        private const float HudScale = 0.8f;   // designer, 2026-11-22: the reference's sizes, a little smaller
        private const int RoundBorder = 40;   // px of the rounded sprite's corners, kept when it is sliced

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
            Sprite storm = Icon("Storm", Warning);
            Sprite coat = Icon("Raincoat", Poncho);
            Sprite rounded = Icon("Rounded", p => Rounded(p, 0.32f), RoundBorder);
            Sprite circle = Icon("Circle", p => Disc(p, 0.5f, 0.5f, 0.5f) ? Color.white : Color.clear);
            Sprite drop = Icon("Drop", Drop);
            Sprite face = Icon("Face", Face);
            Sprite flag = Icon("Flag", Flag);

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

            // The reference HUD (designer, 2026-11-22). Bottom left: two pill bars, an icon and the label inside, the share in
            // percent at the end (no limit mark, designer); a navy tile with the raincoat when it is worn.
            Place((RectTransform)bars.transform, new Vector2(0f, 0f), new Vector2(50f, 50f), new Vector2(470f, 166f));
            Meter(bars.transform.Find("Wet"), 0f, drop, rounded, bold);
            Meter(bars.transform.Find("Embarrassment"), -98f, face, rounded, bold);
            var barsSo = new SerializedObject(bars);
            barsSo.FindProperty("_wetColor").colorValue = WetFill;
            barsSo.FindProperty("_embarrassmentColor").colorValue = ShameFill;
            barsSo.ApplyModifiedPropertiesWithoutUndo();
            UnityEngine.UI.Image coatTile = Image(bars.transform.Find("Embarrassment"), "CoatIcon", rounded, new Vector2(0f, 1f),
                new Vector2(382f, 0f), new Vector2(68f, 68f));
            Rounded(coatTile, PanelNavy);
            Image(coatTile.transform, "Coat", coat, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(46f, 46f)).color = CoatBlue;
            GameObject coatIcon = coatTile.gameObject;

            // Bottom centre: a navy pill hugging the hint, its key in a yellow cap.
            var hintRt = (RectTransform)hint.transform;
            Place(hintRt, new Vector2(0.5f, 0f), new Vector2(0f, 46f), new Vector2(450f, 90f));
            Rounded(hint.GetComponent<UnityEngine.UI.Image>(), PanelNavy).sprite = rounded;
            var hintRow = Ensure<UnityEngine.UI.HorizontalLayoutGroup>(hint.gameObject);
            hintRow.padding = new RectOffset(30, 22, 16, 16);
            hintRow.spacing = 14f;
            hintRow.childAlignment = TextAnchor.MiddleCenter;
            hintRow.childControlWidth = hintRow.childControlHeight = true;
            hintRow.childForceExpandWidth = hintRow.childForceExpandHeight = false;
            var hintFit = Ensure<UnityEngine.UI.ContentSizeFitter>(hint.gameObject);
            hintFit.horizontalFit = hintFit.verticalFit = UnityEngine.UI.ContentSizeFitter.FitMode.PreferredSize;
            var line = hint.transform.Find("Line").GetComponent<TMP_Text>();
            line.font = bold;
            line.fontSharedMaterial = bold.material;
            line.fontSize = 32f;
            line.color = Color.white;
            line.textWrappingMode = TextWrappingModes.NoWrap;
            UnityEngine.UI.Image cap = Image(hint.transform, "KeyCap", rounded, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(52f, 52f));
            Rounded(cap, SignYellow).pixelsPerUnitMultiplier = 4f;   // a key cap's small corners, as in the reference
            var capSize = cap.gameObject.AddComponent<UnityEngine.UI.LayoutElement>();
            capSize.preferredWidth = capSize.preferredHeight = 52f;
            TMP_Text key = Text(cap.transform, "Key", bold, 30f, NightNavy, TextAlignmentOptions.Center, new Vector2(0.5f, 0.5f),
                Vector2.zero, new Vector2(52f, 52f), bold.material);
            cap.gameObject.SetActive(false);
            var hintSo = new SerializedObject(hint);
            hintSo.FindProperty("_keyCap").objectReferenceValue = cap.gameObject;
            hintSo.FindProperty("_key").objectReferenceValue = key;
            hintSo.ApplyModifiedPropertiesWithoutUndo();

            // Top left: "Màn 3" over the time in a navy tile; top right: the weather icon, the storm warning at its lower
            // right; bottom right: the metres left and a flag.
            RectTransform ride = Blocks.Stretch(hud.transform, "Ride", Vector2.zero, Vector2.one);
            UnityEngine.UI.Image timeTile = Image(ride, "TimePanel", rounded, new Vector2(0f, 1f), new Vector2(50f, -46f), new Vector2(272f, 200f));
            Rounded(timeTile, PanelNavy);
            TMP_Text title = Text(timeTile.transform, "Title", bold, 38f, Color.white, TextAlignmentOptions.Center, new Vector2(0.5f, 1f),
                new Vector2(0f, -22f), new Vector2(260f, 50f), bold.material);
            TMP_Text time = Text(timeTile.transform, "Time", bold, 88f, Color.white, TextAlignmentOptions.Center, new Vector2(0.5f, 0f),
                new Vector2(0f, 22f), new Vector2(260f, 110f), bold.material);
            UnityEngine.UI.Image badge = Image(ride, "WeatherBadge", circle, new Vector2(1f, 1f), new Vector2(-50f, -24f), new Vector2(188f, 188f));
            badge.enabled = false;   // designer, 2026-11-22: the icons alone, no disc behind them; it still places them
            UnityEngine.UI.Image weatherIcon = Image(badge.transform, "Weather", weather[0], new Vector2(0.5f, 0.5f), new Vector2(0f, 4f),
                new Vector2(128f, 128f));
            UnityEngine.UI.Image stormIcon = Image(badge.transform, "Storm", storm, new Vector2(1f, 0f), new Vector2(4f, -6f),
                new Vector2(72f, 72f));
            UnityEngine.UI.Image distanceTile = Image(ride, "DistancePanel", rounded, new Vector2(1f, 0f), new Vector2(-50f, 46f),
                new Vector2(308f, 98f));
            Rounded(distanceTile, PanelNavy);
            TMP_Text distance = Text(distanceTile.transform, "Distance", bold, 54f, Color.white, TextAlignmentOptions.Right,
                new Vector2(1f, 0.5f), new Vector2(-92f, 0f), new Vector2(200f, 80f), bold.material);
            Image(distanceTile.transform, "Flag", flag, new Vector2(1f, 0.5f), new Vector2(-26f, 0f), new Vector2(54f, 54f));
            foreach (Transform piece in new[] { bars.transform, hint.transform, timeTile.transform, badge.transform, distanceTile.transform }) {
                piece.localScale = Vector3.one * HudScale;   // each shrinks toward its own corner (pivot = anchor)
            }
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

        // One status bar as in the reference: a navy pill, the fill inset in it, the icon and label over its left end, the
        // percent at its right. Keeps StatusBars' own objects (Back/Fill, Label, Percent), so its wiring stays.
        private static void Meter(Transform meter, float y, Sprite icon, Sprite rounded, TMP_FontAsset bold) {
            Place((RectTransform)meter, new Vector2(0f, 1f), new Vector2(0f, y), new Vector2(366f, 68f));
            var back = (RectTransform)meter.Find("Back");
            back.anchorMin = Vector2.zero;
            back.anchorMax = Vector2.one;
            back.offsetMin = back.offsetMax = Vector2.zero;
            back.SetAsFirstSibling();
            Rounded(back.GetComponent<UnityEngine.UI.Image>(), BarBack).sprite = rounded;
            var fill = (RectTransform)back.Find("Fill");
            fill.offsetMin = new Vector2(5f, 5f);
            fill.offsetMax = new Vector2(-5f, -5f);
            Rounded(fill.GetComponent<UnityEngine.UI.Image>(), Color.white).sprite = rounded;
            Image(meter, "Icon", icon, new Vector2(0f, 0.5f), new Vector2(14f, 0f), new Vector2(44f, 44f));
            foreach ((string name, float x, TextAlignmentOptions align) in new[] {
                         ("Label", 68f, TextAlignmentOptions.Left), ("Percent", -18f, TextAlignmentOptions.Right) }) {
                var label = meter.Find(name).GetComponent<TMP_Text>();
                label.font = bold;
                label.fontSharedMaterial = bold.material;
                label.fontSize = 32f;
                label.color = Color.white;
                label.alignment = align;
                label.textWrappingMode = TextWrappingModes.NoWrap;
                Vector2 anchor = new Vector2(x > 0f ? 0f : 1f, 0.5f);
                Place(label.rectTransform, anchor, new Vector2(x, 0f), new Vector2(150f, 60f));
            }
        }

        /// <summary>A sliced rounded panel: its corners keep their size however big the panel is.</summary>
        private static UnityEngine.UI.Image Rounded(UnityEngine.UI.Image image, Color color) {
            image.type = UnityEngine.UI.Image.Type.Sliced;
            image.preserveAspect = false;
            image.pixelsPerUnitMultiplier = 2f;   // corners half the sprite's: 20 px on the 1920 × 1080 canvas
            image.color = color;
            return image;
        }

        private static T Ensure<T>(GameObject host) where T : Component => host.GetComponent<T>() ?? host.AddComponent<T>();

        private static void Clear(Transform hud, Transform bars) {
            for (int i = hud.childCount - 1; i >= 0; i--) {
                if (Array.IndexOf(Owned, hud.GetChild(i).name) >= 0) {
                    Object.DestroyImmediate(hud.GetChild(i).gameObject);
                }
            }
            foreach (string path in new[] { "Wet/Back/Limit", "Embarrassment/Back/Limit", "Embarrassment/CoatIcon", "Wet/Icon", "Embarrassment/Icon" }) {
                Transform old = bars.Find(path);
                if (old != null) {
                    Object.DestroyImmediate(old.gameObject);
                }
            }
            Transform cap = Object.FindAnyObjectByType<HintBar>().transform.Find("KeyCap");
            if (cap != null) {
                Object.DestroyImmediate(cap.gameObject);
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
        internal static Sprite Icon(string name, Func<Vector2, Color> paint, int border = 0) {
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
            importer.spriteBorder = new Vector4(border, border, border, border);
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
                    return RaincoatBlue;
                }
            }
            return Color.clear;
        }

        private static Color Rounded(Vector2 p, float radius) {
            Vector2 corner = new Vector2(Mathf.Clamp(p.x, radius, 1f - radius), Mathf.Clamp(p.y, radius, 1f - radius));
            return (p - corner).sqrMagnitude < radius * radius ? Color.white : Color.clear;
        }

        // The reference's storm warning: a red triangle with a white rim and a white "!".
        private static Color Warning(Vector2 p) {
            Vector2[] outer = { new Vector2(0.5f, 0.95f), new Vector2(0.03f, 0.1f), new Vector2(0.97f, 0.1f) };
            Vector2[] inner = { new Vector2(0.5f, 0.82f), new Vector2(0.14f, 0.17f), new Vector2(0.86f, 0.17f) };
            if (!Blocks.Inside(outer, p)) {
                return Color.clear;
            }
            if (!Blocks.Inside(inner, p)) {
                return Color.white;
            }
            bool mark = Segment(p, new Vector2(0.5f, 0.62f), new Vector2(0.5f, 0.38f)) < 0.05f || Disc(p, 0.5f, 0.27f, 0.055f);
            return mark ? Color.white : SignRed;
        }

        private static Color Drop(Vector2 p) {
            Vector2[] tip = { new Vector2(0.5f, 0.92f), new Vector2(0.24f, 0.42f), new Vector2(0.76f, 0.42f) };
            bool drop = Disc(p, 0.5f, 0.36f, 0.27f) || Blocks.Inside(tip, p);
            return drop ? (Disc(p, 0.4f, 0.32f, 0.07f) ? Color.white : new Color32(0xCF, 0xE6, 0xFA, 0xFF)) : Color.clear;
        }

        // Embarrassed: an orange face, eyes shut tight, a wobbly mouth, red cheeks.
        private static Color Face(Vector2 p) {
            if (!Disc(p, 0.5f, 0.5f, 0.45f)) {
                return Color.clear;
            }
            bool eyes = Segment(p, new Vector2(0.28f, 0.6f), new Vector2(0.4f, 0.55f)) < 0.035f
                || Segment(p, new Vector2(0.72f, 0.6f), new Vector2(0.6f, 0.55f)) < 0.035f;
            bool mouth = Segment(p, new Vector2(0.36f, 0.32f), new Vector2(0.5f, 0.36f)) < 0.03f
                || Segment(p, new Vector2(0.5f, 0.36f), new Vector2(0.64f, 0.32f)) < 0.03f;
            if (eyes || mouth) {
                return NightNavy;
            }
            return Disc(p, 0.25f, 0.42f, 0.09f) || Disc(p, 0.75f, 0.42f, 0.09f) ? SignRed : FaceOrange;
        }

        private static Color Flag(Vector2 p) {
            bool pole = p.x > 0.22f && p.x < 0.3f && p.y > 0.06f && p.y < 0.94f;
            // a chequered flag waving a little
            float wave = 0.04f * Mathf.Sin(p.x * 9f);
            bool cloth = p.x >= 0.3f && p.x < 0.86f && p.y > 0.5f + wave && p.y < 0.92f + wave;
            bool dark = cloth && ((int)((p.x - 0.3f) / 0.14f) + (int)((p.y - 0.5f - wave) / 0.14f)) % 2 == 1;
            return pole || (cloth && !dark) ? Color.white : Color.clear;
        }

        private static Color Bolt(Vector2 p) {
            Vector2[] bolt = {
                new Vector2(0.62f, 0.95f), new Vector2(0.24f, 0.45f), new Vector2(0.47f, 0.45f), new Vector2(0.36f, 0.05f),
                new Vector2(0.78f, 0.58f), new Vector2(0.55f, 0.58f), new Vector2(0.74f, 0.95f),
            };
            return Blocks.Inside(bolt, p) ? SignYellow : Color.clear;
        }

        // A hooded raincoat in white, tinted by its Image (the reference's light blue).
        private static Color Poncho(Vector2 p) {
            Vector2[] body = {   // shoulders, a sleeve down each side, the hem
                new Vector2(0.32f, 0.64f), new Vector2(0.68f, 0.64f), new Vector2(0.95f, 0.34f), new Vector2(0.83f, 0.27f),
                new Vector2(0.76f, 0.4f), new Vector2(0.8f, 0.05f), new Vector2(0.2f, 0.05f), new Vector2(0.24f, 0.4f),
                new Vector2(0.17f, 0.27f), new Vector2(0.05f, 0.34f),
            };
            bool coat = Disc(p, 0.5f, 0.74f, 0.19f) || Blocks.Inside(body, p);
            bool face = Disc(p, 0.5f, 0.73f, 0.1f);
            bool seam = Mathf.Abs(p.x - 0.5f) < 0.018f && p.y < 0.6f && p.y > 0.05f;
            return coat && !face && !seam ? Color.white : Color.clear;
        }

        internal static bool Disc(Vector2 p, float x, float y, float radius) => (p - new Vector2(x, y)).sqrMagnitude < radius * radius;

        internal static float Segment(Vector2 p, Vector2 a, Vector2 b) {
            Vector2 ab = b - a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
            return Vector2.Distance(p, a + ab * t);
        }
    }
}
