using ItRained.Player;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Global tuning shared by every level; edit Data/Tuning/GameTuning.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Game Tuning", fileName = "GameTuning")]
    public sealed class GameTuning : ScriptableObject {
        [SerializeField] private BikeTuning _bike = new BikeTuning();
        [SerializeField] private RoadTuning _road = new RoadTuning();
        [SerializeField] private StatusTuning _status = new StatusTuning();
        [SerializeField] private RaincoatTuning _raincoat = new RaincoatTuning();
        [SerializeField] private StarTuning _stars = new StarTuning();

        public BikeTuning Bike => _bike;
        public RoadTuning Road => _road;
        public StatusTuning Status => _status;
        public RaincoatTuning Raincoat => _raincoat;
        public StarTuning Stars => _stars;
    }
}
