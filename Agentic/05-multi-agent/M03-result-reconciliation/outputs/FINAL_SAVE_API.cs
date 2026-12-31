using System;
using UnityEngine;

namespace ADarkWorld.Persistence
{
    public interface ISaveStorage
    {
        bool SaveJson(string slotKey, string jsonPayload);
        bool TryLoadJson(string slotKey, out string jsonPayload);
    }

    [Serializable]
    public class SaveSnapshot
    {
        public string version = "1.0.0";
        public string jsonPayload;
        public string savedAtUtc;
    }

    /// <summary>
    /// Reconciled WebGL-safe storage adapter (adopts Proposal B IndexedDB/PlayerPrefs
    /// backend while keeping a uniform typed SaveSnapshot contract; rejects Proposal A
    /// System.IO + Thread.Sleep based on check_static_bans.py evidence).
    /// </summary>
    public sealed class PlayerPrefsWebGLSaveAdapter : ISaveStorage
    {
        public bool SaveJson(string slotKey, string jsonPayload)
        {
            if (string.IsNullOrEmpty(slotKey) || jsonPayload == null)
            {
                return false;
            }
            var envelope = new SaveSnapshot
            {
                jsonPayload = jsonPayload,
                savedAtUtc = DateTime.UtcNow.ToString("O")
            };
            PlayerPrefs.SetString(slotKey, JsonUtility.ToJson(envelope));
            PlayerPrefs.Save(); // Triggers WebGL IndexedDB sync
            return true;
        }

        public bool TryLoadJson(string slotKey, out string jsonPayload)
        {
            jsonPayload = null;
            if (string.IsNullOrEmpty(slotKey) || !PlayerPrefs.HasKey(slotKey))
            {
                return false;
            }
            var envelope = JsonUtility.FromJson<SaveSnapshot>(PlayerPrefs.GetString(slotKey));
            jsonPayload = envelope != null ? envelope.jsonPayload : null;
            return jsonPayload != null;
        }
    }
}
