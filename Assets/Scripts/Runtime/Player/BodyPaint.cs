using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// Repaints a palette-coloured model (Docs/art_direction.md §4): every vertex on one swatch moves to another, on a
    /// copy of the mesh, so the shared model and every other bike keep their colours.
    /// </summary>
    public static class BodyPaint {
        private const float Same = 1e-7f;

        /// <summary>The centre of a swatch on Palette.png, as swatch_uv in the RawAssets build scripts.</summary>
        public static Vector2 SwatchUv(int swatch) => new Vector2((swatch % 8 + 0.5f) / 32f, 1f - (swatch / 8 + 0.5f) / 32f);

        /// <returns>a painted copy, or the mesh itself when nothing on it has that colour</returns>
        public static Mesh Repainted(Mesh mesh, int from, int to) {
            Vector2[] uv = mesh.uv;   // the model is imported with Read/Write on
            Vector2 body = SwatchUv(from);
            bool painted = false;
            for (int i = 0; i < uv.Length; i++) {
                if ((uv[i] - body).sqrMagnitude < Same) {
                    uv[i] = SwatchUv(to);
                    painted = true;
                }
            }
            if (!painted) {
                return mesh;
            }
            Mesh copy = Object.Instantiate(mesh);
            copy.name = mesh.name;
            copy.uv = uv;
            return copy;
        }
    }
}
