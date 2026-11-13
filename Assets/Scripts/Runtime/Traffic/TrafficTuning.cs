using ItRained.Core;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Traffic numbers shared by every level; edit Data/Traffic/TrafficTuning.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Traffic Tuning", fileName = "TrafficTuning")]
    public sealed class TrafficTuning : ScriptableObject {
        [Header("Where traffic lives (m from the player)")]
        [SerializeField, Min(0f)] private float _aheadDistance = 120f;
        [SerializeField, Min(0f)] private float _behindDistance = 40f;
        [SerializeField, Min(0f), Tooltip("m kept clear around a spawn point")] private float _safetyGap = 8f;

        [Header("Speeds (× the lane's max, GDD §5.4)")]
        [SerializeField] private FloatRange _aheadSpeed = new FloatRange(0.3f, 0.8f);
        [SerializeField] private FloatRange _behindSpeed = new FloatRange(1.05f, 1.25f);

        [Header("Following")]
        [SerializeField, Min(0f), Tooltip("m; matches the leader's speed here")] private float _followGap = 6f;
        [SerializeField, Min(0f), Tooltip("m; stops here")] private float _stopGap = 2f;

        [Header("Cut-ins")]
        [SerializeField, Tooltip("s between lane-change checks")] private FloatRange _cutInInterval = new FloatRange(2f, 5f);
        [SerializeField, Range(0f, 1f)] private float _cutInChance = 0.15f;
        [SerializeField, Min(0.1f), Tooltip("lanes per second while cutting in, on average: the change eases in and out")] private float _laneChangeRate = 1f;
        [SerializeField, Min(0f), Tooltip("° a motorbike leans per ° it turns into a lane change")] private float _bikeLean = 1.5f;
        [SerializeField, Range(0f, 1f), Tooltip("share of its true heading a vehicle shows: lanes change faster than in life, a full turn reads as a spin")] private float _turnShare = 0.35f;
        [SerializeField, Min(0f), Tooltip("m past the window before a vehicle is removed")] private float _despawnMargin = 10f;

        public float LaneChangeRate => _laneChangeRate;
        public float BikeLean => _bikeLean;
        public float TurnShare => _turnShare;
        public float DespawnMargin => _despawnMargin;


        [Header("Horn")]
        [SerializeField, Min(0f), Tooltip("m")] private float _hornDistance = 8f;
        [SerializeField, Min(0f), Tooltip("m/s closing in")] private float _hornClosingSpeed = 3f;
        [SerializeField, Min(0f), Tooltip("s")] private float _hornCooldown = 4f;

        [Header("Curb riders (GDD §8): when rain starts, some lane-0 riders stop to put a poncho on")]
        [SerializeField, Min(0f), Tooltip("m ahead of the player")] private float _curbDistance = 80f;
        [SerializeField, Range(0f, 1f)] private float _curbChance = 0.3f;
        [SerializeField, Tooltip("s stopped at the curb")] private FloatRange _curbStopTime = new FloatRange(5f, 8f);
        [SerializeField, Min(0.1f), Tooltip("m/s² braking to the curb and pulling away again")] private float _curbBraking = 3f;
        [SerializeField, Range(0f, 0.5f), Tooltip("lanes toward the curb a stopped rider stands; keep it under the player's width so it still blocks lane 0")] private float _curbOffset = 0.2f;

        [Header("Riders in the rain")]
        [SerializeField, Range(0f, 1f), Tooltip("share of motorbike riders in a ride-hailing driver's green uniform raincoat instead of a poncho")] private float _uniformShare = 0.25f;

        [Header("Player body and pooling")]
        [SerializeField, Min(0.1f), Tooltip("m")] private float _playerLength = 2f;
        [SerializeField, Range(0.05f, 1f), Tooltip("lanes")] private float _playerWidth = 0.3f;
        [SerializeField, Min(0), Tooltip("vehicles made up front, per type")] private int _poolWarmUp = 20;

        public float AheadDistance => _aheadDistance;
        public float BehindDistance => _behindDistance;
        public float SafetyGap => _safetyGap;
        public FloatRange AheadSpeed => _aheadSpeed;
        public FloatRange BehindSpeed => _behindSpeed;
        public float FollowGap => _followGap;
        public float StopGap => _stopGap;
        public FloatRange CutInInterval => _cutInInterval;
        public float CutInChance => _cutInChance;
        public float HornDistance => _hornDistance;
        public float HornClosingSpeed => _hornClosingSpeed;
        public float HornCooldown => _hornCooldown;
        public float CurbDistance => _curbDistance;
        public float CurbChance => _curbChance;
        public FloatRange CurbStopTime => _curbStopTime;
        public float CurbBraking => _curbBraking;
        public float CurbOffset => _curbOffset;
        public float UniformShare => _uniformShare;
        public float PlayerLength => _playerLength;
        public float PlayerWidth => _playerWidth;
        public int PoolWarmUp => _poolWarmUp;
    }
}
