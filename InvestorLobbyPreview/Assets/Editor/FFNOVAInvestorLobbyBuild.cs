#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Creates an isolated one-scene Android APK. Original project scenes and
/// PlayerSettings are restored after the build attempt.
/// </summary>
public static class FFNOVAInvestorLobbyBuild
{
    private const string ScenePath = "Assets/Scenes/FFNOVAInvestorLobby.unity";
    private const string OutputPath = "Builds/FFNOVA-Investor-Lobby.apk";

    [MenuItem("FFNOVA/Investor Preview/Prepare Preview Scene")]
    public static void PreparePreviewScene()
    {
        Directory.CreateDirectory("Assets/Scenes");
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.ambientLight = new Color(0.18f, 0.19f, 0.22f);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.Refresh();
        Debug.Log("FFNOVA Investor Lobby Preview scene prepared. Press Play to run the local lobby shell.");
    }

    [MenuItem("FFNOVA/Investor Preview/Build Android APK")]
    public static void BuildAndroidApk()
    {
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
        {
            if (!EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Android, BuildTarget.Android))
                throw new IOException("Could not switch Unity to Android. Check Android Build Support installation.");
            Debug.Log("Android target selected. Run this menu item again after Unity finishes switching platforms.");
            return;
        }

        Directory.CreateDirectory("Assets/Scenes");
        Directory.CreateDirectory("Builds");
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.ambientLight = new Color(0.18f, 0.19f, 0.22f);
        EditorSceneManager.SaveScene(scene, ScenePath);
        AssetDatabase.Refresh();

        string oldProductName = PlayerSettings.productName;
        string oldIdentifier = PlayerSettings.applicationIdentifier;
        string oldVersion = PlayerSettings.bundleVersion;
        UIOrientation oldOrientation = PlayerSettings.defaultInterfaceOrientation;
        ScriptingImplementation oldBackend = PlayerSettings.GetScriptingBackend(BuildTargetGroup.Android);
        AndroidArchitecture oldArchitectures = PlayerSettings.Android.targetArchitectures;
        AndroidSdkVersions oldMinSdk = PlayerSettings.Android.minSdkVersion;
        EditorBuildSettingsScene[] oldScenes = EditorBuildSettings.scenes;

        try
        {
            PlayerSettings.productName = "FFNOVA Investor Lobby Preview";
            PlayerSettings.applicationIdentifier = "com.ffnova.investorlobbypreview";
            PlayerSettings.bundleVersion = "0.1.0";
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.Mono2x);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel21;
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };

            string error = BuildPipeline.BuildPlayer(
                new[] { ScenePath }, OutputPath, BuildTarget.Android, BuildOptions.None);
            if (!string.IsNullOrEmpty(error))
                throw new IOException("Unity Android build failed: " + error);
            if (!File.Exists(OutputPath))
                throw new IOException("Unity reported no error but did not create " + OutputPath);

            Debug.Log("FFNOVA INVESTOR LOBBY APK CREATED: " + Path.GetFullPath(OutputPath));
            if (!Application.isBatchMode)
                EditorUtility.RevealInFinder(OutputPath);
        }
        finally
        {
            PlayerSettings.productName = oldProductName;
            PlayerSettings.applicationIdentifier = oldIdentifier;
            PlayerSettings.bundleVersion = oldVersion;
            PlayerSettings.defaultInterfaceOrientation = oldOrientation;
            PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, oldBackend);
            PlayerSettings.Android.targetArchitectures = oldArchitectures;
            PlayerSettings.Android.minSdkVersion = oldMinSdk;
            EditorBuildSettings.scenes = oldScenes;
        }
    }
}
#endif
