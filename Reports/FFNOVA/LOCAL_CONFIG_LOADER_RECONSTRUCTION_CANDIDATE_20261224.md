# FFNOVA 1.62.2 — Local Config Loader Reconstruction Candidate

Date: 2026-12-24
Source: room_maps recovery output, run 51529224803, artifact 17745053191.
Class: `COW.GameConfig`
Method: `ReadUrlFromLocalConfig()`

## Facts directly visible in recovered body

The output establishes the following execution path:
1. Builds a path from `Application.persistentDataPath` and the literal `localConfig.json`.
2. Logs `Load Local Config File From ` plus the resulting path.
3. Checks `File.Exists(path)`.
4. When the file exists, reads it using `File.ReadAllText(path)`.
5. Calls `JsonUtility.FromJson<LocalConfig>(text)`.
6. Logs `Load Local Config: ` plus the file contents.
7. When the file does not exist, logs `Couldn't Find Local Config File` and returns null.

The nested `LocalConfig` class has fields for `VerAddr`, `CDNAddr`, `ServerAddr`, `MajorServerAddr`, `LogServerAddr`, `NetworkLogServerAddr`, `AppStoreAddr`, `ClientIP`, and `_Country`, among others. This confirms the method loads local endpoint/region configuration data.

## Candidate clean C#

```csharp
private static LocalConfig ReadUrlFromLocalConfig()
{
    string path = Path.Combine(Application.persistentDataPath, "localConfig.json");

    Debugger.Log("Load Local Config File From " + path);

    if (!File.Exists(path))
    {
        Debugger.LogWarning("Couldn't Find Local Config File");
        return null;
    }

    string json = File.ReadAllText(path);
    Debugger.Log("Load Local Config: " + json);

    return JsonUtility.FromJson<LocalConfig>(json);
}
```

## Confidence boundary

The file path, existence check, read call, JSON parser invocation, and both log messages are visible in the recovered method body. However, MC2IL emitted:
`object result = default; return (LocalConfig)result;`
after the `JsonUtility.FromJson<LocalConfig>(text)` call. Therefore the actual return-value flow was lost by the current CIL-to-C# reconstruction. Returning the result of `FromJson` is the most likely intended implementation, but it remains a reconstruction candidate until the underlying CIL stack/return-value flow is inspected.

Do not use this candidate to configure a live production server without checking the original CIL and the caller behavior. Do not hardcode any endpoint values; the loader is designed to read them from a local JSON file.
