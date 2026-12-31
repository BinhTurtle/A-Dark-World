using System.IO;
using System.Threading;
using UnityEngine;

public class FileSaveStorage
{
    private const int MaxRetries = 3;

    public bool Save(string json)
    {
        string path = Application.persistentDataPath + "/save.json";
        for (int attempt = 0; attempt < MaxRetries; attempt++)
        {
            try
            {
                File.WriteAllText(path, json);
                return true;
            }
            catch (IOException)
            {
                if (attempt == MaxRetries - 1) return false;
                Thread.Sleep(50);
            }
        }
        return false;
    }

    public string Load()
    {
        string path = Application.persistentDataPath + "/save.json";
        return File.Exists(path) ? File.ReadAllText(path) : string.Empty;
    }
}
