using System;
using ItRained.Core;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Owns RaincoatChange and locks the bike while the coat changes.</summary>
    public sealed class RaincoatController : MonoBehaviour {
        public event Action<bool> CoatChanged; // forwards Change.Completed: true = coat on

        public RaincoatChange Change { get; private set; }

        public void Begin(GameTuning tuning) {
            if (Change != null) {
                Change.Completed -= Forward; // a restart must not leave the old one wired up
            }
            Change = new RaincoatChange(tuning.Raincoat);
            Change.Completed += Forward;
        }

        public void Tick(float dt, bool holding, BikeMotion bike) {
            Change.Tick(dt, holding, Change.CanChange(bike));
            bike.IsLocked = Change.IsChanging;
        }

        private void Forward(bool worn) => CoatChanged?.Invoke(worn);
    }
}