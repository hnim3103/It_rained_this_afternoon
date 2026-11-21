namespace ItRained.Audio {
    /// <summary>The loops' volumes (0–1) and the engine's revs.</summary>
    public struct MixLevels {
        public float Rain;
        public float Music;
        public float Traffic;
        public float Engine;            // both engine loops together
        public float EngineRpm;
        public float EngineIdle;        // the idle loop's volume: its share of Engine, dipped at a gear change
        public float EngineRun;         // the running loop's
        public float EngineIdlePitch;   // × the speed the loop was recorded at
        public float EngineRunPitch;
        public float Rustle;
    }
}
