using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Threading;
using COW.GamePlay;
using GCommon;
using ProtoBuf.Meta;
using TsiU;
using UnityEngine;

namespace COW
{
    /// <summary>
    /// Managed reconstruction of the Free Fire 1.62.2 Launcher bootstrap.
    /// IL2CPP runtime-class guards and pointer-offset writes were removed.
    /// The obfuscated EnableTP network/anti-tamper call is deliberately not
    /// fabricated; it remains an explicit recovery gap.
    /// </summary>
    public class GameStartup : MonoBehaviour
    {
        public enum EGameServerAddress
        {
            LOCAL_SERVER,
            SBT_SERVER,
            LIVE_SERVER,
            IOS_SERVER,
            RCT_SERVER,
            PREVIEW_SERVER,
            BETA_SERVER,
            EXP_SERVER,
            ART_SERVER,
            DESIGN_SERVER,
            ACTION_SERVER
        }

        public static GameStartup instance;

        private bool m_IsEnterGame;
        public bool UseAssetBundle;
        public bool MuteSound;
        public string DevId;
        public bool ShowDebugInfo;
        public EGameServerAddress m_gameServer;
        public string CDNAddr;
        public string VerAddr;
        public string GatewayAddr;
        public bool SkipVersionCheck;
        public bool ShowTutorial;
        public ShaderVariantCollection ShaderCollection;

        private COWGameEntry m_MainEntry;
        private UILauncherController m_LaucherController;
        private string m_ExpansionPath;
        private readonly string[] DONT_DESTROY_RESOURCES;

        private string LocalLanguageCheckFlag
        {
            get { return PlayerPrefsUtil.GetString("CHECK_AND_ADJUST_LANGUAGE_FLAG"); }
            set { PlayerPrefsUtil.SetString("CHECK_AND_ADJUST_LANGUAGE_FLAG", value); }
        }

        private string RemoteLanguageCheckFlag
        {
            get
            {
                return !string.IsNullOrEmpty(GameConfig.LanguageCheckFlag)
                    ? GameConfig.LanguageCheckFlag
                    : GameVarDef.LanguageCheckFlag;
            }
        }

        public GameStartup()
        {
            ShowDebugInfo = true;
            DevId = string.Empty;
            CDNAddr = "https://freefiremobile-a.akamaihd.net/sbt/ABHotUpdates/";
            VerAddr = "http://10.21.248.178/";
            GatewayAddr = "http://10.21.248.113:39001/";
            SkipVersionCheck = true;
            DONT_DESTROY_RESOURCES = new[] { "Avatar/AssetIndexer" };
        }

        private void Awake()
        {
            instance = this;
            Thread.CurrentThread.CurrentCulture = CultureInfo.InvariantCulture;
            QualitySettings.antiAliasing = 0;
            UnityThread.Init();

            NGUITools.OnLog = HandleNGUILog;
            LocalNotificationManager.Init();

            Debugger.EnableLog = false;
            Debugger.LogToFile = false;
            Debugger.EnableProfilerLog = false;
            Application.SetStackTraceLogType(LogType.Log, StackTraceLogType.None);
            Application.SetStackTraceLogType(LogType.Warning, StackTraceLogType.None);
            Application.SetStackTraceLogType(LogType.Error, StackTraceLogType.None);

            if (Debugger.LogToFile)
            {
                gameObject.AddComponent<DebuggerFileOutput>();
                gameObject.AddComponent<ProfilerFileOutput>();
            }

            Screen.sleepTimeout = -1;
            SceneGraphicsQuality.ResetScreenSize();

            RuntimeTypeModel.Default.AutoCompile = false;
            RuntimeTypeModel.Default.InternStrings = false;
            UIUtils.InitNGUINotchSetting();
        }

        private void Start()
        {
            // The original EnableTP branch invokes an obfuscated native network
            // protection routine. Its call target has not been recovered safely;
            // do not replace it with a guessed or no-op security implementation.
            if (PlayerPrefsUtil.GetInt("EnableTP") >= 1)
                Debugger.LogWarning("EnableTP native protection routine is not yet restored.");

            PlatformUtility.PlatformUtilityOption option =
                new PlatformUtility.PlatformUtilityOption();
            string packageName = PlatformUtility_Android.BuildVariant_PackageName();
            option.AndroidFileProviderAuthorities = packageName + ".fileprovider";
            PlatformUtility.Init(option);

            PermissionUtility.RequestCriticalPermissions(
                delegate(Dictionary<PermissionUtility.Permission, bool> result)
                {
                    BugReport.Init();
                    ShopeeUtility.AfterAppLaunch();
                    Debugger.Log("CheckAndDownloadOBB");
                    StartCoroutine(CheckAndDownloadOBB());
                });
        }

        private void Update()
        {
            if (!m_IsEnterGame && Input.GetKeyDown(KeyCode.Escape))
                Application.Quit();
        }

