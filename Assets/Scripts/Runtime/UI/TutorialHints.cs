using ItRained.Core;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>When level 1's hints are done and how they fade; edit Data/Text/TutorialHints.asset. The lines live in GameTextTable.</summary>
    [CreateAssetMenu(menuName = "It Rained/Tutorial Hints", fileName = "TutorialHints")]
    public sealed class TutorialHints : ScriptableObject {
        [SerializeField, Min(0f), Tooltip("m/s that counts as riding: the throttle hint is done")] private float _throttleDoneSpeed = 3f;
        [SerializeField, Range(1, 2), Tooltip("lane that counts as out of the curb lane")] private int _outwardDoneLane = 1;
        [SerializeField, Min(0.01f), Tooltip("s for a hint to fade in or out")] private float _fadeTime = 0.2f;

        public float ThrottleDoneSpeed => _throttleDoneSpeed;
        public int OutwardDoneLane => _outwardDoneLane;
        public float FadeTime => _fadeTime;

        /// <param name="hands">camera mode: the gestures' wording</param>
        public string TextFor(HintStep step, GameTextTable text, bool hands = false) {
            switch (step) {
                case HintStep.Throttle: return hands ? text.ThrottleHintHands : text.ThrottleHint;
                case HintStep.ChangeLane: return hands ? text.ChangeLaneHintHands : text.ChangeLaneHint;
                case HintStep.PullOver: return hands ? text.PullOverHintHands : text.PullOverHint;
                case HintStep.HoldRaincoat: return hands ? text.HoldRaincoatHintHands : text.HoldRaincoatHint;
                case HintStep.BackToSpeed: return hands ? text.BackToSpeedHintHands : text.BackToSpeedHint;
                default: return string.Empty;
            }
        }
    }
}
