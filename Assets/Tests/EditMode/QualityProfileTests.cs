using ItRained.Core;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>
    /// The two quality levels (phase 2 plan, Global Constraints): Low halves the rain, drops the visor drops and
    /// renders the mirror every other frame; shadows reach 60 m on High and 30 m on Low (in each level's URP asset).
    /// </summary>
    public sealed class QualityProfileTests {
        private readonly System.Collections.Generic.List<Object> _made = new System.Collections.Generic.List<Object>();

        [TearDown]
        public void TearDown() {
            foreach (Object made in _made) {
                Object.DestroyImmediate(made);
            }
            _made.Clear();
        }

        private QualityProfile Profile(string level) {
            var profile = ScriptableObject.CreateInstance<QualityProfile>();
            profile.Configure(level, rainShare: 1f, visorDrops: true, mirrorEvery: 1);
            _made.Add(profile);
            return profile;
        }

        [Test]
        public void Defaults_AreHigh() {
            var profile = ScriptableObject.CreateInstance<QualityProfile>();
            _made.Add(profile);
            Assert.That(profile.QualityLevel, Is.EqualTo("PC"));
            Assert.That(profile.RainShare, Is.EqualTo(1f));
            Assert.That(profile.VisorDrops, Is.True);
            Assert.That(profile.MirrorEvery, Is.EqualTo(1));
        }

        [Test]
        public void Pick_TheProfileOfTheCurrentQualityLevel() {
            QualityProfile high = Profile("PC");
            QualityProfile low = Profile("Mobile");
            Assert.That(QualityProfile.Pick(new[] { high, low }, "Mobile"), Is.SameAs(low));
            Assert.That(QualityProfile.Pick(new[] { high, low }, "PC"), Is.SameAs(high));
        }

        [Test]
        public void Pick_AnUnknownLevel_FallsBackToTheFirst() {
            QualityProfile high = Profile("PC");
            Assert.That(QualityProfile.Pick(new[] { high, Profile("Mobile") }, "Ultra"), Is.SameAs(high));
        }

        [Test]
        public void TheMirror_RendersEveryNthFrame() {
            QualityProfile low = Profile("Mobile");
            low.Configure("Mobile", rainShare: 0.5f, visorDrops: false, mirrorEvery: 2);
            Assert.That(new[] { low.RendersMirror(0), low.RendersMirror(1), low.RendersMirror(2), low.RendersMirror(3) },
                Is.EqualTo(new[] { true, false, true, false }));
            Assert.That(Profile("PC").RendersMirror(7), Is.True, "High renders every frame");
        }

        [Test]
        public void TheTwoAssets_MatchThePlan() {
            QualityProfile high = TestAssets.Quality("QualityHigh");
            QualityProfile low = TestAssets.Quality("QualityLow");
            Assert.That(high, Is.Not.Null, "Data/Tuning/QualityHigh.asset");
            Assert.That(low, Is.Not.Null, "Data/Tuning/QualityLow.asset");
            Assert.That((high.QualityLevel, high.RainShare, high.VisorDrops, high.MirrorEvery), Is.EqualTo(("PC", 1f, true, 1)));
            Assert.That((low.QualityLevel, low.RainShare, low.VisorDrops, low.MirrorEvery), Is.EqualTo(("Mobile", 0.5f, false, 2)));
        }

        [TestCase("Assets/Settings/PC_RPAsset.asset", 80f)]   // 60 → 80 m for Windows (development plan §0, 2026-12-21)
        [TestCase("Assets/Settings/Mobile_RPAsset.asset", 30f)]
        public void Shadows_ReachThePlannedDistance(string path, float metres) {
            Object pipeline = AssetDatabase.LoadMainAssetAtPath(path);
            Assert.That(new SerializedObject(pipeline).FindProperty("m_ShadowDistance").floatValue, Is.EqualTo(metres));
        }
    }
}
