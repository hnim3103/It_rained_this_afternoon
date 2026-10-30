namespace ItRained.Core {
    /// <summary>GDD §5.6: one star for finishing, one for enough time left, one for staying dry and unembarrassed.</summary>
    public static class StarRating {
        private const float Tolerance = 1e-4f; // keeps exactly 20 % of the time from failing on float rounding

        public static int Count(float timeLeft, float timeLimit, float wetness, float wetLimit,
            float embarrassment, float embarrassmentLimit, StarTuning stars) {
            int count = 1;
            if (timeLeft + Tolerance >= stars.TimeShare * timeLimit) {
                count++;
            }
            if (wetness < stars.StatShare * wetLimit && embarrassment < stars.StatShare * embarrassmentLimit) {
                count++;
            }
            return count;
        }
    }
}