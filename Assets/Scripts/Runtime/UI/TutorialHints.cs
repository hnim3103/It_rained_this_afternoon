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

        public string TextFor(HintStep step, GameTextTable text) {
            switch (step) {
                case HintStep.Throttle: return text.ThrottleHint;
                case HintStep.ChangeLane: return text.ChangeLaneHint;
                case HintStep.PullOver: return text.PullOverHint;
                case HintStep.HoldRaincoat: return text.HoldRaincoatHint;
                case HintStep.BackToSpeed: return text.BackToSpeedHint;
                default: return string.Empty;
            }
        }
    }
}
