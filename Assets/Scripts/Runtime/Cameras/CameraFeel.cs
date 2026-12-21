using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>FOV widens with speed; the view leans into the turn; the road buzzes and speed lines stream past near the top speed.</summary>
    public static class CameraFeel {
        public static float Fov(float speed, float maxSpeed, CameraTuning camera) =>
            Mathf.Lerp(camera.RestFov, camera.FastFov, maxSpeed > 0f ? speed / maxSpeed : 0f); // Lerp clamps

        private static float Share(float speed, float maxSpeed) => maxSpeed > 0f ? Mathf.Clamp01(speed / maxSpeed) : 0f;

        /// <summary>The eye's road buzz: smooth noise, its size growing with the square of the speed share.</summary>
        public static Vector3 Rumble(float speed, float maxSpeed, float time, CameraTuning camera) {
            float share = Share(speed, maxSpeed);
            float t = time * camera.RumbleFrequency;
            var noise = new Vector3(Mathf.PerlinNoise(t, 0.37f) - 0.5f, Mathf.PerlinNoise(0.71f, t) - 0.5f, 0f) * 2f;
            return noise * (camera.RumbleOffset * share * share);
        }

        /// <summary>Speed lines a second: none below SpeedLinesFrom of the top speed, rising to SpeedLinesRate at it.</summary>
        public static float SpeedLineRate(float speed, float maxSpeed, CameraTuning camera) =>
            camera.SpeedLinesRate * Mathf.InverseLerp(camera.SpeedLinesFrom, 1f, Share(speed, maxSpeed));

         // Heading + is outward (a left turn); a positive Z roll tilts the view left, into it.
         public static float Roll(float heading, float maxHeading, CameraTuning camera) =>
            maxHeading > 0f ? camera.MaxRoll * Mathf.Clamp(heading / maxHeading, -1f, 1f) : 0f;
    }
}