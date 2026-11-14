using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Assembles the 50 m street segments of every level's street (its theme, Docs/plans/2026-11-12-level-streets.md)
    /// and merges each into a Road and a Decoration mesh, one submesh per material. Buildings, props and trees come
    /// from SimplePoly City (Assets/ThirdParty, imported from the Asset Store, not in Git); the road, power poles and
    /// wires from our kit (RawAssets/Street/build_street_kit.py).
    /// Layout rules: Docs/art_direction.md.
    /// </summary>
    public static class StreetSegmentBuilder {
        private const string ModelFolder = "Assets/Art/Models";
        private const string KitFolder = "Assets/Art/Models/Street";
        private const string PackFolder = "Assets/ThirdParty/SimplePolyCity/Prefab";
        private const string MeshFolder = "Assets/Art/Models/Street/Segments";
        private const string PrefabFolder = "Assets/Prefabs/Environment";
        private const string PaletteMaterial = "Assets/Art/Materials/Palette.mat";

        /// <summary>One level's street: what stands along it. Authoring layout, not game tuning: a different seed gives a different street.</summary>
        private sealed class Theme {
            public (string Name, int Seed)[] Segments;
            public int[] Levels;
            public string[] Buildings;   // the curb side; "Ours/Houses/..." stand with their facade on the sidewalk's back edge
            public string[] FarSide;     // across the canal
            public string[] Trees;       // on the promenade
            public string Landmark;      // opens the theme's last segment, after the mouth of a side street
            public bool Homely = true;   // lanterns, trash bags, a vendor squatting at the curb
            public bool Flags = true;    // a flag by the first balcony of the houses; not where they stand behind walls
            public double AlleyChance = 0.2;   // a hẻm between two houses, on both rows
            public int ShopFrontCost = ShopFrontEstimate;   // the theme's heaviest shop front: what must be left to add one
            public System.Action<Batch, System.Random, float, float, bool> ShopFront = AddShopFront;   // the sidewalk in front of one building
            public System.Action<Batch, System.Random> Sidewalk;   // what else stands along the street, after the houses
        }

        // The segment where a level ends: the curb side leaves a gap at its middle for the destination set
        // (Docs/story_plan.md §4; sets are at most 9.4 m wide, the bike parks at z 25).
        private const string EndSegment = "SegmentEnd";
        private const int EndSeed = 53;
        private const float GapStart = 20f;
        private const float GapEnd = 30f;
        // Wider for everything but the houses: no pole, cart, vendor or passer-by crowds the arrival scene's shots.
        private const float ClearStart = 16f;
        private const float ClearEnd = 34f;
        private const float SideStreet = 3f;   // the mouth of a side street before a theme's landmark
        private const float Length = 50f;
        private const float FacadeX = 8f;         // back edge of the sidewalk
        private const float SidewalkX = 4.9f;     // front edge of the sidewalk, behind the curb
        private const float PoleX = 5.2f;
        private const float TreeX = -6.9f;        // the riverside promenade, just inside the railing
        private static readonly float[] PoleZ = { 0f, 25f };
        private const float StreetLightYaw = 90f;   // arm over the road
        private static readonly float[] StreetLightZ = { 12.5f, 37.5f };
        // The lamp's light, switched on at sunset and night by NightLights: starting values, tune them on the prefab.
        private static readonly Color LampColor = new Color(1f, 0.85f, 0.63f);   // FFD9A0, art_direction.md §5
        private const float LampRange = 16f;
        private const float LampIntensity = 20f;   // URP falls off with distance squared: about 0.8 on the road 5 m below

        // "Ours/..." = our palette models under Assets/Art/Models; anything else = a SimplePoly City prefab.
        // The right side is our tube houses A–H (Vietnamese signs) plus the pack's sign-free tower blocks; the pack's
        // English-sign shops are left out.
        private static readonly string[] ShophouseBuildings = {
            "Ours/Houses/TubeHouseA", "Ours/Houses/TubeHouseB", "Ours/Houses/TubeHouseC", "Ours/Houses/TubeHouseD",
            "Ours/Houses/TubeHouseE", "Ours/Houses/TubeHouseF", "Ours/Houses/TubeHouseG", "Ours/Houses/TubeHouseH",
            "Buildings/Building Sky_small_color01", "Buildings/Building Sky_small_color02",
        };
        // Houses E–H carry no board of their own: their sign hangs on brackets (build_tube_houses.py). (sign, mount, scale)
        private static readonly Dictionary<string, (string Sign, Vector3 Mount, float Scale)> HouseSigns =
            new Dictionary<string, (string, Vector3, float)> {
                { "Ours/Houses/TubeHouseE", ("Ours/Street/Signs/SignPhoHaNoi", new Vector3(0f, 3.10f, 0.18f), 1f) },
                { "Ours/Houses/TubeHouseF", ("Ours/Street/Signs/SignNhaThuoc", new Vector3(0f, 3.19f, 0.18f), 1f) },
                { "Ours/Houses/TubeHouseG", ("Ours/Street/Signs/SignTapHoa", new Vector3(0f, 3.00f, 0.18f), 0.85f) },
                { "Ours/Houses/TubeHouseH", ("Ours/Street/Signs/SignTiemVang", new Vector3(0f, 3.05f, 0.18f), 1f) },
                { "Ours/Houses/EateryFrontA", ("Ours/Street/Signs/SignComTam", new Vector3(0f, 2.90f, 0.18f), 1f) },   // build_eatery_street.py
                // Over the painted boards and sign bands of the level streets' houses (RawAssets/Houses/build_*_street.py,
                // build_office_blocks.py): the board's back on their face, its bottom on their bottom edge.
                { "Ours/Houses/OfficeBlockA", ("Ours/Street/Signs/SignNhaThuocAnTam", new Vector3(0f, 3.52f, 0.34f), 0.9f) },
                { "Ours/Houses/OfficeBlockB", ("Ours/Street/Signs/SignNganHang", new Vector3(0f, 3.32f, 0.34f), 0.9f) },
                { "Ours/Houses/OfficeBlockC", ("Ours/Street/Signs/SignBaoHiem", new Vector3(0f, 3.52f, 0.34f), 0.9f) },
                { "Ours/Houses/GlassShopFront", ("Ours/Street/Signs/SignDienThoai", new Vector3(0f, 5.2f, 0.34f), 0.9f) },
                { "Ours/Houses/EateryFrontB", ("Ours/Street/Signs/SignQuanOc", new Vector3(0f, 3.05f, 0.25f), 0.7f) },
                { "Ours/Houses/CafeHouseA", ("Ours/Street/Signs/SignCaPheMoc", new Vector3(0f, 2.85f, 0.25f), 0.7f) },
                { "Ours/Houses/CafeHouseB", ("Ours/Street/Signs/SignTraSen", new Vector3(0f, 2.95f, 0.25f), 0.7f) },
                { "Ours/Houses/BoutiqueFront", ("Ours/Street/Signs/SignThoiTrang", new Vector3(0f, 3.15f, 0.23f), 0.6f) },
                // build_colonial_street.py: the café's painted board, flat on the wall over its open front
                { "Ours/Houses/ColonialShophouseB", ("Ours/Street/Signs/PaintedSignBoard", new Vector3(0f, 3.0f, 0.12f), 1f) },
            };
        // The left side is a canal side (RawAssets/Street/build_river_kit.py): a promenade, a railing, the bank and the
        // water, and across it the far bank's row of tube houses, the far-view versions of A–H (build_far_houses.py).
        private static readonly string[] FarHouses = {
            "Ours/Houses/FarHouseA", "Ours/Houses/FarHouseB", "Ours/Houses/FarHouseC", "Ours/Houses/FarHouseD",
            "Ours/Houses/FarHouseE", "Ours/Houses/FarHouseF", "Ours/Houses/FarHouseG", "Ours/Houses/FarHouseH",
        };
        private const float FarFacadeX = -44f;      // behind the far bank's quay
        private const string WaterMaterial = "Assets/Art/Materials/Water.mat";
        private const float WaterY = -1.2f;
        private static readonly string[] Boats = { "Ours/Street/BoatSampanA", "Ours/Street/BoatSampanB" };
        private static readonly string[] Hyacinths = { "Ours/Street/WaterHyacinthA", "Ours/Street/WaterHyacinthB" };
        private const int TriangleBudget = 25000;   // per segment (Docs/art_direction.md §6)
        private const int FarBlockTriangles = 500;  // the heaviest far-side house
        private const int ShopFrontEstimate = 2000; // the heaviest shop front (café: awning, table, stools, two people)
        private const int LaterReserve = 2500;     // the trees and the vendor come after the far side
        private const int OptionalEstimate = 800;  // the heaviest dressing piece, with margin
        // Shelter spots: against the house fronts, under the balconies and tarps, where nothing low stands already.
        private const float ShelterX = 7.45f;
        private const float ShelterSpacing = 1.5f;   // along the street; a poncho is about 1.1 m across
        private static readonly Vector3 ShelterSize = new Vector3(0.6f, 1.5f, 1.2f);   // the room a figure takes
        private const float OverheadY = 2.2f;   // a piece whose top is higher (tarp, stall roof, sign) leaves room under it
        // People who belong to any weather; the rain-only ones (newspaper, ponchos) stand at the shelter spots (SidewalkLife).
        private const string Vendor = "Ours/People/Ped01";
        private static readonly string[] Sitters = { "Ours/People/Ped02", "Ours/People/Ped08" };
        private static readonly string[] Standers = { "Ours/People/Ped03", "Ours/People/Ped07" };
        private const string SignMaterial = "Assets/Art/Materials/SignAtlas.mat";
        private const string SignTexture = "Assets/Art/Textures/SignAtlas.png";
        private static readonly string[] BigTrees = { "Natures/Natures_Big Tree", "Natures/Natures_Big Tree", "Natures/Natures_Bush_01" };
        private static readonly string[] Awnings = { "Ours/Props/AwningTarpBlue", "Ours/Props/AwningTarpOrange" };
        private static readonly string[] Stools = { "Ours/Props/StoolPlasticRed", "Ours/Props/StoolPlasticRed", "Ours/Props/StoolPlasticBlue" };

        // Themes 6 and 7: the quiet residential street, by day and in the storm (RawAssets/Houses/build_villa_street.py).
        private static readonly string[] Villas = { "Ours/Houses/VillaA", "Ours/Houses/VillaB", "Ours/Houses/VillaC", "Ours/Houses/TubeHouseG" };
        private static readonly string[] LowFarHouses = { "Ours/Houses/FarLowHouseA", "Ours/Houses/FarLowHouseB", "Ours/Houses/FarHouseD" };

        // Level 1's street is the first one built; a level no theme names rides it too.
        private static readonly Theme[] Themes = {
            new Theme {
                Segments = new[] { ("SegmentA", 11), ("SegmentB", 23), ("SegmentC", 37), ("SegmentD", 41) },
                Levels = new[] { 1 },
                Buildings = ShophouseBuildings, FarSide = FarHouses, Trees = BigTrees,
            },
            // Level 2, the interview: a business street (RawAssets/Houses/build_office_blocks.py).
            new Theme {
                Segments = new[] { ("BusinessA", 61), ("BusinessB", 67), ("BusinessC", 71) },
                Levels = new[] { 2 },
                Buildings = new[] {
                    "Ours/Houses/OfficeBlockA", "Ours/Houses/OfficeBlockB", "Ours/Houses/OfficeBlockC",
                    "Ours/Houses/GlassShopFront", "Buildings/Building Sky_small_color03",
                },
                FarSide = new[] { "Ours/Houses/FarOfficeA", "Ours/Houses/FarOfficeB", "Ours/Houses/FarHouseB", "Ours/Houses/FarHouseF" },
                Trees = new[] { "Natures/Natures_Cube Tree", "Natures/Natures_Cube Tree", "Natures/Natures_Bush_01" },
                Homely = false, ShopFront = AddOfficeFront, Sidewalk = AddBusinessSidewalk,
            },
            // Level 3, the first date at sunset: the French colonial old quarter, the only street with no tube houses
            // (RawAssets/Houses/build_colonial_street.py; Docs/story_plan.md, level 3's theme brief). It rebuilds the
            // café street's segments under their names, so Level03Story keeps its references. The corner building, the
            // one landmark, opens the last segment; old trees line the curb and the promenade.
            new Theme {
                Segments = new[] { ("CafeA", 151), ("CafeB", 157), ("CafeC", 163) },
                Levels = new[] { 3 },
                Buildings = new[] { "Ours/Houses/ColonialShophouseA", "Ours/Houses/ColonialShophouseB", "Ours/Houses/ColonialVilla" },
                Landmark = "Ours/Houses/ColonialCorner",
                FarSide = new[] { "Ours/Houses/FarLowHouseA", "Ours/Houses/FarLowHouseB" },
                Trees = new[] { "Ours/Props/OldStreetTree" },
                Homely = false, Flags = false, ShopFront = AddColonialFront, Sidewalk = AddColonialSidewalk,
            },
            // Level 4, rush hour home: a market street, stalls under tarps, a hẻm gate every few houses
            // (RawAssets/Houses/build_market_street.py). Its gates are its alleys: both rows stand shoulder to shoulder.
            new Theme {
                Segments = new[] { ("MarketA", 89), ("MarketB", 97), ("MarketC", 101) },
                Levels = new[] { 4 },
                // The open-fronted café houses (~600 triangles) between the signed tube houses (~1,400): a row of tube
                // houses alone leaves no budget for the stalls, which are what makes it a market.
                Buildings = new[] {
                    "Ours/Houses/TubeHouseE", "Ours/Houses/TubeHouseF", "Ours/Houses/TubeHouseG", "Ours/Houses/TubeHouseH",
                    "Ours/Houses/CafeHouseA", "Ours/Houses/CafeHouseB", "Ours/Houses/HemGateSmall",
                },
                FarSide = FarHouses, Trees = BigTrees, AlleyChance = 0.0,
                ShopFront = AddMarketFront, ShopFrontCost = 500, Sidewalk = AddMarketSidewalk,
            },
            // Level 5, the birthday at noon: eateries under long tarps, plastic tables in rows (build_eatery_street.py).
            new Theme {
                Segments = new[] { ("EateryA", 103), ("EateryB", 107), ("EateryC", 109) },
                Levels = new[] { 5 },
                Buildings = new[] {
                    "Ours/Houses/EateryFrontA", "Ours/Houses/EateryFrontB", "Ours/Houses/TubeHouseE",
                    "Ours/Houses/TubeHouseC", "Ours/Houses/TubeHouseG",
                },
                FarSide = FarHouses, Trees = BigTrees,
                ShopFront = AddEateryFront, ShopFrontCost = 500, Sidewalk = AddEaterySidewalk,
            },
            // Level 6, picking Lan up at dusk: two-storey houses behind walls and gates, one grocery, trees on both
            // sides, low houses across the canal (build_villa_street.py). Theme 7 will reuse its houses.
            new Theme {
                Segments = new[] { ("ResidentialA", 113), ("ResidentialB", 127), ("ResidentialC", 131) },
                Levels = new[] { 6 },
                Buildings = Villas, FarSide = LowFarHouses,
                Trees = new[] { "Natures/Natures_Big Tree", "Ours/Props/StreetTree", "Ours/Props/StreetTree" },
                Homely = false, Flags = false, ShopFront = AddVillaFront, Sidewalk = AddResidentialSidewalk,
            },
            // Level 7, the storm at night: theme 6's houses (PaletteNight lights their windows), bent trees, branches
            // down, a bag blown along, water standing in the gutter (RawAssets/Props/build_storm_dressing.py).
            new Theme {
                Segments = new[] { ("StormA", 137), ("StormB", 139), ("StormC", 149) },
                Levels = new[] { 7 },
                Buildings = Villas, FarSide = LowFarHouses,
                Trees = new[] { "Natures/Natures_Big Tree" },   // the bent trees come with the sidewalk: they all lean one way
                Homely = false, Flags = false, ShopFront = AddVillaFront, Sidewalk = AddStormSidewalk,
            },
        };
        private const string StoryFolder = "Assets/Data/Levels/Story";
        private static Theme _theme;   // the one being built

        private sealed class Batch {
            public readonly Dictionary<Material, List<CombineInstance>> ByMaterial = new Dictionary<Material, List<CombineInstance>>();
            public int Triangles;   // running count, to keep a segment inside its budget
            public bool KeepGapClear;   // the end segment's decoration: nothing on the curb side inside the gap
            public readonly List<Bounds> Ground = new List<Bounds>();   // the low pieces on the curb side, where nobody can shelter
        }

        [MenuItem("It Rained/Art/Build Street Segments")]
        public static void BuildAll() {
            ConfigureKitImport();
            if (!AssetDatabase.IsValidFolder(MeshFolder)) {
                AssetDatabase.CreateFolder(KitFolder, "Segments");
            }
            foreach (Theme theme in Themes) {
                for (int i = 0; i < theme.Segments.Length; i++) {
                    Build(theme, theme.Segments[i].Name, theme.Segments[i].Seed, gap: false, crosswalk: i == 2,
                        landmark: i == theme.Segments.Length - 1);
                }
            }
            Build(Themes[0], EndSegment, EndSeed, gap: true, crosswalk: false);   // shared: the destination set makes each ending
            AssignStreets();
            AssetDatabase.SaveAssets();
        }

        /// <summary>Gives every level's story the segments of its theme (LevelStory.StreetSegments).</summary>
        [MenuItem("It Rained/Art/Assign Level Streets")]
        public static void AssignStreets() {
            foreach (Theme theme in Themes) {
                Transform[] segments = System.Array.ConvertAll(theme.Segments,
                    segment => AssetDatabase.LoadAssetAtPath<Transform>($"{PrefabFolder}/{segment.Name}.prefab"));
                Debug.Assert(System.Array.TrueForAll(segments, segment => segment != null), "build the street segments first");
                foreach (int level in theme.Levels) {
                    var story = AssetDatabase.LoadAssetAtPath<ItRained.Core.LevelStory>($"{StoryFolder}/Level{level:00}Story.asset");
                    story.ConfigureStreet(segments);
                    EditorUtility.SetDirty(story);
                }
            }
            AssetDatabase.SaveAssets();
        }

        private static void ConfigureKitImport() {
            // the street's own models only: the characters and destination sets keep their import settings
            string[] folders = { KitFolder, $"{ModelFolder}/Houses", $"{ModelFolder}/Props", $"{ModelFolder}/People" };
            foreach (string guid in AssetDatabase.FindAssets("t:Model", folders)) {
                var importer = (ModelImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                if (importer.materialImportMode == ModelImporterMaterialImportMode.None && !importer.importAnimation) {
                    continue;
                }
                importer.materialImportMode = ModelImporterMaterialImportMode.None;
                importer.importAnimation = false;
                importer.animationType = ModelImporterAnimationType.None;
                importer.importCameras = false;
                importer.importLights = false;
                importer.SaveAndReimport();
            }
        }

        private static void Build(Theme theme, string name, int seed, bool gap, bool crosswalk, bool landmark = false) {
            _theme = theme;
            var random = new System.Random(seed);
            var road = new Batch();
            var decoration = new Batch { KeepGapClear = gap };
            var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);

            AddKit(road, "RoadSegment", Vector3.zero, palette);
            for (float z = 0f; z < Length; z += 10f) {   // the pack's 3 m sidewalk, 10 m tiles
                AddPrefab(road, "Roads/Road Sidewalk", 0f, b => new Vector3(SidewalkX - b.min.x, -b.max.y + 0.15f, z - b.min.z));
                AddPrefab(road, "Roads/Road Sidewalk", 180f, b => new Vector3(-SidewalkX - b.max.x, -b.max.y + 0.15f, z - b.min.z));
            }
            AddKit(decoration, "RiverBank", Vector3.zero, palette);
            AddKit(decoration, "RiverRailing", Vector3.zero, palette);
            AddKit(decoration, "RiverWater", Vector3.zero, AssetDatabase.LoadAssetAtPath<Material>(WaterMaterial));
            foreach (float z in PoleZ) {
                if (gap && z >= ClearStart && z <= ClearEnd) {
                    continue;
                }
                AddKit(decoration, "PowerPole", new Vector3(PoleX, 0f, z), palette);
                AddKit(decoration, "WireBundle", new Vector3(PoleX, 0f, z), palette);
            }

            // Shopfronts face +Z in the pack; turned -90° they face the road (-X), their width runs along the street.
            var houses = new List<(float Start, float Width, bool TubeHouse)>();
            int last = -1;
            string first = landmark ? theme.Landmark : null;
            float cursor = first != null ? SideStreet : 0f;
            while (cursor < Length) {
                int pick = -1;
                string building = first;
                first = null;
                if (building == null) {
                    do {
                        pick = random.Next(theme.Buildings.Length);
                    } while (pick == last);
                    building = theme.Buildings[pick];
                }
                float width = Size(building, -90f).z;
                if (gap && cursor < GapEnd && cursor + width > GapStart) {
                    cursor = GapEnd;   // the destination set stands here
                    continue;
                }
                if (cursor + width > Length + 1f) {
                    if (Length - cursor < 7f) {
                        break;   // what is left becomes a hẻm, a narrow alley
                    }
                    continue;
                }
                float start = cursor;
                bool tubeHouse = building.StartsWith("Ours/Houses/");
                // tube houses: facade (pivot) on the back edge of the sidewalk; pack shops: their front bound there
                AddPrefab(decoration, building, -90f, tubeHouse
                    ? (System.Func<Bounds, Vector3>)(b => new Vector3(FacadeX, 0f, start + width / 2f))
                    : b => new Vector3(FacadeX + 0.2f - b.min.x, -b.min.y, start - b.min.z));
                if (HouseSigns.TryGetValue(building, out var sign)) {
                    // the mount is in the house's own space (facade faces +Z); the house is turned -90° onto the street
                    Vector3 mount = Quaternion.Euler(0f, -90f, 0f) * sign.Mount;
                    AddPrefab(decoration, sign.Sign, -90f, b => new Vector3(FacadeX, 0f, start + width / 2f) + mount, sign.Scale);
                }
                houses.Add((start, width, tubeHouse));
                last = pick;
                cursor += width + (random.NextDouble() < theme.AlleyChance ? 1.5f : 0f);   // now and then a hẻm between houses
            }

            var lamps = new List<Vector3>();
            foreach (float z in StreetLightZ) {
                AddPrefab(decoration, "Props/Props_Street Light", StreetLightYaw, b => {
                    var at = new Vector3(PoleX - b.center.x, 0.15f - b.min.y, z - b.center.z);
                    lamps.Add(new Vector3(at.x + b.min.x + 0.4f, at.y + b.max.y - 0.3f, z));   // under the head, at the arm's end
                    return at;
                });
            }

            // The far bank: tube houses turned +90° so their fronts face the canal (+X), now and then a hẻm between them.
            int lastFar = -1;
            for (float farCursor = 0f; farCursor < Length;) {
                int pick;
                do {
                    pick = random.Next(theme.FarSide.Length);
                } while (pick == lastFar);
                float width = Size(theme.FarSide[pick], 90f).z;
                if (farCursor + width > Length + 1f || decoration.Triangles + FarBlockTriangles + LaterReserve > TriangleBudget) {   // the far row before the dressing: it is seen more
                    break;
                }
                float centre = farCursor + width / 2f;
                AddPrefab(decoration, theme.FarSide[pick], 90f, b => new Vector3(FarFacadeX, 0f, centre));
                if (HouseSigns.TryGetValue(theme.FarSide[pick].Replace("FarHouse", "TubeHouse"), out var sign)) {
                    Vector3 mount = Quaternion.Euler(0f, 90f, 0f) * sign.Mount;
                    AddPrefab(decoration, sign.Sign, 90f, b => new Vector3(FarFacadeX, 0f, centre) + mount, sign.Scale);
                }
                lastFar = pick;
                farCursor += width + (random.NextDouble() < theme.AlleyChance ? 1.5f : 0f);
            }

            // On the water: a moored sampan now and then near our bank, hyacinth drifting anywhere.
            if (random.NextDouble() < 0.6) {
                float z = 5f + (float)random.NextDouble() * 40f;
                AddPrefab(decoration, Boats[random.Next(Boats.Length)], random.NextDouble() < 0.5 ? 0f : 180f,
                    b => new Vector3(-12.5f, WaterY, z));
            }
            for (int i = 0, clumps = 1 + random.Next(3); i < clumps; i++) {
                var spot = new Vector3(-12f - (float)random.NextDouble() * 25f, WaterY, (float)random.NextDouble() * Length);
                AddPrefab(decoration, Hyacinths[random.Next(Hyacinths.Length)], random.Next(360), b => spot);
            }

            // Both rows of houses stand first; the shop fronts, then the dressing, fill what budget is left.
            foreach (var (start, width, tubeHouse) in houses) {
                float centre = start + width / 2f;
                bool room = decoration.Triangles + theme.ShopFrontCost + LaterReserve <= TriangleBudget;
                if (room && Mathf.Abs(centre - 25f) > 3f && centre > 3f && centre < Length - 3f) {
                    theme.ShopFront(decoration, random, start, width, tubeHouse);
                }
            }
            theme.Sidewalk?.Invoke(decoration, random);
            Dress(seed, crosswalk, road, decoration, houses);

            // A vendor squats at the curb now and then, baskets on the ground.
            if (random.NextDouble() < 0.5 && theme.Homely) {
                float z = 8f + (float)random.NextDouble() * 30f;
                AddPrefab(decoration, Vendor, -90f, b => new Vector3(5.6f - b.center.x, 0.15f - b.min.y, z - b.center.z));
            }
            for (float z = 4f + (float)random.NextDouble() * 4f; z < Length - 2f; z += 9f + (float)random.NextDouble() * 5f) {
                string tree = theme.Trees[random.Next(theme.Trees.Length)];
                float zz = z;
                AddPrefab(decoration, tree, random.Next(4) * 90f, b => new Vector3(TreeX - b.center.x, -b.min.y, zz - b.center.z));
            }

            var root = new GameObject(name);
            AddShelter(root, decoration, houses, gap);
            Part(root, "Road", Merge($"{name}_Road", road, out Material[] roadMaterials), roadMaterials, 0, false);
            Part(root, "Decoration", Merge($"{name}_Decoration", decoration, out Material[] decorationMaterials), decorationMaterials,
                LayerMask.NameToLayer("Decoration"), true);
            foreach (Vector3 head in lamps) {
                var lamp = new GameObject("LampLight").AddComponent<Light>();
                lamp.transform.SetParent(root.transform, false);
                lamp.transform.localPosition = head;
                lamp.type = LightType.Point;
                lamp.color = LampColor;
                lamp.range = LampRange;
                lamp.intensity = LampIntensity;
                lamp.shadows = LightShadows.None;
                lamp.enabled = false;
            }
            Debug.Assert(decoration.Triangles <= TriangleBudget, $"{name}: {decoration.Triangles} triangles, over {TriangleBudget}");
            PrefabUtility.SaveAsPrefabAsset(root, $"{PrefabFolder}/{name}.prefab");
            Object.DestroyImmediate(root);
        }

        /// <summary>
        /// The lived-in layer (RawAssets/Props/build_street_dressing.py): flags and lanterns on the houses, A-frames, trash
        /// and power boxes on the sidewalk, wire knots on the poles, manholes and drains in the road, planters on the median.
        /// Its own random, so adding dressing never reshuffles the houses and people already laid out.
        /// </summary>
        private static void Dress(int seed, bool crosswalk, Batch road, Batch decoration, List<(float Start, float Width, bool TubeHouse)> houses) {
            var random = new System.Random(seed + 1000);
            const string kit = "Ours/Props/Dressing/";
            // Most visible first, so a full segment drops the small clutter rather than the planters and flags.
            // The median's grass strip: two flowering planters per segment, between the kerb and the trees.
            foreach (var (start, width, tubeHouse) in houses) {
                float centre = start + width / 2f;
                var facade = new Vector3(FacadeX, 0f, centre);
                Vector3 OnHouse(Vector3 local) => facade + Quaternion.Euler(0f, -90f, 0f) * local;   // house space: facade faces +Z
                if (tubeHouse && _theme.Flags && random.NextDouble() < 0.3) {   // a flag on a bracket by the first balcony
                    Vector3 mount = OnHouse(new Vector3((random.NextDouble() < 0.5 ? -1f : 1f) * (width / 2f - 0.4f), 5.2f, 0.05f));
                    Optional(decoration, kit + "FlagVietnam", -90f, b => mount);
                }
                if (_theme.Homely && tubeHouse && width >= 4f && random.NextDouble() < 0.25) {   // lanterns strung under the first balcony
                    Vector3 hook = OnHouse(new Vector3(-2f, 4.35f, 0.25f));
                    Optional(decoration, kit + "LanternString", -90f, b => hook);
                }
                if (random.NextDouble() < 0.2) {
                    Optional(decoration, kit + "AFrameSign", -90f + (float)random.NextDouble() * 30f - 15f,
                        b => new Vector3(6.3f - b.center.x, 0.15f - b.min.y, start + 0.7f - b.center.z));
                }
            }
            foreach (float z in PoleZ) {
                Optional(decoration, kit + "PowerBox", -90f, b => new Vector3(5.9f - b.center.x, 0.15f - b.min.y, z + 0.9f - b.center.z));
                Optional(decoration, kit + "HangingWireKnot", random.Next(360), b => new Vector3(PoleX, 8.3f, z));
            }
            int bags = 1 + random.Next(2);
            for (int i = 0; i < bags; i++) {
                float z = 5f + (float)random.NextDouble() * 15f + i * 20f;
                if (!_theme.Homely) {
                    continue;   // a business street is swept
                }
                Optional(decoration, kit + "TrashBags", random.Next(360), b => new Vector3(5.5f - b.center.x, 0.15f - b.min.y, z - b.center.z));
            }
            if (random.NextDouble() < 0.4) {
                float z = 10f + (float)random.NextDouble() * 30f;
                Optional(decoration, kit + "MotorbikeParkingSign", -90f, b => new Vector3(7.4f - b.center.x, 0.15f - b.min.y, z - b.center.z));
            }

            // In the road: flush with the asphalt, on the Road part so the mirrors see them too.
            int covers = 1 + random.Next(2);
            for (int i = 0; i < covers; i++) {
                float x = new[] { -3f, 0f, 3f }[random.Next(3)];
                float z = 6f + (float)random.NextDouble() * 38f;
                AddPrefab(road, kit + "ManholeCover", 0f, b => new Vector3(x - b.center.x, -b.min.y + 0.002f, z - b.center.z));
            }
            for (float z = 6f; z < Length; z += 12.5f) {
                float zz = z;
                AddPrefab(road, kit + "DrainGrate", 90f, b => new Vector3(4.45f - b.center.x, -b.min.y + 0.002f, zz - b.center.z));
            }
            if (crosswalk) {   // one crossing on a street's whole loop of segments is plenty
                AddPrefab(road, kit + "Crosswalk", 0f, b => new Vector3(-b.center.x, -b.min.y + 0.002f, 40f - b.center.z));
            }
        }

        /// <summary>
        /// Where SidewalkLife's rain-only people may stand: spots along each house front with nothing low in the way,
        /// none in the end segment's clear stretch (the destination set's).
        /// </summary>
        private static void AddShelter(GameObject root, Batch decoration, List<(float Start, float Width, bool TubeHouse)> houses, bool gap) {
            var shelter = new GameObject("Shelter").transform;
            shelter.SetParent(root.transform, false);
            foreach (var (start, width, _) in houses) {
                for (float z = start + ShelterSpacing / 2f; z <= start + width - ShelterSpacing / 2f; z += ShelterSpacing) {
                    var room = new Bounds(new Vector3(ShelterX, 0.15f + ShelterSize.y / 2f, z), ShelterSize);
                    if ((gap && z >= ClearStart && z <= ClearEnd) || decoration.Ground.Exists(room.Intersects)) {
                        continue;
                    }
                    var spot = new GameObject("Spot").transform;
                    spot.SetParent(shelter, false);
                    spot.localPosition = new Vector3(ShelterX, 0.15f, z);
                }
            }
        }

        /// <summary>A dressing piece, skipped once the segment is near its budget (the trees and vendor keep their reserve).</summary>
        private static void Optional(Batch into, string prefab, float yaw, System.Func<Bounds, Vector3> place) {
            if (into.Triangles + OptionalEstimate + LaterReserve > TriangleBudget) {
                return;
            }
            AddPrefab(into, prefab, yaw, place);
        }

        /// <summary>The sidewalk in front of one building: a café under a tarp, a food cart, parked bikes or pots.</summary>
        private static void AddShopFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            float centre = start + width / 2f;
            double roll = random.NextDouble();
            if (tubeHouse && roll < 0.4) {   // a sidewalk café: tarp awning, low table, plastic stools
                AddPrefab(decoration, Awnings[random.Next(Awnings.Length)], -90f, b => new Vector3(FacadeX, 0.15f, centre));
                AddPrefab(decoration, "Ours/Props/TableLowMetal", random.Next(4) * 90f, b => new Vector3(6.6f - b.center.x, 0.15f - b.min.y, centre - b.center.z));
                int stools = 2 + random.Next(3);
                for (int i = 0; i < stools; i++) {
                    float angle = (i + (float)random.NextDouble() * 0.3f) * Mathf.PI * 2f / stools;
                    var spot = new Vector3(6.6f + Mathf.Cos(angle) * 0.6f, 0.15f, centre + Mathf.Sin(angle) * 0.6f);
                    if (i == 0 && random.NextDouble() < 0.6) {   // someone sits at the table: the figure brings its own stool
                        AddPrefab(decoration, Sitters[random.Next(Sitters.Length)], -90f + (float)random.NextDouble() * 60f - 30f,
                            b => spot - new Vector3(b.center.x, b.min.y, b.center.z));
                        continue;
                    }
                    AddPrefab(decoration, Stools[random.Next(Stools.Length)], random.Next(360), b => spot - new Vector3(b.center.x, b.min.y, b.center.z));
                }
                if (random.NextDouble() < 0.35) {   // someone standing under the awning
                    float z = centre + 1.2f;
                    AddPrefab(decoration, Standers[random.Next(Standers.Length)], -90f, b => new Vector3(7.4f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
            else if (roll < 0.55) {
                if (tubeHouse && random.NextDouble() < 0.5) {
                    AddPrefab(decoration, Awnings[random.Next(Awnings.Length)], -90f, b => new Vector3(FacadeX, 0.15f, centre));
                }
                AddPrefab(decoration, "Ours/Props/FoodCart", 90f, b => new Vector3(6.3f - b.center.x, 0.15f - b.min.y, centre - b.center.z));
            }
            else if (roll < 0.8) {   // parked nose-out toward the road, side by side
                int bikes = 1 + random.Next(width > 4f ? 3 : 2);
                for (int i = 0; i < bikes; i++) {
                    float z = start + 0.8f + i * 0.9f;
                    AddPrefab(decoration, "Ours/Props/ParkedMotorbike", 0f, b => new Vector3(6.9f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
            if (random.NextDouble() < 0.35) {
                string pot = random.NextDouble() < 0.5 ? "Ours/Props/PlantPotLarge" : "Ours/Props/PlantPotSmall";
                AddPrefab(decoration, pot, 0f, b => new Vector3(FacadeX - 0.4f - b.center.x, 0.15f - b.min.y, start + width - 0.5f - b.center.z));
            }
        }

        /// <summary>In front of an office: planters by the door, a bench, or staff bikes parked in a row.</summary>
        private static void AddOfficeFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            float centre = start + width / 2f;
            double roll = random.NextDouble();
            if (roll < 0.45) {
                foreach (float side in new[] { -1f, 1f }) {
                    float z = centre + side * (width / 2f - 1.2f);
                    AddPrefab(decoration, "Ours/Props/PlanterBox", 90f, b => new Vector3(7.3f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
            else if (roll < 0.7) {   // facing the road
                AddPrefab(decoration, "Ours/Props/Bench", -90f, b => new Vector3(7.2f - b.center.x, 0.15f - b.min.y, centre + 1.6f - b.center.z));
            }
            else if (roll < 0.85) {
                int bikes = 2 + random.Next(3);
                for (int i = 0; i < bikes; i++) {
                    float z = start + 0.8f + i * 0.9f;
                    AddPrefab(decoration, "Ours/Props/ParkedMotorbike", 0f, b => new Vector3(6.9f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
        }

        /// <summary>A bus shelter at the curb on some segments, and benches on the promenade facing the canal.</summary>
        private static void AddBusinessSidewalk(Batch decoration, System.Random random) {
            if (random.NextDouble() < 0.5) {   // between the poles (0, 25) and the lamps (12.5, 37.5), open toward the road
                float z = new[] { 6.5f, 18.5f, 31.5f, 43.5f }[random.Next(4)];
                AddPrefab(decoration, "Ours/Props/BusShelter", -90f, b => new Vector3(6.1f - b.center.x, 0.15f - b.min.y, z - b.center.z));
            }
            for (float z = 10f + (float)random.NextDouble() * 6f; z < Length - 4f; z += 16f + (float)random.NextDouble() * 6f) {
                float zz = z;
                AddPrefab(decoration, "Ours/Props/Bench", -90f, b => new Vector3(-5.9f - b.center.x, 0.15f - b.min.y, zz - b.center.z));
            }
        }

        /// <summary>
        /// In front of a colonial house: string lights under its first-floor balcony, café tables or a flower stand, a
        /// pot. Told apart by width (build_colonial_street.py prints it): shophouses A 6.2 m and B 7.1 m, the corner
        /// 8.5 m, the villa 9.2 m, which stands behind its own wall and gate: a pot by the wall at most.
        /// </summary>
        private static void AddColonialFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            float centre = start + width / 2f;
            if (width > 8.8f) {
                if (random.NextDouble() < 0.4) {
                    AddPrefab(decoration, "Ours/Props/PlantPotLarge", 0f, b => new Vector3(FacadeX - 0.4f - b.center.x, 0.15f - b.min.y, start + 0.5f - b.center.z));
                }
                return;
            }
            if (random.NextDouble() < 0.7) {   // under the balcony slab (3.84 m), clear of its consoles; 4 m long
                // the corner's: along its flat front, clear of the rounded corner at its start
                float from = centre - 2f + (width > 8f ? 1f : 0f);
                AddPrefab(decoration, "Ours/Props/StringLights", -90f, b => new Vector3(FacadeX - 0.8f, 3.7f, from));
            }
            double roll = random.NextDouble();
            if (roll < 0.6) {   // chairs along the street, clear of the curb trees' roots
                int sets = width >= 7f ? 2 : 1;
                for (int i = 0; i < sets; i++) {
                    float z = centre + (sets == 1 ? 0f : (i - 0.5f) * 2.4f);
                    AddPrefab(decoration, "Ours/Props/CafeChairSet", 90f, b => new Vector3(6.9f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
            else if (roll < 0.8) {   // beside the door, facing the road, clear of the pilaster bases
                AddPrefab(decoration, "Ours/Props/FlowerStand", -90f,
                    b => new Vector3(FacadeX - 0.3f - b.max.x, 0.15f - b.min.y, start + 1.2f - b.center.z));
            }
            if (random.NextDouble() < 0.5) {
                string pot = random.NextDouble() < 0.5 ? "Ours/Props/PlantPotLarge" : "Ours/Props/PlantPotSmall";
                AddPrefab(decoration, pot, 0f, b => new Vector3(FacadeX - 0.55f - b.center.x, 0.15f - b.min.y, start + width - 0.6f - b.center.z));
            }
        }

        /// <summary>
        /// The old quarter's sidewalk: old trees in a row along the curb, between the poles and the lamps (placed by
        /// their trunks, turned only end for end: the canopy is narrower across the sidewalk), then the promenade.
        /// </summary>
        private static void AddColonialSidewalk(Batch decoration, System.Random random) {
            foreach (float z in new[] { 6.25f, 18.75f, 31.25f, 43.75f }) {
                Optional(decoration, "Ours/Props/OldStreetTree", random.NextDouble() < 0.5 ? 0f : 180f, b => new Vector3(5.7f, 0.15f, z));
            }
            AddPromenade(decoration, random);
        }

        /// <summary>The promenade on a date: lamp posts along the railing and benches between them, facing the canal.</summary>
        private static void AddPromenade(Batch decoration, System.Random random) {
            for (float z = 6f; z < Length; z += 12.5f) {
                float zz = z;
                AddPrefab(decoration, "Ours/Props/PromenadeLamp", 0f, b => new Vector3(-5.3f - b.center.x, 0.15f - b.min.y, zz - b.center.z));
            }
            foreach (float z in new[] { 12.5f, 37.5f }) {
                if (random.NextDouble() < 0.75) {
                    AddPrefab(decoration, "Ours/Props/Bench", -90f, b => new Vector3(-5.9f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
        }

        /// <summary>
        /// In front of a market house: a fruit or vegetable stall, crates against the wall. No parked bikes: at 1,200
        /// triangles each they would crowd the stalls out of the segment's budget.
        /// </summary>
        private static void AddMarketFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            if (width < 3f) {
                return;   // the hẻm gate: its mouth stays open
            }
            float centre = start + width / 2f;
            bool stall = random.NextDouble() < 0.8;
            if (stall) {
                string kind = random.NextDouble() < 0.6 ? "Ours/Props/MarketStallA" : "Ours/Props/MarketStallB";
                AddPrefab(decoration, kind, -90f, b => new Vector3(6.5f - b.center.x, 0.15f - b.min.y, centre - b.center.z));
            }
            if (!stall || random.NextDouble() < 0.5) {
                AddPrefab(decoration, "Ours/Props/CrateStack", -90f + (float)random.NextDouble() * 20f - 10f,
                    b => new Vector3(FacadeX - 0.2f - b.max.x, 0.15f - b.min.y, start + 0.7f - b.center.z));
            }
        }

        /// <summary>A sugar-cane juice cart at the curb on some segments, between the poles and the lamps.</summary>
        private static void AddMarketSidewalk(Batch decoration, System.Random random) {
            if (random.NextDouble() < 0.6) {
                float z = new[] { 6.5f, 18.5f, 31.5f, 43.5f }[random.Next(4)];
                AddPrefab(decoration, "Ours/Props/CaneJuiceCart", -90f, b => new Vector3(5.75f - b.center.x, 0.15f - b.min.y, z - b.center.z));
            }
        }

        /// <summary>Under an eatery's long tarp: plastic tables in a row along the street, now and then the grill.</summary>
        private static void AddEateryFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            float centre = start + width / 2f;
            if (width >= 4f && random.NextDouble() < 0.75) {
                AddPrefab(decoration, "Ours/Props/TarpRoofLong", -90f, b => new Vector3(FacadeX, 0.15f, centre));
                for (float z = start + 1f; z < start + width - 0.5f; z += 1.7f) {
                    float zz = z;
                    AddPrefab(decoration, "Ours/Props/PlasticTableSet", random.Next(2) * 90f,
                        b => new Vector3(6.7f - b.center.x, 0.15f - b.min.y, zz - b.center.z));
                }
                if (random.NextDouble() < 0.5) {   // at the tarp's curb corner, where the smoke blows off
                    AddPrefab(decoration, "Ours/Props/Grill", 0f, b => new Vector3(6.0f - b.center.x, 0.15f - b.min.y, start + 0.4f - b.center.z));
                }
            }
            else if (random.NextDouble() < 0.5) {
                string pot = random.NextDouble() < 0.5 ? "Ours/Props/PlantPotLarge" : "Ours/Props/PlantPotSmall";
                AddPrefab(decoration, pot, 0f, b => new Vector3(FacadeX - 0.4f - b.center.x, 0.15f - b.min.y, start + width - 0.5f - b.center.z));
            }
        }

        /// <summary>A drinks cart at the curb on some segments, between the poles and the lamps.</summary>
        private static void AddEaterySidewalk(Batch decoration, System.Random random) {
            if (random.NextDouble() < 0.5) {
                float z = new[] { 6.5f, 18.5f, 31.5f, 43.5f }[random.Next(4)];
                AddPrefab(decoration, "Ours/Props/DrinkCart", -90f, b => new Vector3(5.75f - b.center.x, 0.15f - b.min.y, z - b.center.z));
            }
        }

        /// <summary>
        /// In front of a villa: now and then a pot by its wall (the villa brings its own gate and bougainvillea). The
        /// street's one grocery, a tube house, gets the usual shop front.
        /// </summary>
        private static void AddVillaFront(Batch decoration, System.Random random, float start, float width, bool tubeHouse) {
            if (width < 5f) {   // the villas are 5–7 m wide, TubeHouseG 3.5 m
                AddShopFront(decoration, random, start, width, tubeHouse);
                return;
            }
            if (random.NextDouble() < 0.4) {
                AddPrefab(decoration, "Ours/Props/PlantPotLarge", 0f, b => new Vector3(FacadeX - 0.4f - b.center.x, 0.15f - b.min.y, start + 0.5f - b.center.z));
            }
        }

        /// <summary>Street trees along the curb, between the poles and the lamps, and more along the promenade.</summary>
        private static void AddResidentialSidewalk(Batch decoration, System.Random random) {
            foreach (float z in new[] { 6.25f, 18.75f, 31.25f, 43.75f }) {
                if (random.NextDouble() < 0.8) {
                    AddPrefab(decoration, "Ours/Props/StreetTree", random.Next(4) * 90f, b => new Vector3(5.7f - b.center.x, 0.15f - b.min.y, z - b.center.z));
                }
            }
            for (float z = 2f + (float)random.NextDouble() * 6f; z < Length - 2f; z += 10f + (float)random.NextDouble() * 6f) {
                float zz = z;
                AddPrefab(decoration, "Ours/Props/StreetTree", random.Next(4) * 90f, b => new Vector3(-5.6f - b.center.x, 0.15f - b.min.y, zz - b.center.z));
            }
        }

        /// <summary>
        /// The storm: trees bent toward the canal on both sides (one wind, so all turned 180°: the models lean +X),
        /// branches down, a plastic bag, a stool knocked over, water standing along the kerb. Placed by their pivots.
        /// </summary>
        private static void AddStormSidewalk(Batch decoration, System.Random random) {
            const string kit = "Ours/Props/";
            foreach (float z in new[] { 6.25f, 18.75f, 31.25f, 43.75f }) {
                if (random.NextDouble() < 0.8) {
                    AddPrefab(decoration, kit + "TreeBent", 180f, b => new Vector3(5.7f, 0.15f, z));
                }
            }
            for (float z = 2f + (float)random.NextDouble() * 6f; z < Length - 2f; z += 9f + (float)random.NextDouble() * 6f) {
                float zz = z;
                AddPrefab(decoration, kit + "TreeBent", 180f, b => new Vector3(-5.6f, 0.15f, zz));
            }
            for (int i = 0, n = 1 + random.Next(2); i < n; i++) {
                float z = 5f + (float)random.NextDouble() * 40f;
                AddPrefab(decoration, kit + "FallenBranch", random.Next(360), b => new Vector3(6.4f, 0.15f, z));
            }
            if (random.NextDouble() < 0.5) {
                float z = 5f + (float)random.NextDouble() * 40f;
                AddPrefab(decoration, kit + "FallenBranch", random.Next(360), b => new Vector3(-6.0f, 0.15f, z));
            }
            for (int i = 0, n = 1 + random.Next(2); i < n; i++) {   // caught against the kerb or the railing
                float z = (float)random.NextDouble() * Length;
                float x = random.NextDouble() < 0.5 ? 5.1f : -7.5f;
                AddPrefab(decoration, kit + "PlasticBag", random.Next(360), b => new Vector3(x, 0.15f, z));
            }
            if (random.NextDouble() < 0.5) {
                float z = 5f + (float)random.NextDouble() * 40f;
                AddPrefab(decoration, kit + "StoolToppled", random.Next(360), b => new Vector3(7.1f, 0.15f, z));
            }
            for (int i = 0, n = 1 + random.Next(2); i < n; i++) {   // on the asphalt against the kerb (the model's +X edge)
                float z = 4f + (float)random.NextDouble() * 42f;
                AddPrefab(decoration, kit + "GutterFlood", 0f, b => new Vector3(4.45f, 0.002f, z));
            }
        }

        private static void AddKit(Batch into, string piece, Vector3 position, Material material) {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{KitFolder}/{piece}.fbx");
            Debug.Assert(mesh != null, $"missing kit piece {piece}; run RawAssets/Street/build_street_kit.py");
            Add(into, material, new CombineInstance { mesh = mesh, transform = Matrix4x4.Translate(position) });
        }

        private static Vector3 Size(string prefab, float yaw) {
            GameObject temp = Spawn(prefab, yaw);
            Vector3 size = Bounds(temp).size;
            Object.DestroyImmediate(temp);
            return size;
        }

        /// <summary>Places a pack prefab turned by yaw; place() gets its bounds at the origin and returns the offset.</summary>
        private static void AddPrefab(Batch into, string prefab, float yaw, System.Func<Bounds, Vector3> place, float scale = 1f) {
            GameObject temp = Spawn(prefab, yaw);
            temp.transform.localScale = Vector3.one * scale;
            temp.transform.position = place(Bounds(temp));
            Bounds placed = Bounds(temp);
            bool house = System.Array.IndexOf(_theme.Buildings, prefab) >= 0;
            float clearFrom = house ? GapStart : ClearStart, clearTo = house ? GapEnd : ClearEnd;
            if (into.KeepGapClear && placed.max.x > SidewalkX && placed.max.z > clearFrom && placed.min.z < clearTo) {
                Object.DestroyImmediate(temp);
                return;
            }
            if (placed.max.x > SidewalkX && placed.max.y < OverheadY) {
                into.Ground.Add(placed);
            }
            foreach (var renderer in temp.GetComponentsInChildren<MeshRenderer>()) {
                var mesh = renderer.GetComponent<MeshFilter>().sharedMesh;
                Material[] materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length && i < mesh.subMeshCount; i++) {
                    Add(into, materials[i], new CombineInstance { mesh = mesh, subMeshIndex = i, transform = renderer.localToWorldMatrix });
                }
            }
            Object.DestroyImmediate(temp);
        }

        private static GameObject Spawn(string prefab, float yaw) {
            bool ours = prefab.StartsWith("Ours/");
            string path = ours ? $"{ModelFolder}/{prefab.Substring(5)}.fbx" : $"{PackFolder}/{prefab}.prefab";
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            Debug.Assert(asset != null, ours ? $"missing {path}: run its RawAssets build script"
                : $"missing {prefab}: import SimplePoly City into Assets/ThirdParty/SimplePolyCity");
            var temp = Object.Instantiate(asset);
            temp.transform.SetPositionAndRotation(Vector3.zero, Quaternion.Euler(0f, yaw, 0f));
            if (ours) {
                var palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterial);
                foreach (var renderer in temp.GetComponentsInChildren<MeshRenderer>()) {
                    // sign boards: submesh 0 = the palette frame, submesh 1 = the face on the sign atlas (build_signs.py)
                    renderer.sharedMaterials = prefab.Contains("/Signs/") ? new[] { palette, SignAtlas() } : new[] { palette };
                }
            }
            return temp;
        }

        private static Material SignAtlas() {
            var material = AssetDatabase.LoadAssetAtPath<Material>(SignMaterial);
            if (material == null) {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(SignTexture));
                material.SetFloat("_Smoothness", 0.25f);
                material.enableInstancing = true;
                AssetDatabase.CreateAsset(material, SignMaterial);
            }
            return material;
        }

        private static Bounds Bounds(GameObject go) {
            var renderers = go.GetComponentsInChildren<Renderer>();
            Bounds bounds = renderers[0].bounds;
            foreach (var renderer in renderers) {
                bounds.Encapsulate(renderer.bounds);
            }
            return bounds;
        }

        private static void Add(Batch into, Material material, CombineInstance part) {
            if (!into.ByMaterial.TryGetValue(material, out var list)) {
                into.ByMaterial[material] = list = new List<CombineInstance>();
            }
            list.Add(part);
            into.Triangles += (int)part.mesh.GetIndexCount(part.subMeshIndex) / 3;
        }

        private static Mesh Merge(string name, Batch batch, out Material[] materials) {
            var groups = new List<CombineInstance>();
            var used = new List<Material>();
            var temps = new List<Mesh>();
            foreach (var pair in batch.ByMaterial) {
                var group = new Mesh { indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
                group.CombineMeshes(pair.Value.ToArray(), mergeSubMeshes: true, useMatrices: true);
                groups.Add(new CombineInstance { mesh = group, transform = Matrix4x4.identity });
                used.Add(pair.Key);
                temps.Add(group);
            }
            // Rebuild an existing asset in place: keeps its GUID for the prefab, and Clear() makes the GPU copy refresh
            // (CopySerialized left the old vertex buffer on screen with the new UVs).
            string path = $"{MeshFolder}/{name}.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            bool isNew = mesh == null;
            if (isNew) {
                mesh = new Mesh();
            }
            mesh.Clear();
            mesh.name = name;
            mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.CombineMeshes(groups.ToArray(), mergeSubMeshes: false, useMatrices: false);
            mesh.RecalculateBounds();
            temps.ForEach(Object.DestroyImmediate);
            materials = used.ToArray();
            if (isNew) {
                AssetDatabase.CreateAsset(mesh, path);
            }
            else {
                EditorUtility.SetDirty(mesh);
            }
            return mesh;
        }

        private static void Part(GameObject root, string name, Mesh mesh, Material[] materials, int layer, bool castShadows) {
            var part = new GameObject(name) { layer = layer };
            part.transform.SetParent(root.transform, false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = part.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = materials;
            renderer.shadowCastingMode = castShadows ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
