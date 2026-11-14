using ItRained.Core;
using UnityEngine;

namespace ItRained.Audio {
    /// <summary>
    /// One bike's engine: its two loops and how its revs follow the ride, through gears or a scooter's variator (CVT);
    /// Data/Audio/&lt;Bike&gt;Engine.asset, picked by bike in AudioMix. The defaults are the Honda Dream's.
    /// </summary>
    [CreateAssetMenu(menuName = "It Rained/Engine Profile", fileName = "Engine")]
    public sealed class EngineProfile : ScriptableObject {
        [Header("Loops")]
        [SerializeField, Tooltip("ticking over, recorded at Idle Loop Rpm")] private AudioClip _idleLoop;
        [SerializeField, Tooltip("revving, recorded at Run Loop Rpm")] private AudioClip _runLoop;
        [SerializeField, Min(1f), Tooltip("rpm the idle loop was recorded at")] private float _idleLoopRpm = 1400f;
        [SerializeField, Min(1f), Tooltip("rpm the running loop was recorded at")] private float _runLoopRpm = 4000f;
        [SerializeField, Tooltip("rpm: only the idle loop below, only the running loop above")] private FloatRange _crossfadeRpm = new FloatRange(1800f, 2800f);
        [SerializeField, Range(0f, 2f), Tooltip("× AudioMix's engine volume: how loud this bike is next to the others")] private float _volume = 1f;

        [Header("Revs")]
        [SerializeField, Min(1f), Tooltip("rpm, stopped")] private float _idleRpm = 1400f;
        [SerializeField, Min(1f), Tooltip("rpm per second the revs rise and fall at most")] private float _revSpeed = 9000f;

        [Header("Gears: a semi-automatic (unused with a CVT)")]
        [SerializeField, Tooltip("of the bike's top speed, where each gear reaches the shift rpm and the next one goes in; of 16 m/s: 5.6, 9.4, 13, 16")]
        private float[] _gearTopSpeeds = { 0.35f, 0.59f, 0.81f, 1f };
        [SerializeField, Range(0.1f, 1f), Tooltip("× the top speed of the gear below: slower than this, that gear goes back in")] private float _downshift = 0.8f;
        [SerializeField, Min(1f), Tooltip("rpm at a gear's top speed")] private float _shiftRpm = 5500f;
        [SerializeField, Min(0f), Tooltip("rpm the throttle holds from a stop, while the centrifugal clutch slips")] private float _clutchRpm = 2600f;
        [SerializeField, Min(0.01f), Tooltip("s the engine takes to come back after a gear change")] private float _shiftTime = 0.25f;
        [SerializeField, Range(0f, 1f), Tooltip("× engine volume at the gear change")] private float _shiftDip = 0.35f;

        [Header("CVT: a scooter, no gears")]
        [SerializeField, Tooltip("no gear changes: the throttle takes the revs to the hold band and the variator keeps them there")] private bool _isCvt;
        [SerializeField, Tooltip("rpm the throttle holds: from a stop, to top speed")] private FloatRange _cvtHoldRpm = new FloatRange(5000f, 5800f);
        [SerializeField, Min(0f), Tooltip("rpm at top speed with the throttle closed; they fall with the speed, down to idle")] private float _cvtCoastRpm = 4200f;

        public AudioClip IdleLoop => _idleLoop;
        public AudioClip RunLoop => _runLoop;
        public float IdleLoopRpm => _idleLoopRpm;
        public float RunLoopRpm => _runLoopRpm;
        public float Volume => _volume;
        public float IdleRpm => _idleRpm;
        public float RevSpeed => _revSpeed;
        public float ShiftTime => _shiftTime;
        public bool IsCvt => _isCvt;

        /// <summary>The gear (0 = 1st) for the speed (0–1 of the bike's top speed), coming from the gear it is in; a CVT has one.</summary>
        public int Gear(int gear, float speed) {
            if (_isCvt) {
                return 0;
            }
            gear = Mathf.Min(gear, _gearTopSpeeds.Length - 1);   // a gear taken out in the Inspector while riding
            while (gear < _gearTopSpeeds.Length - 1 && speed > _gearTopSpeeds[gear]) {
                gear++;
            }
            while (gear > 0 && speed < _gearTopSpeeds[gear - 1] * _downshift) {
                gear--;
            }
            return gear;
        }

        /// <summary>
        /// The revs the engine turns at, never under idle: with the wheel in that gear; with a CVT, held in the band
        /// while the throttle is open and falling with the speed once it is closed.
        /// </summary>
        public float Rpm(int gear, float speed, bool throttle) {
            if (_isCvt) {
                return throttle ? Mathf.Lerp(_cvtHoldRpm.Min, _cvtHoldRpm.Max, speed) : Mathf.Max(_idleRpm, _cvtCoastRpm * speed);
            }
            return Mathf.Max(Mathf.Max(_idleRpm, throttle ? _clutchRpm : 0f), _shiftRpm * speed / _gearTopSpeeds[gear]);
        }

        /// <summary>The running loop's share of the engine's power at these revs, 0–1; the idle loop has the rest.</summary>
        public float RunShare(float rpm) => Mathf.InverseLerp(_crossfadeRpm.Min, _crossfadeRpm.Max, rpm);

        /// <summary>× engine volume, shiftLeft seconds before a gear change is over.</summary>
        public float ShiftGain(float shiftLeft) => Mathf.Lerp(1f, _shiftDip, shiftLeft / _shiftTime);
    }
}
