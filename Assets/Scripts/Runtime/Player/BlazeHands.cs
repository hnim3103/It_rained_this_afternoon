using System.Collections.Generic;
using Unity.Mathematics;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// The arithmetic around MediaPipe's two hand models (palm detector, then 21-point landmarker), after Unity's
    /// BlazeDetectionSample/Hand: anchors, the crops each model sees, picking up to two palms, and turning landmarks into
    /// the points hand-tracker.js gives the Web build (mirrored, in image widths, y up). No Unity objects, so EditMode
    /// tests run it. Image pixels here are y up from the bottom row, as Texture2D.GetPixels32 lists them.
    /// </summary>
    public static class BlazeHands {
        public const int DetectorSize = 192;
        public const int LandmarkerSize = 224;
        public const int AnchorCount = 2016;
        public const int BoxFloats = 18;          // centre x, y, width, height, then 7 palm keypoints x, y
        public const int LandmarkFloats = 63;     // 21 points x, y, z in landmarker pixels
        private const float RoiScale = 2.6f;      // MediaPipe's hand crop: the palm box grown to hold the fingers
        private const float MinScore = 0.5f;      // MediaPipe's default detection confidence
        private const float MaxOverlap = 0.3f;    // MediaPipe's palm suppression: a box overlapping a kept one is that hand
        private static readonly int[] PalmPoints = { 0, 5, 9, 13, 17 };

        public struct Palm {
            public float Score;
            public float2 Centre;   // detector pixels, y down
            public float Size;
            public float Rotation;
        }

        /// <summary>The detector's anchors (SSD, strides 8 and 16): 24×24 cells × 2, then 12×12 cells × 6, as 0–1 centres.</summary>
        public static float2[] Anchors() {
            var anchors = new float2[AnchorCount];
            int i = 0;
            foreach ((int grid, int perCell) in new[] { (24, 2), (12, 6) }) {
                for (int y = 0; y < grid; y++) {
                    for (int x = 0; x < grid; x++) {
                        for (int k = 0; k < perCell; k++) {
                            anchors[i++] = new float2((x + 0.5f) / grid, (y + 0.5f) / grid);
                        }
                    }
                }
            }
            return anchors;
        }

        /// <summary>Detector pixels (y down) to image pixels: the image centred in a square, letterboxed.</summary>
        public static float3x3 DetectorToImage(int width, int height) {
            float size = Mathf.Max(width, height);
            float scale = size / DetectorSize;
            return math.mul(Translation(0.5f * new float2(width - size, height + size)), Scale(new float2(scale, -scale)));
        }

        /// <summary>Landmarker pixels to image pixels: the palm's crop, grown and turned so the fingers point up.</summary>
        public static float3x3 LandmarkerToImage(float3x3 detectorToImage, Palm palm) {
            float scale = palm.Size / LandmarkerSize;
            float3x3 crop = math.mul(math.mul(math.mul(Translation(palm.Centre), Scale(new float2(scale, -scale))),
                Rotation(palm.Rotation)), Translation(-0.5f * new float2(LandmarkerSize, LandmarkerSize)));
            return math.mul(detectorToImage, crop);
        }

        /// <summary>Fills a size×size×3 model input (0–1 sRGB, rows top down) from the image, black outside it.</summary>
        public static void Sample(Color32[] pixels, int width, int height, float3x3 toImage, int size, float[] into) {
            for (int row = 0; row < size; row++) {
                for (int column = 0; column < size; column++) {
                    float2 at = math.mul(toImage, new float3(column, row, 1f)).xy;
                    int o = 3 * (row * size + column);
                    if (at.x < 0f || at.y < 0f || at.x > width || at.y > height) {
                        into[o] = into[o + 1] = into[o + 2] = 0f;
                        continue;
                    }
                    // bilinear between pixel centres, clamped at the edges
                    float fx = Mathf.Clamp(at.x - 0.5f, 0f, width - 1), fy = Mathf.Clamp(at.y - 0.5f, 0f, height - 1);
                    int x0 = (int)fx, y0 = (int)fy;
                    int x1 = Mathf.Min(x0 + 1, width - 1), y1 = Mathf.Min(y0 + 1, height - 1);
                    float tx = fx - x0, ty = fy - y0;
                    Color32 a = pixels[y0 * width + x0], b = pixels[y0 * width + x1];
                    Color32 c = pixels[y1 * width + x0], d = pixels[y1 * width + x1];
                    into[o] = Mix(a.r, b.r, c.r, d.r, tx, ty);
                    into[o + 1] = Mix(a.g, b.g, c.g, d.g, tx, ty);
                    into[o + 2] = Mix(a.b, b.b, c.b, d.b, tx, ty);
                }
            }
        }

        /// <summary>The detector's best palms, at most two that do not overlap, best first.</summary>
        public static List<Palm> FindPalms(float[] boxes, float[] scores, float2[] anchors, List<Palm> into) {
            into.Clear();
            var kept = new List<(int index, float score)>();
            for (int i = 0; i < scores.Length; i++) {
                float score = 1f / (1f + Mathf.Exp(-Mathf.Clamp(scores[i], -100f, 100f)));
                if (score >= MinScore) {
                    kept.Add((i, score));
                }
            }
            kept.Sort((a, b) => b.score.CompareTo(a.score));
            var chosen = new List<int>();
            foreach ((int index, float score) in kept) {
                if (chosen.Count == 2) {
                    break;
                }
                bool overlaps = false;
                foreach (int other in chosen) {
                    overlaps |= Overlap(boxes, anchors, index, other) > MaxOverlap;
                }
                if (!overlaps) {
                    chosen.Add(index);
                    into.Add(ToPalm(boxes, anchors, index, score));
                }
            }
            return into;
        }

        /// <summary>Landmarks to the Web build's points: mirrored x and y up, both in image widths (hand-tracker.js).</summary>
        public static void ToGamePoints(float[] landmarks, float3x3 landmarkerToImage, int width, float[] into) {
            for (int i = 0; i < HandPose.PointCount; i++) {
                float2 at = math.mul(landmarkerToImage, new float3(landmarks[3 * i], landmarks[3 * i + 1], 1f)).xy;
                into[2 * i] = 1f - at.x / width;
                into[2 * i + 1] = at.y / width;
            }
        }

        /// <summary>
        /// Writes the hands into the 88-float layout HandFrame reads, the hand further left in slot 0, and counts the
        /// result. Each hand is 42 game points.
        /// </summary>
        public static void Fill(float[] buffer, IReadOnlyList<float[]> hands, int count) {
            int first = count == 2 && PalmX(hands[1]) < PalmX(hands[0]) ? 1 : 0;
            for (int slot = 0; slot < 2; slot++) {
                int at = 2 + slot * (1 + 2 * HandPose.PointCount);
                buffer[at] = slot < count ? 1f : 0f;
                if (slot < count) {
                    System.Array.Copy(hands[slot == 0 ? first : 1 - first], 0, buffer, at + 1, 2 * HandPose.PointCount);
                }
            }
            buffer[1] += 1f;
        }

        private static float PalmX(float[] points) {
            float sum = 0f;
            foreach (int p in PalmPoints) {
                sum += points[2 * p];
            }
            return sum;
        }

        private static Palm ToPalm(float[] boxes, float2[] anchors, int index, float score) {
            int o = index * BoxFloats;
            float2 anchor = DetectorSize * anchors[index];
            float2 centre = anchor + new float2(boxes[o], boxes[o + 1]);
            float size = math.max(boxes[o + 2], boxes[o + 3]);
            float2 wrist = anchor + new float2(boxes[o + 4], boxes[o + 5]);        // keypoint 0
            float2 middle = anchor + new float2(boxes[o + 8], boxes[o + 9]);       // keypoint 2, the middle finger's base
            float2 up = math.normalizesafe(middle - wrist);
            return new Palm {
                Score = score,
                Centre = centre + 0.5f * size * up,
                Size = size * RoiScale,
                Rotation = 0.5f * math.PI - math.atan2(up.y, up.x),
            };
        }

        private static float Overlap(float[] boxes, float2[] anchors, int a, int b) {
            (float2 aMin, float2 aMax) = Bounds(boxes, anchors, a);
            (float2 bMin, float2 bMax) = Bounds(boxes, anchors, b);
            float2 inside = math.max(0f, math.min(aMax, bMax) - math.max(aMin, bMin));
            float shared = inside.x * inside.y;
            float union = Area(aMin, aMax) + Area(bMin, bMax) - shared;
            return union > 0f ? shared / union : 0f;
        }

        private static (float2, float2) Bounds(float[] boxes, float2[] anchors, int index) {
            int o = index * BoxFloats;
            float2 centre = DetectorSize * anchors[index] + new float2(boxes[o], boxes[o + 1]);
            float2 half = 0.5f * new float2(boxes[o + 2], boxes[o + 3]);
            return (centre - half, centre + half);
        }

        private static float Area(float2 min, float2 max) => (max.x - min.x) * (max.y - min.y);

        private static float Mix(byte a, byte b, byte c, byte d, float tx, float ty) =>
            Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(c, d, tx), ty) / 255f;

        private static float3x3 Translation(float2 delta) => new float3x3(1f, 0f, delta.x, 0f, 1f, delta.y, 0f, 0f, 1f);

        private static float3x3 Scale(float2 scale) => new float3x3(scale.x, 0f, 0f, 0f, scale.y, 0f, 0f, 0f, 1f);

        private static float3x3 Rotation(float theta) {
            float sin = math.sin(theta), cos = math.cos(theta);
            return new float3x3(cos, -sin, 0f, sin, cos, 0f, 0f, 0f, 1f);
        }
    }
}