        public void Quit(string reason)
        {
            Application.Quit();
        }

        private void OnApplicationQuit()
        {
            ResHotUpdater updater = TSingleton<ResHotUpdater>.instance;
            if (updater != null)
                updater.Clear();
            NGUITools.m_HasNotch = false;
        }

        protected IEnumerator CheckAndDownloadOBB()
        {
            if (!GooglePlayDownloader.RunningOnAndroid())
                yield break;

            m_ExpansionPath = GooglePlayDownloader.GetExpansionFilePath();
            if (string.IsNullOrEmpty(m_ExpansionPath))
            {
                Debugger.Log("External storage is not available!");
                yield break;
            }

            string mainObbPath = GooglePlayDownloader.GetMainOBBPath(m_ExpansionPath);
            Debugger.Log("ExpPath:" + m_ExpansionPath);
            Debugger.Log("Main:" + (mainObbPath ?? " NOT AVAILABLE"));

            if (!string.IsNullOrEmpty(mainObbPath))
            {
                Debug.Log("obb mainPath != null, load scene");
                StartGame();
                yield break;
            }

            Debugger.Log("FetchOBB");
            AppsFlyerMgr.TrackEventObbDownload(Application.systemLanguage.ToString());
            GooglePlayDownloader.FetchOBB();
            StartCoroutine(WaitingForFetchingOBB());
        }

        protected IEnumerator WaitingForFetchingOBB()
        {
            while (string.IsNullOrEmpty(GooglePlayDownloader.GetMainOBBPath(m_ExpansionPath)))
                yield return new WaitForSeconds(0.5f);

            int delay = GameVarDef.RelaunchDelayAfterObbDownloadedMS;
            Debugger.Log("@GameStartup.WaitingForFetchingOBB(): obb downloaded, relaunching after " + delay + " ms");
            if (!PlatformUtility_Android.Relaunch(0L))
                Application.Quit();
        }

        private void CheckAndAdjustLanguage()
        {
            string localFlag = LocalLanguageCheckFlag;
            string remoteFlag = RemoteLanguageCheckFlag;
            if (string.Equals(localFlag, remoteFlag, StringComparison.Ordinal))
                return;

            Debugger.Log("@GameStartup.CheckAndAdjustLanguage(): local: " + localFlag + ", remote: " + remoteFlag);
            LocalLanguageCheckFlag = remoteFlag;

            if (GameConfig.CurrentLang != LocLang.Arabic &&
                Application.systemLanguage == SystemLanguage.Arabic)
            {
                Debugger.Log("@GameStartup.CheckAndAdjustLanguage(): switch current language to Arabic");
                GameConfig.CurrentLang = LocLang.Arabic;
            }
        }

        public void StartGame()
        {
            GameEngine.BugReportSetKeyValue = BugReport.SetKeyValue;
            GameConfig.Reset();
            GameConfig.CurrentLang = GameSettingData.GetLoclizationLanguage();

            if (GameConfig.CurrentLang == LocLang.SimplifiedChinese)
            {
                GameSettingData.SetLoclizationLanguage(LocLang.English);
                GameConfig.CurrentLang = LocLang.English;
            }

            CheckAndAdjustLanguage();

            if (GameConfig.EnableRemoteConsole)
                RemoteConsoleBase.instance.InitRemoteConsoleServer();

            DontDestroyOnLoad(gameObject);

            GameObject locGlobalPrefab = ResourceManager.LauncherLoadResource(ResourceManager.LocGlobalURL) as GameObject;
            if (locGlobalPrefab == null)
                throw new InvalidOperationException("Global localization prefab is missing: " + ResourceManager.LocGlobalURL);

            LocGlobalComponent globalLoc = locGlobalPrefab.GetComponent<LocGlobalComponent>();
            TSingleton<LocManager>.instance.Init(globalLoc, GameConfig.CurrentLang);

            UnityEngine.Object locLauncher = ResourceManager.LauncherLoadResource(ResourceManager.LocLauncherURL);
            if (locLauncher == null)
                throw new InvalidOperationException("Launcher localization resource is missing: " + ResourceManager.LocLauncherURL);
            TSingleton<LocManager>.instance.AddTranslation(locLauncher.ToString());

            TSingleton<HttpManager>.instance.Init();
            TSingleton<HttpManager>.instance.SetImpl(HttpRequestMonitor.Instance);

            UIPanel.removeRigidbody = GameVarDef.RemoveUIRigidbody;
            PlatformUtility.SetTakenScreenshotCallback(EventLogger.OnSystemScreenShot);

            StartLauncher(false);
            m_IsEnterGame = true;
        }

