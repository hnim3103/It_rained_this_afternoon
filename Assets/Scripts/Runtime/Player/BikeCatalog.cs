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
            [Tooltip("palette swatch of the body on the cockpit (the colour a pick replaces)")] public int CockpitBody;
            [Tooltip("palette swatch of the body on its traffic look, seen in the arrival scenes")] public int StandInBody;
        }

        [Serializable]
        public struct Colour {
            public string Name;
            [Tooltip("palette swatch (Docs/art_direction.md §4); -1 = each bike's own colour")] public int Swatch;
            [Tooltip("the swatch's colour, for the menu button")] public Color Shown;
        }

        [SerializeField] private Entry[] _bikes;
        [SerializeField, Tooltip("the colours the player can paint a bike, the bike's own first")] private Colour[] _colours;

        public Entry[] Bikes => _bikes;
        public Colour[] Colours => _colours;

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
