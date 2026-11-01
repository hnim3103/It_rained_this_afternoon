using System.Collections;
using ItRained.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    public sealed class RideInputTests : InputTestFixture {
        private const string ActionsPath = "Assets/InputSystem_Actions.inputactions";

        private Keyboard _keyboard;
        private GameObject _host;
        private KeyboardRideInput _input;

        public override void Setup() {
            base.Setup();
            _keyboard = InputSystem.AddDevice<Keyboard>();

            InputActionAsset asset = null;
#if UNITY_EDITOR
            asset = UnityEditor.AssetDatabase.LoadAssetAtPath<InputActionAsset>(ActionsPath);
#endif
            Assert.That(asset, Is.Not.Null, ActionsPath);

            // Inactive until the actions are set, so Awake caches ours; a copy keeps the project asset untouched.
            _host = new GameObject("RideInput");
            _host.SetActive(false);
            _input = _host.AddComponent<KeyboardRideInput>();
            _input.Actions = Object.Instantiate(asset);
            _host.SetActive(true);
        }

        public override void TearDown() {
            Object.Destroy(_host);
            base.TearDown();
        }

        [UnityTest]
        public IEnumerator HoldingW_Throttles() {
            Press(_keyboard.wKey);
            yield return null;
            Assert.That(_input.Read().Throttle, Is.True);
        }

        [UnityTest]
        public IEnumerator HoldingUpArrow_Throttles() {
            Press(_keyboard.upArrowKey);
            yield return null;
            Assert.That(_input.Read().Throttle, Is.True);
        }

        [UnityTest]
        public IEnumerator Space_Brakes() {
            Press(_keyboard.spaceKey);
            yield return null;
            Assert.That(_input.Read().Brake, Is.True);
        }

        [UnityTest]
        public IEnumerator HoldingS_Brakes() {
            Press(_keyboard.sKey);
            yield return null;
            Assert.That(_input.Read().Brake, Is.True);
        }

        [UnityTest]
        public IEnumerator NothingHeld_ReadsNothing() {
            yield return null;
            RideCommands commands = _input.Read();
            Assert.That(commands.Throttle || commands.Brake || commands.HoldRaincoat, Is.False);
            Assert.That(commands.Steer, Is.EqualTo(0f));
        }

        [UnityTest]
        public IEnumerator HoldingA_SteersOutward() {
            Press(_keyboard.aKey);
            for (int frame = 0; frame < 3; frame++) {
                yield return null;
                Assert.That(_input.Read().Steer, Is.EqualTo(1f), $"frame {frame}");
            }
        }

        [UnityTest]
        public IEnumerator HoldingLeftArrow_SteersOutward() {
            Press(_keyboard.leftArrowKey);
            yield return null;
            Assert.That(_input.Read().Steer, Is.EqualTo(1f));
        }

        [UnityTest]
        public IEnumerator HoldingD_SteersTowardTheCurb() {
            Press(_keyboard.dKey);
            yield return null;
            Assert.That(_input.Read().Steer, Is.EqualTo(-1f));
        }

        [UnityTest]
        public IEnumerator HoldingRightArrow_SteersTowardTheCurb() {
            Press(_keyboard.rightArrowKey);
            yield return null;
            Assert.That(_input.Read().Steer, Is.EqualTo(-1f));
        }

        [UnityTest]
        public IEnumerator ReleasingA_StopsSteering() {
            Press(_keyboard.aKey);
            yield return null;
            Release(_keyboard.aKey);
            yield return null;
            Assert.That(_input.Read().Steer, Is.EqualTo(0f));
        }

        [UnityTest]
        public IEnumerator AAndDTogether_GoStraight() {
            Press(_keyboard.aKey);
            yield return null;
            Press(_keyboard.dKey);
            yield return null;
            Assert.That(_keyboard.aKey.isPressed && _keyboard.dKey.isPressed, Is.True, "both keys down");
            Assert.That(_input.Read().Steer, Is.EqualTo(0f));
        }

        [UnityTest]
        public IEnumerator HoldingE_HoldsTheRaincoat() {
            Press(_keyboard.eKey);
            yield return null;
            Assert.That(_input.Read().HoldRaincoat, Is.True);

            Release(_keyboard.eKey);
            yield return null;
            Assert.That(_input.Read().HoldRaincoat, Is.False);
        }

        [Test]
        public void SessionMap_HasPauseRestartAndNext() {
            Assert.That(_input.Actions.FindAction("Session/Pause"), Is.Not.Null);
            Assert.That(_input.Actions.FindAction("Session/Restart"), Is.Not.Null);
            Assert.That(_input.Actions.FindAction("Session/Next"), Is.Not.Null);
        }

        [Test]
        public void TemplatePlayerMap_IsGone_AndUiMapStays() {
            Assert.That(_input.Actions.FindActionMap("Player"), Is.Null);
            Assert.That(_input.Actions.FindActionMap("UI"), Is.Not.Null);
        }
    }
}
