using ItRained.Core;
using ItRained.UI;
using NUnit.Framework;
using TMPro;
using UnityEngine;
using UnityEngine.TestTools.Constraints;   // the AllocatingGCMemory extension
using Is = UnityEngine.TestTools.Constraints.Is;

namespace ItRained.Tests {
    /// <summary>The HUD's numbers (phase 2 plan, task 5): what they read, and that writing them allocates nothing.</summary>
    public sealed class HudFormatTests {
        private GameObject _host;
        private TMP_Text _label;

        [SetUp]
        public void SetUp() {
            _host = new GameObject("Label");
            _label = _host.AddComponent<TextMeshProUGUI>();
        }

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_host);

        [Test]
        public void AHintEndingInAKey_ShowsTheKeyInItsOwnCap() {
            Assert.That(HudFormat.SplitKey("Mưa rồi! Tấp vào lề (D)", out string key), Is.EqualTo("Mưa rồi! Tấp vào lề"));
            Assert.That(key, Is.EqualTo("D"));
            Assert.That(HudFormat.SplitKey("Giữ W để chạy", out key), Is.EqualTo("Giữ W để chạy"));
            Assert.That(key, Is.Empty);
            Assert.That(HudFormat.SplitKey("Nhìn gương (rồi hãy ra làn)", out key), Is.EqualTo("Nhìn gương (rồi hãy ra làn)"), "words in brackets are not a key");
            Assert.That(key, Is.Empty);
        }

        [Test]
        public void Time_ShowsMinutesAndSeconds() {
            HudFormat.Time(_label, 65f, new SessionTuning());
            Assert.That(_label.text, Is.EqualTo("1:05"));
            HudFormat.Time(_label, 4.2f, new SessionTuning());
            Assert.That(_label.text, Is.EqualTo("0:05"), "a started second still counts");
            HudFormat.Time(_label, 0f, new SessionTuning());
            Assert.That(_label.text, Is.EqualTo("0:00"));
        }

        [Test]
        public void Time_TurnsRedUnder15Seconds() {
            var session = new SessionTuning();
            Assume.That(session.TimeWarning, Is.EqualTo(15f), "the GDD's 15 s");
            HudFormat.Time(_label, 15f, session);
            Assert.That(_label.color, Is.Not.EqualTo(HudFormat.Warning));
            HudFormat.Time(_label, 14.9f, session);
            Assert.That(_label.color, Is.EqualTo(HudFormat.Warning));
        }

        [Test]
        public void Distance_IsWholeMetres() {
            HudFormat.Distance(_label, 349.2f);
            Assert.That(_label.text, Is.EqualTo("350 m"));
        }

        // TMP copies the text into a string in the Editor only (#if UNITY_EDITOR in TMP_Text.SetText), so the test
        // measures our part: writing the characters TMP then reads without a string.
        [Test]
        public void FormattingAllocatesNothing() {
            HudFormat.WriteTime(42f);   // warm-up: static buffer
            Assert.That(() => { HudFormat.WriteTime(42f); }, Is.Not.AllocatingGCMemory());
            Assert.That(() => { HudFormat.WriteDistance(1234f); }, Is.Not.AllocatingGCMemory());
        }
    }
}
