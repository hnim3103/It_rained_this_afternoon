using ItRained.Core;
using ItRained.Weather;
using UnityEditor;
using UnityEngine;

namespace ItRained.EditorTools {
    /// <summary>
    /// Applies Story v2 (Docs/story_plan.md, approved 2026-11-13; lines in §2a, intro monologues in §2b) to the level data:
    /// which LevelStory each level ends on, its title, intro and Minh's intro monologue, each story's light, and every
    /// scene's lines and card. It swaps references and
    /// writes only those fields, so the seeded and hand-tuned casts, poses, cut sets and streets stay. Safe to rerun.
    /// </summary>
    public static class StoryV2Applier {
        private const string LevelFolder = "Assets/Data/Levels";
        private const string StoryFolder = "Assets/Data/Levels/Story";
        private const string LightingFolder = "Assets/Data/Lighting";
        private const string ClearSky = "Assets/Art/Materials/SkyMorning.mat";
        private const string TwilightSky = "Assets/Art/Materials/SkyTwilight.mat";

        private sealed class Day {
            public string Story;   // the LevelStory asset this level ends on (story_plan.md, "Changes from v1")
            public string Light;   // a TimeOfDay asset in Data/Lighting
            public string Title;
            public string Intro;
            public string[] Monologue;   // Minh to himself on the intro card (§2b)
            public string Card = "";   // after the Victory lines, on black
            public (int Speaker, string Text)[] Victory, Late, Soaked, Embarrassed;   // speaker = cast index (the cut's cast in a cut)
        }

