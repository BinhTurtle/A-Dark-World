// Fixture kiểm thử S03: code thuần C# sạch, không vi phạm WebGL/Input/Asset (nằm ngoài Assets/).
using System;

namespace ADarkWorld.Fixtures
{
    [Serializable]
    public struct InventoryRulesConfig
    {
        public int maxSlots;
        public int maxStackPerSlot;
    }

    public sealed class CleanInventoryLogic
    {
        private readonly InventoryRulesConfig _config;
        private int _woodCount;

        public CleanInventoryLogic(InventoryRulesConfig config, int initialWood = 0)
        {
            _config = config;
            _woodCount = Math.Max(0, initialWood);
        }

        public int WoodCount => _woodCount;

        public bool TryConsumeWood(int amount)
        {
            if (amount <= 0 || _woodCount < amount)
            {
                return false;
            }

            _woodCount -= amount;
            return true;
        }
    }
}
