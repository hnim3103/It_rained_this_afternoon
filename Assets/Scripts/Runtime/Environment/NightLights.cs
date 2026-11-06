using UnityEngine;

namespace ItRained.Environment {
    /// <summary>
    /// Turns the evening on or off for a level: the street lamps' lights, the bike's headlight, and the palette's night
    /// version, whose windows and shop signs glow (Assets/Art/Materials/PaletteNight.mat).
    /// </summary>
    public sealed class NightLights : MonoBehaviour {
        [SerializeField] private Material _day;
        [SerializeField, Tooltip("the palette with glowing windows and signs")] private Material _night;
        [SerializeField] private Light _headlight;

        internal bool IsOn { get; private set; }   // tests

        /// <summary>Applies to everything under the roots: call after the street and the destination set exist.</summary>
        public void Apply(bool on, params Transform[] roots) {
            IsOn = on;
            _headlight.enabled = on;
            Material from = on ? _day : _night;
            Material to = on ? _night : _day;
            foreach (Transform root in roots) {
                foreach (Light lamp in root.GetComponentsInChildren<Light>(true)) {
                    lamp.enabled = on;
                }
                foreach (Renderer renderer in root.GetComponentsInChildren<Renderer>(true)) {
                    Material[] materials = renderer.sharedMaterials;
                    bool changed = false;
                    for (int i = 0; i < materials.Length; i++) {
                        if (materials[i] == from) {
                            materials[i] = to;
                            changed = true;
                        }
                    }
                    if (changed) {
                        renderer.sharedMaterials = materials;
                    }
                }
            }
        }
    }
}
