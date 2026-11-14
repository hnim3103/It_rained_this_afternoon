using UnityEngine;

namespace ItRained.Core {
    /// <summary>
    /// The player's saved progress: best stars per level (a level opens once the one before is won), the chosen bike
    /// and the settings. Every change is saved at once, so closing the browser tab never loses a win.
    /// A save stamped by a newer build is ignored rather than misread.
    /// </summary>
    public sealed class Progress {
        public const int Version = 1;
        private const string VersionKey = "progress.version";
        private const string BikeKey = "bike";
        private const string BikeColourKey = "bike.colour";
        private const string VolumeKey = "settings.volume";
        private const string LowQualityKey = "settings.lowQuality";
        private const string DefaultBike = "Dream";

        private readonly IProgressStore _store;
        private readonly bool _readable;

        public Progress(IProgressStore store) {
            _store = store;
            _readable = store.GetInt(VersionKey, Version) <= Version;
        }

        public int Stars(int level) => _readable ? Mathf.Clamp(_store.GetInt(StarsKey(level), 0), 0, 3) : 0;

        public bool IsOpen(int level) => level <= 1 || Stars(level - 1) > 0;

        public void Record(int level, int stars) {
            int best = Mathf.Max(Stars(level), Mathf.Clamp(stars, 0, 3));
            Write(() => _store.SetInt(StarsKey(level), best));
        }

        public string Bike {
            get => _readable ? _store.GetString(BikeKey, DefaultBike) : DefaultBike;
            set => Write(() => _store.SetString(BikeKey, value));
        }

        /// <summary>The palette swatch the bike is painted, -1 for its own colour.</summary>
        public int BikeColour {
            get => _readable ? _store.GetInt(BikeColourKey, -1) : -1;
            set => Write(() => _store.SetInt(BikeColourKey, value));
        }

        public float Volume {
            get => _readable ? Mathf.Clamp01(_store.GetFloat(VolumeKey, 1f)) : 1f;
            set => Write(() => _store.SetFloat(VolumeKey, Mathf.Clamp01(value)));
        }

        public bool LowQuality {
            get => _readable && _store.GetInt(LowQualityKey, 0) == 1;
            set => Write(() => _store.SetInt(LowQualityKey, value ? 1 : 0));
        }

        /// <summary>False until the player picks a quality: until then each platform keeps its own default level.</summary>
        public bool HasQualityChoice => _readable && _store.GetInt(LowQualityKey, -1) != -1;

        private static string StarsKey(int level) => $"level.{level}.stars";

        private void Write(System.Action change) {
            if (!_readable) {
                return;   // never overwrite a newer build's save
            }
            change();
            _store.SetInt(VersionKey, Version);
            _store.Save();
        }
    }
}
