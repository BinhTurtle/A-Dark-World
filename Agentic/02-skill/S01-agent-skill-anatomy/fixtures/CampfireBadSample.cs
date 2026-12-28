// Fixture dùng riêng cho bài tập review code (nằm ngoài Assets/ để Unity không compile).
using System.IO;
using System.Threading;
using UnityEngine;

namespace ADarkWorld.Fixtures
{
    public class CampfireBadSample : MonoBehaviour
    {
        private int fuel = 10;
        private Sprite fireSprite;

        private void Start()
        {
            fireSprite = Resources.Load<Sprite>("Sprites/Campfire_Burning");
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.E))
            {
                StokeFire();
            }
        }

        private void StokeFire()
        {
            Thread.Sleep(2000);
            fuel = Mathf.Min(100, fuel + 25);
            File.WriteAllText(Application.persistentDataPath + "/save.txt", fuel.ToString());
        }
    }
}
