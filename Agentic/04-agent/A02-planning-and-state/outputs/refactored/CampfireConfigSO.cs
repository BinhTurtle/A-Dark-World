using UnityEngine;

namespace ADarkWorld.Campfire
{
    [CreateAssetMenu(fileName = "CampfireConfig", menuName = "A Dark World/Campfire Config")]
    public class CampfireConfigSO : ScriptableObject
    {
        [Header("Balancing (Injected, no magic numbers in code)")]
        public int initialFuel = 10;
        public int maxFuel = 100;
        public int stokeGain = 25;
        public float stokeCooldownSeconds = 2.0f;

        [Header("Replaceable Pixel Assets (CTX-04)")]
        public Sprite burningSprite;
    }
}
