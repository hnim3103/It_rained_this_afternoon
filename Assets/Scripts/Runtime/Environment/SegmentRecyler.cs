using System;
using System.Linq;

namespace ItRained.Environment {
    /// <summary>Start Z of each street segment; segments that fall a full length behind jump to the front.</summary>
    public sealed class SegmentRecycler {
        private readonly float _length;

        public SegmentRecycler(int count, float length){
            _length = length;
            Positions = new float[count];
            for (int i = 0; i < count; i++) {
                Positions[i] = i * length;
            }
        }

        public float[] Positions { get; }

        public bool Update(float playerZ) {
            bool moved = false;
            int rear = Rearmost();
            while (Positions[rear] + _length < playerZ - _length) {
                Positions[rear] = Positions.Max() + _length;
                moved = true;
                rear = Rearmost();
            }
            return moved;
        }

        private int Rearmost() => Array.IndexOf(Positions, Positions.Min());
    }
}