using System;
using UnityEngine;

namespace ADarkWorld.Save
{
    [Serializable]
    public sealed class SaveSnapshot
    {
        public int version = 1;
        public string sceneId;
        public int hp;
        public long savedAtUtc;
    }

    public interface IWebGLSaveStorage
    {
        bool Save(string slotKey, SaveSnapshot snapshot);
        bool TryLoad(string slotKey, out SaveSnapshot snapshot);
        void Delete(string slotKey);
    }

    public sealed class PlayerPrefsSaveAdapter : IWebGLSaveStorage
    {
        public bool Save(string slotKey, SaveSnapshot snapshot)
        {
            if (string.IsNullOrEmpty(slotKey) || snapshot == null) return false;
            PlayerPrefs.SetString(slotKey, JsonUtility.ToJson(snapshot));
            PlayerPrefs.Save(); // Flush to WebGL IndexedDB
            return true;
        }

        public bool TryLoad(string slotKey, out SaveSnapshot snapshot)
        {
            snapshot = null;
            if (string.IsNullOrEmpty(slotKey) || !PlayerPrefs.HasKey(slotKey)) return false;
            snapshot = JsonUtility.FromJson<SaveSnapshot>(PlayerPrefs.GetString(slotKey));
            return snapshot != null;
        }

        public void Delete(string slotKey)
        {
            if (string.IsNullOrEmpty(slotKey)) return;
            PlayerPrefs.DeleteKey(slotKey);
            PlayerPrefs.Save();
        }
    }
}
