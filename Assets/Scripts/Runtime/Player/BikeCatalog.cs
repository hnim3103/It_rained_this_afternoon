using System;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>The bikes the player can pick (look only: they all ride with the same BikeTuning); Data/Bikes/BikeCatalog.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Bike Catalog", fileName = "BikeCatalog")]
    public sealed class BikeCatalog : ScriptableObject {
        [Serializable]
        public struct Entry {
            [Tooltip("saved id, never shown")] public string Id;
            public string Name;
            public Cockpit Cockpit;
        }

        [SerializeField] private Entry[] _bikes;

        public Entry[] Bikes => _bikes;

        /// <summary>The entry with this id, or the first one when it is unknown (an old save, a removed bike).</summary>
        public Entry Find(string id) {
            foreach (Entry bike in _bikes) {
                if (bike.Id == id) {
                    return bike;
                }
            }
            return _bikes[0];
        }
    }
}
