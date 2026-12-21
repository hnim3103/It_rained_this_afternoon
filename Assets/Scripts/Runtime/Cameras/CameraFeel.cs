using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>FOV widens with speed; the view leans into the turn; the road buzzes and speed lines stream past near the top speed.</summary>
    public static class CameraFeel {
        public static float Fov(float speed, float maxSpeed, CameraTuning camera) =>
            Mathf.Lerp(camera.RestFov, camera.FastFov, maxSpeed > 0f ? speed / maxSpeed : 0f); // Lerp clamps

        /// <summary>
        /// A damped spring toward target (frequency in Hz, damping 1 = critical): under 1 it swings past and settles, the
        /// follow-through of Disney's principles. Semi-implicit Euler in steps of 1/120 s, so large frames stay stable.
        /// </summary>
        public static void Spring(ref float value, ref float velocity, float target, float frequency, float damping, float dt) {
            float omega = 2f * Mathf.PI * frequency;
            int steps = Mathf.CeilToInt(dt * 120f);
            float h = steps > 0 ? dt / steps : 0f;
            for (int i = 0; i < steps; i++) {
                velocity += (omega * omega * (target - value) - 2f * damping * omega * velocity) * h;
                value += velocity * h;
            }
        }

        private static float Share(float speed, float maxSpeed) => maxSpeed > 0f ? Mathf.Clamp01(speed / maxSpeed) : 0f;

        /// <summary>The eye's road buzz: smooth noise, its size growing with the square of the speed share.</summary>
        public static Vector3 Rumble(float speed, float maxSpeed, float time, CameraTuning camera) {
            float share = Share(speed, maxSpeed);
            float t = time * camera.RumbleFrequency;
            var noise = new Vector3(Mathf.PerlinNoise(t, 0.37f) - 0.5f, Mathf.PerlinNoise(0.71f, t) - 0.5f, 0f) * 2f;
            return noise * (camera.RumbleOffset * share * share);
        }

        /// <summary>0 below SpeedLinesFrom of the top speed, 1 at it: how much of the speed lines and the speed look show.</summary>
        public static float FastShare(float speed, float maxSpeed, CameraTuning camera) =>
            Mathf.InverseLerp(camera.SpeedLinesFrom, 1f, Share(speed, maxSpeed));

        /// <summary>Speed lines a second: none below SpeedLinesFrom of the top speed, rising to SpeedLinesRate at it.</summary>
        public static float SpeedLineRate(float speed, float maxSpeed, CameraTuning camera) =>
            camera.SpeedLinesRate * FastShare(speed, maxSpeed, camera);

         // Heading + is outward (a left turn); a positive Z roll tilts the view left, into it.
         public static float Roll(float heading, float maxHeading, CameraTuning camera) =>
            maxHeading > 0f ? camera.MaxRoll * Mathf.Clamp(heading / maxHeading, -1f, 1f) : 0f;
    }
}