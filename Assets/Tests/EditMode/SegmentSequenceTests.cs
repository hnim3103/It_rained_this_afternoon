using System.Linq;
using ItRained.Environment;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>Which of the four street segments each 50 m piece of road shows (Phase 2 plan, task 2).</summary>
    public sealed class SegmentSequenceTests {
        private const int Kinds = 4;
        private const int Pieces = 400;   // 20 km of road

        private static int[] Street(int seed) {
            var sequence = new SegmentSequence(Kinds, seed);
            // from one block behind the start: the street begins a segment behind the bike, for the mirrors
            return Enumerable.Range(-Kinds, Pieces + Kinds).Select(sequence.At).ToArray();
        }

        [Test]
        public void SameSeed_SameStreet() {
            Assert.That(Street(7), Is.EqualTo(Street(7)));
        }

        [Test]
        public void DifferentSeeds_GiveDifferentStreets() {
            Assert.That(Street(7), Is.Not.EqualTo(Street(8)));
        }

        [Test]
        public void EverySegmentKind_IsOneOfTheFour() {
            Assert.That(Street(3), Is.All.InRange(0, Kinds - 1));
        }

        [Test]
        public void NeverTheSameSegmentTwiceInARow() {
            for (int seed = 0; seed < 50; seed++) {
                int[] street = Street(seed);
                for (int n = 1; n < street.Length; n++) {
                    Assert.That(street[n], Is.Not.EqualTo(street[n - 1]), $"seed {seed}, piece {n}");
                }
            }
        }

        [Test]
        public void AnyFourInARow_ShowEachSegmentAtMostTwice() {   // so the treadmill needs only two copies of each
            for (int seed = 0; seed < 50; seed++) {
                int[] street = Street(seed);
                for (int n = 0; n + Kinds <= street.Length; n++) {
                    var window = street.Skip(n).Take(Kinds);
                    Assert.That(window.GroupBy(kind => kind).Max(group => group.Count()), Is.LessThanOrEqualTo(2),
                        $"seed {seed}, pieces {n}–{n + Kinds - 1}");
                }
            }
        }

        [TestCase(3, 5)]   // a level street of three segments, five alive (GameTuning)
        [TestCase(4, 5)]   // level 1's four
        [TestCase(3, 4)]
        public void TheTreadmillPoolsEnoughCopies_ForAnyRunOfShownSegments(int kinds, int shown) {
            int copies = ItRained.Environment.StreetTreadmill.CopiesPerKind(kinds, shown);
            for (int seed = 0; seed < 200; seed++) {
                var sequence = new SegmentSequence(kinds, seed);
                int[] street = Enumerable.Range(-kinds, Pieces + kinds).Select(sequence.At).ToArray();
                for (int n = 0; n + shown <= street.Length; n++) {
                    int most = street.Skip(n).Take(shown).GroupBy(kind => kind).Max(group => group.Count());
                    Assert.That(most, Is.LessThanOrEqualTo(copies), $"seed {seed}, pieces {n}–{n + shown - 1}");
                }
            }
        }

        [Test]
        public void EveryBlockOfFour_ShowsAllFourSegments() {
            int[] street = Street(11);
            for (int block = 0; block < Pieces / Kinds; block++) {
                Assert.That(street.Skip(block * Kinds).Take(Kinds), Is.EquivalentTo(new[] { 0, 1, 2, 3 }), $"block {block}");
            }
        }

        [Test]
        public void AskingInAnyOrder_GivesTheSameAnswer() {   // a restart or a long jump asks for far pieces first
            var sequence = new SegmentSequence(Kinds, 5);
            int far = sequence.At(250);
            int near = sequence.At(3);
            Assert.That(far, Is.EqualTo(Street(5)[250 + Kinds]));   // Street() starts at piece -Kinds
            Assert.That(near, Is.EqualTo(Street(5)[3 + Kinds]));
        }
    }
}
