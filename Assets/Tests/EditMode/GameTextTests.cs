using System.Collections.Generic;
using System.Linq;
using ItRained.Core;
using NUnit.Framework;
using TMPro;
using UnityEditor;

namespace ItRained.Tests {
    public sealed class GameTextTests {
        private const string TextPath = "Assets/Data/Text/GameText.asset";
        private const string FontPath = "Assets/Fonts/BeVietnamPro-Regular SDF.asset";

        private static GameTextTable Text() {
            var text = AssetDatabase.LoadAssetAtPath<GameTextTable>(TextPath);
            Assert.That(text, Is.Not.Null, $"{TextPath} — run It Rained/Data/Create Missing Level Assets");
            return text;
        }

        // Every string field of the asset, through the serializer, so a new line is covered without touching this test.
        private static IEnumerable<string> Lines(UnityEngine.Object asset) {
            SerializedProperty property = new SerializedObject(asset).GetIterator();
            property.NextVisible(true);
            while (property.NextVisible(false)) {
                if (property.propertyType == SerializedPropertyType.String) {
                    yield return property.stringValue;
                }
            }
        }

        [Test]
        public void LossMessages_MatchTheGdd() {   // GDD §3
            GameTextTable text = Text();
            Assert.That(text.ForOutcome(RunOutcome.Soaked), Is.EqualTo("Ướt như chuột lột!"));
            Assert.That(text.ForOutcome(RunOutcome.Embarressed), Is.EqualTo("Quê độ!"));
            Assert.That(text.ForOutcome(RunOutcome.Late), Is.EqualTo("Trễ giờ! Sếp đang gọi điện..."));
        }

        [Test]
        public void PullOverHint_MatchesTheGdd() {   // GDD §7
            Assert.That(Text().PullOverHint, Is.EqualTo("Mưa rồi! Tấp vào lề (D)"));
        }

        [Test]
        public void ForOutcome_IsEmptyWhilePlaying_AndCheersAWin() {
            GameTextTable text = Text();
            Assert.That(text.ForOutcome(RunOutcome.Playing), Is.Empty);
            Assert.That(text.ForOutcome(RunOutcome.Won), Is.EqualTo(text.Won).And.Not.Empty);
        }

        [Test]
        public void TheIntroMonologue_IsSaidByMinh() {   // story_plan.md §2b
            Assert.That(Text().PlayerName, Is.EqualTo("Minh"));
        }

        [Test]
        public void EveryLine_IsFilledIn() {
            foreach (string line in Lines(Text())) {
                Assert.That(line, Is.Not.Empty);
            }
        }

        [Test]
        public void EveryLine_AndEveryLevel_HasItsGlyphsInTheVietnameseFont() {   // the atlas is static: a missing glyph shows as a box
            var font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            Assert.That(font, Is.Not.Null, FontPath);

            var lines = new List<string>(Lines(Text()));
            foreach (LevelConfig level in TestAssets.Levels()) {
                lines.Add(level.Title);
                lines.Add(level.Intro);
                lines.AddRange(level.Monologue);
                foreach (ArrivalScene outcome in System.Enum.GetValues(typeof(ArrivalScene))) {   // the arrival lines and cards
                    ArrivalSceneData scene = level.Story.Scene(outcome);
                    lines.AddRange(scene.Lines.Select(line => line.Text));
                    lines.Add(scene.Card.Replace("\n", ""));
                }
            }
            foreach (string line in lines) {
                bool all = font.HasCharacters(line, out List<char> missing);
                Assert.That(all, Is.True, $"\"{line}\" is missing: {string.Join(" ", missing ?? new List<char>())}");
            }
        }
    }
}