        // Levels 1 and 4 trade whole stories (and so streets): level 1 ends at the family house, level 4 at the office.
        private static readonly Day[] Week = {
            new Day {
                Story = "Level04Story", Light = "Morning", Title = "Sáng thứ Hai đi chợ",
                Intro = "Mẹ sai đi chợ sớm. Trời xanh trong, mà mẹ vẫn dặn đem theo áo mưa.",
                Monologue = new[] {
                    "Trời đất, mới bảy giờ sáng mà mẹ đã sai đi chợ rồi.",
                    "Rau, cà, nửa ký thịt… về trễ là cả nhà khỏi ăn sáng.",
                    "Trời xanh rờn vầy mà mẹ cứ bắt đem áo mưa. Thôi kệ, đem thì đem.",
                    "Về lẹ lẹ còn né nội, chứ nội hỏi chuyện đi làm hoài, mệt ghê." },
                // 0 Mẹ, 1 Bà nội
                Victory = new[] { (0, "Về rồi hả con! Đưa rau đây mẹ nấu liền, cả nhà đói meo rồi."),
                    (1, "Thằng Minh siêng ghê. Mà chừng nào con mới đi làm, hả con?"),
                    (1, "Rồi chừng nào mới dẫn bạn gái về cho nội coi mặt?"), (0, "Đó, nội hỏi kìa. Trả lời đi con.") },
                Card = "Điện thoại rung. Tin nhắn từ Tuấn:\n\n\"Ê Minh, tao gửi CV của mày qua Mây Xanh rồi nha.\nMai 1 giờ rưỡi phỏng vấn.\nĐừng có tới mà ướt như chuột lột đó!\"",
                Late = new[] { (0, "Đi chợ gì mà giờ này mới về hả con? Bữa sáng thành bữa trưa luôn rồi!"),
                    (1, "Thôi, nội ăn đỡ ổ bánh mì rồi. Nấu luôn bữa trưa đi."),
                    (0, "Ở nhà mà còn trễ vậy, mai mốt đi làm sao nổi con ơi.") },
                Soaked = new[] { (0, "Đứng đó! Nước nhỏ ướt hết cái nhà mẹ mới lau rồi kìa!"),
                    (0, "Mẹ dặn đem áo mưa rồi mà. Rau cũng ướt nhẹp luôn!"), (1, "Thôi, rau ướt rồi thì khỏi rửa, đỡ tốn nước.") },
                Embarrassed = new[] { (1, "Trời xanh trong vầy, mặc áo mưa chi vậy con?"), (1, "Hay trong nhà mình mưa mà nội không hay?"),
                    (0, "Mẹ dặn đem theo thôi, chứ có biểu mặc hoài đâu con!") },
            },
            new Day {
                Story = "Level02Story", Light = "Noon", Title = "Đi phỏng vấn",
                Intro = "Phỏng vấn lúc một giờ rưỡi. Ướt nhẹp mà bước vào sảnh là coi như xong.",
                Monologue = new[] {
                    "Một giờ rưỡi phỏng vấn ở Mây Xanh. Áo sơ mi ủi thẳng thớm rồi nè.",
                    "Thằng Tuấn dặn rồi: ướt như chuột lột mà bước vô là coi như xong.",
                    "Trưa nắng chang chang, chắc hông mưa đâu… mà trời Sài Gòn ai biết được.",
                    "Thấy mây là tấp vô mặc áo mưa liền. Lần này phải đậu." },
                // 0 Chị Thảo, 1 Chú bảo vệ, 2 Lễ tân; late: Thảo is absent
                Victory = new[] { (0, "Anh Minh phải không? Đúng giờ ghê!"), (1, "Mưa gió vậy mà khô re, được đó nghen."),
                    (0, "Mời anh vô. Studio game bên chị đang cần người gấp lắm.") },
                Card = "Tối đó, email từ CÔNG NGHỆ MÂY XANH:\n\n\"Chúc mừng anh Minh đã trúng tuyển vị trí lập trình viên tại him3107 studio.\nAnh bắt đầu làm việc lúc 8 giờ sáng thứ Năm.\nAnh Hùng, trưởng studio, sẽ đón anh.\"",
                Late = new[] { (1, "Chị Thảo phỏng vấn người khác rồi con ơi."),
                    (2, "Để em xin chị Thảo lịch khác cho anh, mà em không hứa trước được đâu ạ."),
                    (1, "Lần sau đi sớm. Trời Sài Gòn đâu có chờ ai.") },
                Soaked = new[] { (2, "Trời ơi, anh lau tạm đi ạ."), (0, "Ướt vầy mà ngồi phòng máy lạnh là cảm liền đó anh."),
                    (0, "Thôi, mình dời qua tuần sau nha.") },
                Embarrassed = new[] { (1, "Nắng chang chang mà mặc áo mưa đi phỏng vấn hả con? Cởi ra chú cầm cho."),
                    (0, "Cẩn thận vậy cũng tốt… mà hơi quá rồi đó anh.") },
            },
            new Day {
                Story = "Level03Story", Light = "Sunset", Title = "Đi hẹn hò",
                Intro = "Hẹn Lan sáu rưỡi ở quán cà phê phố cũ. Trùm áo mưa lúc trời tạnh là hết cơ hội.",
                Monologue = new[] {
                    "Sáu rưỡi hẹn Lan ở quán cà phê phố cũ. Thích người ta từ hồi năm nhất lận…",
                    "Có việc rồi mới dám rủ. Trễ hẹn bữa đầu là khỏi có bữa sau.",
                    "Trời tạnh mà trùm áo mưa vô là quê một cục. Lất phất thì ráng chịu đi Minh." },
                // 0 Lan, 1 Phục vụ
                Victory = new[] { (0, "Anh tới rồi! Em gọi sẵn hai ly cà phê sữa đá nè."),
                    (0, "Nghe Tuấn nói anh đậu phỏng vấn rồi hả? Chúc mừng nha!"), (0, "Vậy bữa nay anh bao em đó nha."),
                    (1, "Dạ, vậy em tính tiền bàn này cho anh nha.") },
                Late = new[] { (0, "Em đợi anh nửa tiếng rồi đó…"), (1, "Chị ấy kêu tới ly thứ ba rồi anh."),
                    (0, "Chưa đi làm mà đã trễ hẹn, mai mốt đi làm chắc em khỏi gặp anh luôn.") },
                Soaked = new[] { (0, "Trời ơi, ướt như chuột lột luôn! Khăn giấy nè anh."), (0, "Có áo mưa mà không chịu mặc hả anh?"),
                    (1, "Để em lấy thêm khăn cho anh nha.") },
                Embarrassed = new[] { (0, "Trời có mưa đâu anh… ha ha ha!"), (1, "Anh ơi, áo mưa để ngoài xe giùm em nha."),
                    (0, "Thôi cởi ra đi anh, người ta nhìn quá trời kìa.") },
            },
            new Day {
                Story = "Level01Story", Light = "Morning", Title = "Ngày đầu đi làm",
                Intro = "Ngày đầu đi làm, tám giờ đúng. Mà cả Sài Gòn cũng đang ra đường cùng lúc.",
                Monologue = new[] {
                    "Bảy giờ bốn mươi rồi! Tám giờ đúng là anh Hùng đứng chờ ở cửa.",
                    "Ngày đầu đi làm, mà nguyên Sài Gòn cũng ra đường y chang mình.",
                    "Làn ngoài chạy lẹ hơn, nhớ ngó gương. Thử việc mà trễ bữa đầu là toi." },
                // Victory: 0 Sếp Hùng at the door. The failures are said inside the office, to its cut cast:
                // late and embarrassed 0 Hùng, 1 Toàn, 2 Mai; soaked 0 Toàn, 1 Mai.
                Victory = new[] { (0, "Minh hả? Ngày đầu, mưa gió vậy mà tới đúng giờ."),
                    (0, "Được. Xứng đáng với mức lương thử việc 5 triệu!"), (0, "Vô đi, anh giới thiệu em với cả team.") },
                Late = new[] { (0, "Mấy giờ rồi hả? Ngày đầu đi làm mà trễ!"), (0, "Tháng này trừ lương. Thử việc mà vầy là khỏi thử luôn."),
                    (2, "Kẹt xe dữ lắm anh ơi, sáng nay em cũng xém trễ.") },
                Soaked = new[] { (0, "Ha ha! Minh bơi tới công ty hả em?"),
                    (1, "Trời ơi, ướt như chuột lột kìa! Ngày đầu ra mắt hoành tráng ghê."), (0, "Lau khô lẹ đi, sếp đang kiếm em đó.") },
                Embarrassed = new[] { (0, "Hôm nay công ty mình có bão riêng hả?"), (1, "Ha ha, lính mới cẩn thận ghê!"),
                    (0, "Cởi ra đi em. Áo mưa không phải đồng phục công ty đâu.") },
            },
            new Day {
                Story = "Level05Story", Light = "Afternoon", Title = "Cơn rào bất chợt",
                Intro = "Sinh nhật Tuấn ở quán nhậu. Trời chiều Sài Gòn đổi mặt nhanh hơn người yêu cũ.",
                Monologue = new[] {
                    "Tan ca rồi! Sinh nhật thằng Tuấn, nhờ nó mà mình có việc.",
                    "Bữa nay mình bao. Tới trễ là tụi nó phạt ba ly cho coi.",
                    "Chiều thứ Sáu trời đổi mặt lẹ hơn người yêu cũ. Mây kéo tới là mưa liền đó." },
                // 0 Tuấn, 1 Khoa, 2 Vy
                Victory = new[] { (0, "Tới rồi! Thằng nhờ tao mà có việc tới rồi tụi bây!"), (1, "Có lương rồi thì bữa nay mày bao nha!"),
                    (2, "Chúc mừng sinh nhật Tuấn, chúc mừng Minh có việc!"), (0, "Một trăm phần trăm! Dô dô dô!") },
                Late = new[] { (0, "Sinh nhật tao mà mày tới trễ? Phạt ba ly!"), (1, "Ba ly, không thương lượng!"),
                    (2, "Có lương rồi thì bao luôn bàn này chuộc lỗi đi ông.") },
                Soaked = new[] { (2, "Ướt hết rồi thì thôi, nhậu luôn! Dô!"), (1, "Mưa chiều thứ Sáu, ai mà né cho nổi."),
                    (0, "Ngồi xuống, làm ly cho ấm bụng cái đã!") },
                Embarrassed = new[] { (1, "Đứng yên đó! Để tụi tao chụp tấm hình."), (2, "Trời nắng mà mặc áo mưa, đăng nhóm lớp liền!"),
                    (0, "Quà sinh nhật tao đây hả? Một tấm ảnh dìm hàng!") },
            },
            new Day {
                Story = "Level06Story", Light = "Dusk", Title = "Đón người yêu",
                Intro = "Đón Lan lúc sáu giờ, ra mắt bố Lan lần đầu. Mây đen dọa hoài mà chẳng chịu mưa.",
                Monologue = new[] {
                    "Sáu giờ đón Lan, mà lần đầu ra mắt ba của Lan. Nghe nói ổng khó lắm.",
                    "Ướt nhẹp cũng chết, trùm áo mưa cũng chết. Bữa trước Lan cười cái áo mưa muốn xỉu.",
                    "Mây đen dọa nãy giờ mà hổng thấy mưa. Chắc lại hù nữa thôi… hông biết nữa." },
                // 0 Lan, 1 Bố Lan; late: Lan is absent
                Victory = new[] { (1, "Ừm. Đúng giờ. Nghe nói cháu mới đi làm hả?"), (0, "Dạ, ảnh làm bên studio game đó ba."),
                    (1, "Ừm. Chở con bé cẩn thận. Chín giờ phải về."), (0, "Đi thôi anh!") },
                Late = new[] { (1, "Sáu giờ là sáu giờ. Con bé vào nhà rồi."), (1, "Đi làm mà giờ giấc vầy, sếp cháu chịu nổi hả?") },
                Soaked = new[] { (1, "Lau đi. Ướt vầy sao chở con bé được."), (0, "Ba, để ảnh vô nhà thay áo cái đã."),
                    (1, "Ừm. Lần sau thấy mây là mặc áo mưa liền.") },
                Embarrassed = new[] { (0, "Trời có mưa đâu anh, lại cái áo mưa hôm bữa nữa hả?"),
                    (1, "Chưa mưa thì cởi ra. Mà cái áo đó cũng rách rồi."), (1, "Cầm cái của bác nè. Chừng nào mưa thiệt thì mặc.") },
            },
            new Day {
                Story = "Level07Story", Light = "Night", Title = "Bão về",
                Intro = "Bão về thật rồi. Chở Lan về ăn cơm Chủ nhật, cả nhà đang đợi.",
                Monologue = new[] {
                    "Bão về thiệt rồi. Lan ngồi sau, cả nhà đang chờ cơm.",
                    "Bữa nay dẫn Lan về, coi nội còn hỏi gì nữa hông.",
                    "May có cái áo mưa ba của Lan cho. Mưa là mặc liền, tạnh là cởi ra.",
                    "Nước ngập cỡ nào cũng phải chở Lan về khô ráo. Đi thôi!" },
                // 0 Bố, 1 Bi, 2 Bà nội, 3 Mẹ, 4 Lu (the dog), 5 Lan (pillion)
                Victory = new[] { (0, "Về rồi! Bão vậy mà khô ráo, cả nhà vỗ tay nào!"), (5, "Con chào bà, con chào hai bác ạ."),
                    (2, "Có việc làm, có bạn gái. Vậy là nội hỏi gì cũng có rồi."), (3, "Vô ăn cơm đi hai đứa, cả nhà đợi nãy giờ.") },
                Card = "Một tuần mưa Sài Gòn.\nĐi chợ, phỏng vấn, hẹn hò, ngày đầu đi làm,\nsinh nhật Tuấn, ra mắt nhà Lan, bữa cơm Chủ nhật.\n\nChiều nay trời mưa.\nMà có mưa… cũng chẳng sao.",
                Late = new[] { (3, "Cả nhà ăn xong hết rồi…"), (1, "Em ăn luôn phần anh hai rồi!"),
                    (5, "Dạ con xin lỗi, tại đường ngập quá bác ơi."), (2, "Thôi, để nội hâm lại cho hai đứa.") },
                Soaked = new[] { (3, "Trời đất ơi! Lấy khăn, lấy khăn mau lên!"), (0, "Chở con gái người ta mà để ướt vầy hả Minh?"),
                    (5, "Dạ không sao đâu bác, tại bão lớn quá."), (2, "Vô thay đồ đi, nội nấu nồi nước gừng cho.") },
                Embarrassed = new[] { (1, "Anh hai ơi, đứng yên cho em chụp hình với!"),
                    (5, "Áo mưa ba em cho mượn đó, ảnh mặc hoài không chịu cởi."), (0, "Hết mưa nãy giờ rồi con ơi."),
                    (2, "Kệ nó, cẩn thận vậy mới có vợ được.") },
            },
        };

