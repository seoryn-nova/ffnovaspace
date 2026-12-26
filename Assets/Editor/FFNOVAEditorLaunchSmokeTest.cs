#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace FFNOVA.EditorTests
{
    /// <summary>
    /// Opens the real Launcher scene in the project's declared Unity Editor,
    /// checks its required objects/components and missing MonoBehaviours, then
    /// returns a non-zero Editor exit code on failure. It does not modify or
    /// save scenes, prefabs, project settings, or gameplay assets.
    /// </summary>
    public static class EditorLaunchSmokeTest
    {
        private const string LauncherScenePath = "Assets/Scenes/Launcher.unity";

        private sealed class Requirement
        {
            public string GameObjectName;
            public string ComponentName;

            public Requirement(string gameObjectName, string componentName)
            {
                GameObjectName = gameObjectName;
                ComponentName = componentName;
            }
        }

        private static readonly Requirement[] Requirements =
        {
            new Requirement("UIRoot", "UIRoot"),
            new Requirement("Camera", "UICamera"),
            new Requirement("SDKManager", "SDKManager"),
            new Requirement("GameStartup", "GameStartup"),
            new Requirement("GarenaMSDK", "GarenaMSDKMgr"),
            new Requirement("AppsFlyerObject", "AppsFlyerObject"),
            new Requirement("Hint01", "UISprite"),
            new Requirement("Hint02", "UISprite"),
            new Requirement("GlobalUIEditorHelper", "GlobalUIEditorHelper"),
            new Requirement("ClickEffectPanel", "FrontEndClickEffect"),
            new Requirement("NetworkInitializer", "NetworkInitializer")
        };

        public static void Run()
        {
            int exitCode = 1;
            var report = new StringBuilder();
            string projectRoot = Directory.GetParent(Application.dataPath).FullName;
            string reportDirectory = Path.Combine(projectRoot, "FFNOVA_Diagnostics");
            string reportPath = Path.Combine(
                reportDirectory,
                "UNITY_LAUNCHER_SMOKE_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".txt");

            try
            {
                Directory.CreateDirectory(reportDirectory);
                report.AppendLine("FFNOVA UNITY LAUNCHER EDITOR SMOKE TEST");
                report.AppendLine("Timestamp: " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss zzz"));
                report.AppendLine("UnityVersion: " + Application.unityVersion);
                report.AppendLine("ProjectRoot: " + projectRoot);
                report.AppendLine("Scene: " + LauncherScenePath);
                report.AppendLine();

                if (!string.Equals(Application.unityVersion, "2018.4.11f1", StringComparison.Ordinal))
                    throw new InvalidOperationException("Expected Unity 2018.4.11f1; found " + Application.unityVersion);

                string sceneAbsolutePath = Path.Combine(projectRoot, LauncherScenePath);
                if (!File.Exists(sceneAbsolutePath))
                    throw new FileNotFoundException("Launcher scene file is missing.", sceneAbsolutePath);

                bool sceneInBuildSettings = false;
                foreach (EditorBuildSettingsScene buildScene in EditorBuildSettings.scenes)
                {
                    if (string.Equals(buildScene.path, LauncherScenePath, StringComparison.Ordinal) && buildScene.enabled)
                    {
                        sceneInBuildSettings = true;
                        break;
                    }
                }

                report.AppendLine("LauncherEnabledInBuildSettings: " + sceneInBuildSettings);
                if (!sceneInBuildSettings)
                    throw new InvalidOperationException("Launcher.unity is not enabled in EditorBuildSettings.");

                Scene scene = EditorSceneManager.OpenScene(LauncherScenePath, OpenSceneMode.Single);
                if (!scene.IsValid() || !scene.isLoaded)
                    throw new InvalidOperationException("Unity did not load Launcher.unity.");

                report.AppendLine("SceneLoaded: true");
                report.AppendLine("RootGameObjects: " + scene.rootCount);

                var objectsByName = new Dictionary<string, List<GameObject>>(StringComparer.Ordinal);
                var stack = new Stack<Transform>();
                foreach (GameObject root in scene.GetRootGameObjects())
                    stack.Push(root.transform);

                int missingScripts = 0;
                int totalGameObjects = 0;
                int totalMonoBehaviours = 0;

                while (stack.Count > 0)
                {
                    Transform current = stack.Pop();
                    GameObject go = current.gameObject;
                    totalGameObjects++;

                    List<GameObject> sameName;
                    if (!objectsByName.TryGetValue(go.name, out sameName))
                    {
                        sameName = new List<GameObject>();
                        objectsByName.Add(go.name, sameName);
                    }
                    sameName.Add(go);

                    missingScripts += GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(go);

                    MonoBehaviour[] behaviours = go.GetComponents<MonoBehaviour>();
                    totalMonoBehaviours += behaviours.Length;

                    for (int i = 0; i < current.childCount; i++)
                        stack.Push(current.GetChild(i));
                }

                report.AppendLine("TotalGameObjects: " + totalGameObjects);
                report.AppendLine("TotalMonoBehaviourSlots: " + totalMonoBehaviours);
                report.AppendLine("MissingMonoBehaviours: " + missingScripts);

                bool requirementsPassed = true;
                report.AppendLine();
                report.AppendLine("Required Launcher objects/components:");

                foreach (Requirement requirement in Requirements)
                {
                    List<GameObject> namedObjects;
                    bool objectFound = objectsByName.TryGetValue(requirement.GameObjectName, out namedObjects);
                    int componentMatches = 0;

                    if (objectFound)
                    {
                        foreach (GameObject go in namedObjects)
                        {
                            foreach (MonoBehaviour behaviour in go.GetComponents<MonoBehaviour>())
                            {
                                if (behaviour != null &&
                                    string.Equals(behaviour.GetType().Name, requirement.ComponentName, StringComparison.Ordinal))
                                {
                                    componentMatches++;
                                }
                            }
                        }
                    }

                    bool passed = objectFound && componentMatches > 0;
                    if (!passed)
                        requirementsPassed = false;

                    report.AppendLine(
                        (passed ? "[OK] " : "[MISSING] ") +
                        requirement.GameObjectName + " -> " +
                        requirement.ComponentName +
                        " (matches=" + componentMatches + ")");
                }

                if (missingScripts != 0)
                    throw new InvalidOperationException("Launcher contains " + missingScripts + " missing MonoBehaviour script reference(s).");

                int totalGameStartupComponents = 0;
                int enabledGameStartupComponents = 0;
                List<GameObject> startupObjects;
                if (objectsByName.TryGetValue("GameStartup", out startupObjects))
                {
                    foreach (GameObject startupObject in startupObjects)
                    {
                        foreach (MonoBehaviour behaviour in startupObject.GetComponents<MonoBehaviour>())
                        {
                            if (behaviour == null ||
                                !string.Equals(behaviour.GetType().Name, "GameStartup", StringComparison.Ordinal))
                                continue;

                            totalGameStartupComponents++;
                            if (behaviour.enabled && startupObject.activeInHierarchy)
                                enabledGameStartupComponents++;
                        }
                    }
                }

                report.AppendLine("GameStartupComponentSlots: " + totalGameStartupComponents);
                report.AppendLine("EnabledGameStartupComponents: " + enabledGameStartupComponents);
                if (enabledGameStartupComponents != 1)
                    throw new InvalidOperationException(
                        "Expected exactly one active GameStartup component; found " +
                        enabledGameStartupComponents + " enabled out of " + totalGameStartupComponents + ".");

                if (!requirementsPassed)
                    throw new InvalidOperationException("One or more required Launcher objects/components were not found.");

                report.AppendLine();
                report.AppendLine("RESULT: PASS");
                report.AppendLine("This test verifies Editor scene load and serialized component presence only.");
                report.AppendLine("It does not verify login, network protocol, gameplay, or online Clash Squad.");
                exitCode = 0;
            }
            catch (Exception exception)
            {
                report.AppendLine();
                report.AppendLine("RESULT: FAIL");
                report.AppendLine(exception.ToString());
                Debug.LogException(exception);
                exitCode = 1;
            }
            finally
            {
                try
                {
                    Directory.CreateDirectory(reportDirectory);
                    File.WriteAllText(reportPath, report.ToString(), new UTF8Encoding(false));
                    Debug.Log("FFNOVA Launcher smoke report: " + reportPath);
                }
                catch (Exception reportException)
                {
                    Debug.LogException(reportException);
                    exitCode = 1;
                }

                EditorApplication.Exit(exitCode);
            }
        }
    }
}
#endif
