using UnityEngine;

namespace ItRained.Player {
    /// <summary>Where the rider's commands come from: the keyboard in play, a script in tests.</summary>
    public abstract class RideInputSource : MonoBehaviour {
        public abstract RideCommands Read(); // called once per frame by GameManager
    }
}