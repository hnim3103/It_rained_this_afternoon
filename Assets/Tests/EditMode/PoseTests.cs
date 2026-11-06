using System.Linq;
using ItRained.Core;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>Character poses for the arrival scenes (cutscene plan, task D): named joint angles with optional loops.</summary>
    public sealed class PoseTests {
        private const float Tolerance = 1e-3f;

        private static CharacterPose Pose() => new CharacterPose("Test",
            new[] { new JointAngle("Head", new Vector3(-20f, 0f, 0f)) },
            new[] { new PoseLoop(new[] { new JointAngle("ShinR", new Vector3(-10f, 0f, 0f)) }, period: 1f) });

        [Test]
        public void AJoint_TakesItsAngle_AndALoopSwingsFromRestToItsAngleAndBack() {
            CharacterPose pose = Pose();
            Assert.That(pose.Angle("Head", time: 0f, amount: 1f), Is.EqualTo(new Vector3(-20f, 0f, 0f)));
            Assert.That(pose.Angle("ShinR", 0f, 1f).x, Is.EqualTo(0f).Within(Tolerance), "a loop starts at rest");
            Assert.That(pose.Angle("ShinR", 0.5f, 1f).x, Is.EqualTo(-10f).Within(Tolerance), "half a period: its angle");
            Assert.That(pose.Angle("ShinR", 1f, 1f).x, Is.EqualTo(0f).Within(Tolerance), "back");
        }

        [Test]
        public void ALoopOnAPosedJoint_SwingsAroundThePose() {   // the smoking hand goes from the crossed arms to the mouth
            var pose = new CharacterPose("Test",
                new[] { new JointAngle("ForearmR", new Vector3(-100f, -70f, 0f)) },
                new[] { new PoseLoop(new[] { new JointAngle("ForearmR", new Vector3(-150f, -20f, 0f)) }, 4f) });
            Assert.That(pose.Angle("ForearmR", 0f, 1f), Is.EqualTo(new Vector3(-100f, -70f, 0f)));
            Vector3 mid = pose.Angle("ForearmR", 2f, 1f);
            Assert.That(mid.x, Is.EqualTo(-150f).Within(Tolerance));
            Assert.That(mid.y, Is.EqualTo(-20f).Within(Tolerance));
        }

        [Test]
        public void Amount_BlendsFromRest() {   // Minh's seated pose fades out as he gets off the bike
            CharacterPose pose = Pose();
            Assert.That(pose.Angle("Head", 0f, 0.5f).x, Is.EqualTo(-10f).Within(Tolerance));
            Assert.That(pose.Angle("Head", 0f, 0f), Is.EqualTo(Vector3.zero));
        }

        [Test]
        public void AJointThePoseDoesNotName_StaysAtRest() {
            Assert.That(Pose().Angle("ThighL", 0.3f, 1f), Is.EqualTo(Vector3.zero));
            Assert.That(Pose().Joints, Is.EquivalentTo(new[] { "Head", "ShinR" }));
        }

        // ---- The library asset ----

        private static PoseLibrary Library() =>
            UnityEditor.AssetDatabase.LoadAssetAtPath<PoseLibrary>("Assets/Data/Story/PoseLibrary.asset");

        [Test]
        public void EveryPoseTheStoriesUse_IsInTheLibrary() {
            PoseLibrary library = Library();
            Assert.That(library, Is.Not.Null);
            foreach (LevelConfig level in TestAssets.Levels()) {
                foreach (ArrivalScene outcome in System.Enum.GetValues(typeof(ArrivalScene))) {
                    ArrivalSceneData scene = level.Story.Scene(outcome);
                    foreach (string name in scene.Poses.Concat(scene.CutPoses).Where(name => name != "")) {   // "" = at rest
                        Assert.That(library.Find(name), Is.Not.Null, $"level {level.Number} {outcome}: {name}");
                    }
                }
            }
        }

        [Test]
        public void TheLibrary_HasTheSeatedPoseForMinh_AndTheBossSmokes() {
            PoseLibrary library = Library();
            Assert.That(library.Find(PoseLibrary.Seated), Is.Not.Null);
            Assert.That(library.Find(PoseLibrary.Walking), Is.Not.Null, "Minh walks into the office on a failure");
            CharacterPose smoking = library.Find("ArmsCrossedSmoking");
            Assert.That(smoking.Prop, Is.Not.Null, "a cigarette");
            Assert.That(smoking.PropJoint, Is.EqualTo("ForearmR"));
        }

        [Test]
        public void Find_AnUnknownName_GivesNothing() {
            Assert.That(Library().Find("NoSuchPose"), Is.Null);
            Assert.That(Library().Find(""), Is.Null, "an empty name is the rest pose");
        }
    }
}
