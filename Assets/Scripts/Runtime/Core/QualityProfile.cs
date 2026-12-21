using UnityEngine;
using UnityEngine.Rendering;

namespace ItRained.Core {
    /// <summary>What one quality level costs in the ride; Data/Tuning/QualityHigh.asset and QualityLow.asset. Shadow distance lives in each level's URP asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Quality Profile", fileName = "QualityHigh")]
    public sealed class QualityProfile : ScriptableObject {
        [SerializeField, Tooltip("the Unity quality level it goes with (Project Settings > Quality)")] private string _qualityLevel = "PC";
        [SerializeField, Range(0f, 1f), Tooltip("share of the rain particles: their cap and their rate")] private float _rainShare = 1f;
        [SerializeField, Tooltip("drops on the visor")] private bool _visorDrops = true;
        [SerializeField, Min(1), Tooltip("the mirror renders every this many frames")] private int _mirrorEvery = 1;
        [SerializeField, Tooltip("post-processing laid over the street's look at this level (bloom); none = the street's look only")]
        private VolumeProfile _look;
        [SerializeField, Tooltip("blended in with speed from the speed lines' share: a tighter vignette, motion blur (staging, exaggeration); none = off")]
        private VolumeProfile _speedLook;

        public string QualityLevel => _qualityLevel;
        public float RainShare => _rainShare;
        public bool VisorDrops => _visorDrops;
        public int MirrorEvery => _mirrorEvery;
        public VolumeProfile Look => _look;
        public VolumeProfile SpeedLook => _speedLook;

        public bool RendersMirror(int frame) => frame % _mirrorEvery == 0;

        /// <sumary>The profile for the current quality level; the first one if none matches.</sumary>
        public static QualityProfile Pick(QualityProfile[] profiles, string qualityLevel) {
            foreach (QualityProfile profile in profiles) {
                if (profile.QualityLevel == qualityLevel) {
                    return profile;
                }
            }
            return profiles[0];
        }

        internal void Configure(string qualityLevel, float rainShare, bool visorDrops, int mirrorEvery) { // tests
            _qualityLevel = qualityLevel;
            _rainShare = rainShare;
            _visorDrops = visorDrops;
            _mirrorEvery = mirrorEvery;
        }
    }
}