        public void Restart()
        {
            if (m_MainEntry != null)
                m_MainEntry.Paused = true;

            UIModelManager manager = SingletonModule<UIModelManager>.instance;
            UIModelLogin model = manager != null ? manager.GetModel<UIModelLogin>() : null;
            if (model != null)
                model.RequestLogout(UIModelLogin.ELogoutType.Exception);

            TSingleton<HttpManager>.instance.Clear();
            UMAAssetIndexer.Cleanup();
            TSingleton<ResourceManager>.instance.Cleanup();
            SingletonModuleAppContext.CleanupModules();
            StartLauncher(true);
        }

        public void CloseLauncher()
        {
            if (m_LaucherController == null)
                return;

            m_LaucherController.Close();
            m_LaucherController = null;
        }

        public void StartLauncher(bool isRestart)
        {
            GameObject root = GameObject.Find("UIRoot");
            if (root == null)
                throw new InvalidOperationException("Launcher root GameObject 'UIRoot' was not found.");

            UIBaseScene.UIRoot = root.transform;
            string launcherPath = ResourceManager.UILauncherURL;
            m_LaucherController = CreateUI<UILauncherController>(UIBaseScene.UIRoot, launcherPath);
            if (m_LaucherController == null)
                throw new InvalidOperationException("Launcher controller prefab could not be instantiated: " + launcherPath);

            m_LaucherController.IsRestart = isRestart;
            m_LaucherController.OnLaunchGame = delegate { LaunchGame(isRestart); };
            m_LaucherController.OnCreateMessageBox =
                delegate(string path, Type type) { return CreateUI(UIBaseScene.UIRoot, path, type); };
            m_LaucherController.UIOpen();
        }

        private void LaunchGame(bool isSoftRestart)
        {
            ResourceManager resources = TSingleton<ResourceManager>.instance;
            if (resources == null)
            {
                Debugger.LogError("LaunchGame failed: ResourceManager singleton is unavailable.");
                return;
            }

            if (!resources.Init(GameConfig.UseAssetBundle, DONT_DESTROY_RESOURCES))
                return;

            if (isSoftRestart)
            {
                if (m_MainEntry != null)
                    m_MainEntry.Restart();
                return;
            }

            GameObject gameEntryObject = UnityEngine.Object.Instantiate(
                resources.GetResource("Main/GameEntry")) as GameObject;
            if (gameEntryObject == null)
                throw new InvalidOperationException("Cannot find game entrance, check the GameEntry path");

            DontDestroyOnLoad(gameEntryObject);
            m_MainEntry = gameEntryObject.GetComponent<COWGameEntry>();
            if (m_MainEntry == null)
                throw new InvalidOperationException("Main/GameEntry prefab has no COWGameEntry component.");

            Debugger.Log("gameEntry init finish");
        }

        public void GetConfigServerData()
        {
            if (m_gameServer == EGameServerAddress.LOCAL_SERVER)
                return;

            ConfigDataManager manager = SingletonModule<ConfigDataManager>.instance;
            if (manager == null)
                return;

            // The recovered body lost the original string-key operand. The enum name
            // is used as a conservative key; verify this against the original config
            // table before enabling non-local server selection.
            ServerSettingsData data = manager.GetData<ServerSettingsData>(m_gameServer.ToString());
            if (data != null && !string.IsNullOrEmpty(data.ServerAdd))
                GatewayAddr = data.ServerAdd;
        }

        private T CreateUI<T>(Transform root, string path) where T : UIBaseController
        {
            GameObject prefab = ResourceManager.LauncherLoadResource(path) as GameObject;
            if (prefab == null)
            {
                Debugger.LogError("CreateUI failed: prefab is missing: " + path);
                return null;
            }

            GameObject instanceObject = Instantiate(prefab);
            if (instanceObject == null)
                return null;

            Transform child = instanceObject.transform;
            child.SetParent(root, false);
            child.localPosition = Vector3.zero;
            child.localScale = Vector3.one;
            return instanceObject.GetComponent<T>();
        }

        private UIBaseController CreateUI(Transform root, string path, Type classType)
        {
            GameObject prefab = ResourceManager.LauncherLoadResource(path) as GameObject;
            if (prefab == null)
            {
                Debugger.LogError("CreateUI failed: prefab is missing: " + path);
                return null;
            }

            GameObject instanceObject = Instantiate(prefab);
            if (instanceObject == null)
                return null;

            Transform child = instanceObject.transform;
            child.SetParent(root, false);
            child.localPosition = Vector3.zero;
            child.localScale = Vector3.one;

            if (classType == null || !typeof(UIBaseController).IsAssignableFrom(classType))
                return null;

            return instanceObject.AddComponent(classType) as UIBaseController;
        }

        private static void HandleNGUILog(DebugLogType logType, string content)
        {
            if (logType == DebugLogType.DebugLogTypeNormal)
                Debugger.Log(content);
            else if (logType == DebugLogType.DebugLogTypeError)
                Debugger.LogError(content);
        }
    }
}