        [MenuItem("It Rained/Story/Apply Story v2")]
        public static void Apply() {
            Dusk();
            for (int i = 0; i < Week.Length; i++) {
                Day day = Week[i];
                var story = Load<LevelStory>($"{StoryFolder}/{day.Story}.asset");
                var level = new SerializedObject(Load<LevelConfig>($"{LevelFolder}/Level{i + 1:00}.asset"));
                level.FindProperty("_story").objectReferenceValue = story;
                level.FindProperty("_title").stringValue = day.Title;
                level.FindProperty("_intro").stringValue = day.Intro;
                SerializedProperty monologue = level.FindProperty("_monologue");
                monologue.arraySize = day.Monologue.Length;
                for (int line = 0; line < day.Monologue.Length; line++) {
                    monologue.GetArrayElementAtIndex(line).stringValue = day.Monologue[line];
                }
                level.ApplyModifiedPropertiesWithoutUndo();

                var data = new SerializedObject(story);
                data.FindProperty("_timeOfDay").objectReferenceValue = Load<TimeOfDay>($"{LightingFolder}/{day.Light}.asset");
                Write(data, "_victory", day.Victory, day.Card);
                Write(data, "_late", day.Late, "");
                Write(data, "_soaked", day.Soaked, "");
                Write(data, "_embarrassed", day.Embarrassed, "");
                data.ApplyModifiedPropertiesWithoutUndo();
            }
            AssetDatabase.SaveAssets();
            Debug.Log("Story v2 applied");
        }

