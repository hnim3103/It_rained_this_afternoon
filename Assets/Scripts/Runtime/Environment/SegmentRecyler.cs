using UnityEngine;

namespace ItRained.Environment {
    /// <summary>Start Z of each street segment, the first one behind the start; segments that fall a full length behind jump to the front.</summary>
    public sealed class SegmentRecycler {
        private readonly float _length;

        public SegmentRecycler(int count, float length){
            _length = length;
            Positions = new float[count];
            for (int i = 0; i < count; i++) {
                Positions[i] = (i - 1) * length;   // one segment behind the start, so the mirrors see a street
            }
        }

        public float[] Positions { get; }

        public bool Update(float playerZ) {
            bool moved = false;
            int rear = Rearmost();
            while (Positions[rear] + _length < playerZ - _length) {
                Positions[rear] = Frontmost() + _length;
                moved = true;
                rear = Rearmost();
            }
            return moved;
        }

        private int Rearmost() {
            int rear = 0;
            for (int i = 1; i < Positions.Length; i++) {
                if (Positions[i] < Positions[rear]) {
                    rear = i;
                }
            }
            return rear;
        }

        private float Frontmost() {
            float front = Positions[0];
            for (int i = 1; i < Positions.Length; i++) {
                front = Mathf.Max(front, Positions[i]);
            }
            return front;
        }
    }
}