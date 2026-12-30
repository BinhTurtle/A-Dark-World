using UnityEngine;

namespace ADarkWorld.Legacy
{
    public class CampfireBadController : MonoBehaviour
    {
        private int fuel = 10;
        private int maxFuel = 100;
        private int woodCount = 3;

        void Update()
        {
            if (Input.GetKeyDown(KeyCode.E) && woodCount > 0)
            {
                Sprite s = Resources.Load<Sprite>("Sprites/Campfire_Burning");
                woodCount--;
                fuel = Mathf.Min(maxFuel, fuel + 25);
                Debug.Log("Stoked campfire: " + s.name);
            }
        }
    }
}