        // Only the lines and the card: poses, cast, absences and cut sets are left as tuned.
        private static void Write(SerializedObject story, string scene, (int Speaker, string Text)[] lines, string card) {
            SerializedProperty array = story.FindProperty($"{scene}._lines");
            array.arraySize = lines.Length;
            for (int i = 0; i < lines.Length; i++) {
                SerializedProperty line = array.GetArrayElementAtIndex(i);
                line.FindPropertyRelative("_speaker").intValue = lines[i].Speaker;
                line.FindPropertyRelative("_text").stringValue = lines[i].Text;
                line.FindPropertyRelative("_seconds").floatValue = 0f;   // 0 = SessionTuning's line time, like every seeded line
            }
            story.FindProperty($"{scene}._card").stringValue = card;
        }

        /// <summary>
        /// Dusk (art_direction.md §5): the sun just under the horizon, so a faint low pink light and no disc; ambient,
        /// ground and fog halfway between Sunset and Night; lamps on. Created once, then tuned in the Inspector.
        /// </summary>
        private static void Dusk() {
            if (AssetDatabase.LoadAssetAtPath<TimeOfDay>($"{LightingFolder}/Dusk.asset") != null) {
                return;
            }
            Material sky = StorySeeder.Sky(TwilightSky, AssetDatabase.LoadAssetAtPath<Material>(ClearSky),
                top: new Color(0.13f, 0.125f, 0.25f), bottom: new Color(0.78f, 0.5f, 0.52f), sun: 0f);   // navy over a pink band
            StorySeeder.Time("Dusk", 3f, 0f, StorySeeder.Hex("D08070"), 0.35f, StorySeeder.Hex("595568"), StorySeeder.Hex("624E4C"),
                StorySeeder.Hex("2A252B"), sky, true, StorySeeder.Hex("796E74"));
        }

        private static T Load<T>(string path) where T : Object {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            Debug.Assert(asset != null, $"missing {path}");
            return asset;
        }
    }
}
