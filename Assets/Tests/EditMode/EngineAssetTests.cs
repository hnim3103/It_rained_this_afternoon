using System.Collections.Generic;
using ItRained.Audio;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>Data/Audio/AudioMix.asset as It Rained > Audio > Wire Audio fills it: an engine of its own for each bike.</summary>
    public sealed class EngineAssetTests {
        private static readonly string[] Bikes = { "Dream", "Wave", "Cub", "Vision" };

        private AudioMix _mix;

        [SetUp]
        public void SetUp() {
            _mix = AssetDatabase.LoadAssetAtPath<AudioMix>("Assets/Data/Audio/AudioMix.asset");
            Assert.That(_mix, Is.Not.Null);
        }

        [Test]
        public void EveryBikeHasItsOwnEngine_WithItsOwnLoops() {
            var engines = new HashSet<EngineProfile>();
            var clips = new HashSet<AudioClip>();
            foreach (string bike in Bikes) {
                EngineProfile engine = _mix.Engine(bike);
                Assert.That(engine, Is.Not.Null, bike);
                Assert.That(engines.Add(engine), Is.True, $"{bike} has an engine of its own");
                Assert.That(engine.IdleLoop, Is.Not.Null, $"{bike}: idle loop");
                Assert.That(engine.RunLoop, Is.Not.Null, $"{bike}: running loop");
                Assert.That(clips.Add(engine.IdleLoop) && clips.Add(engine.RunLoop), Is.True, $"{bike}'s loops are no other bike's");
            }
        }

        [Test]
        public void TheDreamKeepsTheApprovedEngine_AndIsTheFallback() {
            EngineProfile dream = _mix.Engine("Dream");
            Assert.That(dream.IdleLoop.name, Is.EqualTo("EngineIdleLoop"));
            Assert.That(dream.RunLoop.name, Is.EqualTo("EngineLoop"));
            Assert.That(_mix.Engine("a bike of an old save"), Is.SameAs(dream));
        }

        [Test]
        public void OnlyTheVisionIsACvt() {
            foreach (string bike in Bikes) {
                Assert.That(_mix.Engine(bike).IsCvt, Is.EqualTo(bike == "Vision"), bike);
            }
        }

        [Test]
        public void EveryEngineIdlesAsItsIdleLoopWasRecorded_AndIsHeardOnlyThroughItsRunningLoopFlatOut() {
            foreach (string bike in Bikes) {
                EngineProfile engine = _mix.Engine(bike);
                Assert.That(engine.IdleRpm, Is.EqualTo(engine.IdleLoopRpm), $"{bike}: the idle loop plays at its own pitch");
                Assert.That(engine.RunShare(engine.IdleRpm), Is.EqualTo(0f), $"{bike}: only the idle loop at a stop");
                Assert.That(engine.RunShare(engine.Rpm(engine.Gear(0, 1f), 1f, true)), Is.EqualTo(1f), $"{bike}: only the running loop flat out");
            }
        }
    }
}
