namespace ItRained.Core {
    /// <summary>The run's outcome decides the scene; every scene but Victory starts with a fade to the destination.</summary>
    public static class ArrivalScenes {
        public static ArrivalScene For(RunOutcome outcome) {
            switch (outcome) {
                case RunOutcome.Late: return ArrivalScene.Late;
                case RunOutcome.Soaked: return ArrivalScene.Soaked;
                case RunOutcome.Embarressed: return ArrivalScene.Embarrassed;
                default: return ArrivalScene.Victory;   // Won; Playing never arrives
            }
        }

        public static bool Fades(ArrivalScene scene) => scene != ArrivalScene.Victory;
    }
}
