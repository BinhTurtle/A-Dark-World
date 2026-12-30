namespace ADarkWorld.Campfire
{
    /// <summary>Pure C# fuel state testable in Unity EditMode without MonoBehaviour.</summary>
    public class CampfireFuelState
    {
        public int Fuel { get; private set; }
        private readonly int _maxFuel;
        private readonly int _stokeGain;

        public CampfireFuelState(int initialFuel, int maxFuel, int stokeGain)
        {
            _maxFuel = maxFuel;
            _stokeGain = stokeGain;
            Fuel = initialFuel < 0 ? 0 : (initialFuel > maxFuel ? maxFuel : initialFuel);
        }

        public bool TryStoke(ref int woodCount)
        {
            if (woodCount <= 0 || Fuel >= _maxFuel)
            {
                return false;
            }
            woodCount--;
            int next = Fuel + _stokeGain;
            Fuel = next > _maxFuel ? _maxFuel : next;
            return true;
        }
    }
}
