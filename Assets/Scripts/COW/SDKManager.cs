using System.Collections.Generic;
using GCommon;
using GarenaMSDK;
using UnityEngine;

namespace COW
{
    /// <summary>
    /// Managed reconstruction of the Free Fire 1.62.2 SDK selection and
    /// Garena login bridge. IL2CPP class-init guards and absolute native
    /// lookup-table reads were replaced by CLR initialization and a managed
    /// mapping derived from the original IsSupported bit mask.
    /// </summary>
    public class SDKManager : MonoBehaviour
    {
        private const string PlayerPrefKeyPlatformType = "SDKPlatformType";
        private const int GarenaPlatformMask = 0xDBA;

        // Decoded from the original ARMv7 table at VA 0x038C63A0.
        // Each 32-bit entry is XOR-obfuscated with 0x1F1F1F1F in the ELF.
        // Platform indices 2, 6 and 9 map to SDKType.Unknown, not SDKType.None.
        private static readonly SDKType[] SDKTypesByPlatform =
        {
            SDKType.None, SDKType.Garena, SDKType.Unknown, SDKType.Garena,
            SDKType.Garena, SDKType.Garena, SDKType.Unknown, SDKType.Garena,
            SDKType.Garena, SDKType.Unknown, SDKType.Garena, SDKType.Garena
        };

        private static SDKManager _instance;

        private PlatformType m_PlatformType;
        private string openID;
        private string token;

        private static readonly Dictionary<PlatformType, string> _AppsFlyerAccountTypes =
            new Dictionary<PlatformType, string>
            {
                { PlatformType.Guest, "guest login" },
                { PlatformType.GarenaGuest, "guest login" },
                { PlatformType.GarenaFacebook, "facebook login" },
                { PlatformType.GarenaHuawei, "huawei login" },
                { PlatformType.VK, "vkontakte login" },
                { PlatformType.GarenaGoogle, "google login" },
                { PlatformType.GarenaApple, "apple login" },
                { PlatformType.GarenaTwitter, "twitter login" }
            };

        public static SDKManager Instance
        {
            get { return _instance; }
        }

        public PlatformType PlatformType
        {
            get { return m_PlatformType; }
            set
            {
                m_PlatformType = value;
                SavePlatformType(value);
            }
        }

        public string OpenID
        {
            get
            {
                if (m_PlatformType != PlatformType.Guest)
                    return openID;

                UIModelManager manager = SingletonModule<UIModelManager>.instance;
                UIModelLogin model = manager != null ? manager.GetModel<UIModelLogin>() : null;
                return model != null ? model.DeviceUniqueIdentifier : string.Empty;
            }
            set { openID = value; }
        }

        public string Token
        {
            get
            {
                // The native build's guest path yielded no account token.
                // Original getter dereferences a null string pointer for Guest,
                // which decompiles to a null reference rather than an empty string.
                return m_PlatformType == PlatformType.Guest ? null : token;
            }
            set { token = value; }
        }

        public SDKManager()
        {
            m_PlatformType = PlatformType.Unknown;
            openID = string.Empty;
            // token intentionally remains null, matching the original field default.
        }

        private void Awake()
        {
            _instance = this;
            DontDestroyOnLoad(gameObject);
        }

        private void Start()
        {
        }

        private void Update()
        {
        }

        public bool IsSupported(PlatformType platform)
        {
            int value = (int)platform;
            if (value < 0 || value > 11)
                return false;

            int bit = 1 << value;
            if ((GarenaPlatformMask & bit) == 0)
                return false;

            GarenaMSDKMgr manager = GarenaMSDKMgr.Instance;
            return manager != null && manager.PlatformAvailable((AccountPlatform)platform);
        }

        public void InitSDK(PlatformType platform, bool force = false)
        {
            m_PlatformType = platform;
            SavePlatformType(platform);

            if (GetCurrentSDKType() != SDKType.Garena)
                return;

            GarenaMSDKMgr manager = GarenaMSDKMgr.Instance;
            if (manager == null)
                return;

            manager.EnableDebugLog = GameConfig.GMSDKEnableDebugLog;
            manager.InitSDK(
                GameConfig.garenaAppId,
                GameConfig.GarenaAppKey,
                GameConfig.GarenaPushAppKey,
                GameConfig.garenaProduction,
                force);

            if (!string.IsNullOrEmpty(GameConfig.GoogleClientID))
                GarenaMSDKMgr.SetGoogleClientID(GameConfig.GoogleClientID);
        }

        public void PCForceInitSDK(PlatformType platform)
        {
            InitSDK(platform, true);
        }

        public void InitBindSDK(PlatformType platform)
        {
            int value = (int)platform;
            if (value < 0 || value > 11 || (GarenaPlatformMask & (1 << value)) == 0)
                return;

            GarenaMSDKMgr manager = GarenaMSDKMgr.Instance;
            if (manager == null)
                return;

            manager.InitSDK(
                GameConfig.garenaAppId,
                GameConfig.GarenaAppKey,
                GameConfig.GarenaPushAppKey,
                GameConfig.garenaProduction);

            if (!string.IsNullOrEmpty(GameConfig.GoogleClientID))
                GarenaMSDKMgr.SetGoogleClientID(GameConfig.GoogleClientID);
        }

        public void LogoutSDK()
        {
            if (GetCurrentSDKType() != SDKType.Garena)
                return;

            GarenaMSDKMgr manager = GarenaMSDKMgr.Instance;
            if (manager == null)
                return;

            manager.Logout();
            if (manager.Platform == AccountPlatform.Guest && GameConfig.ResetGuest)
            {
                Debugger.Log("@SDKManager.LogoutSDK(): reset guest by localConfig.json");
                manager.ResetGuest();
            }
        }

        public static string AppsFlyerAccountType(PlatformType platform)
        {
            string value;
            return _AppsFlyerAccountTypes.TryGetValue(platform, out value) ? value : null;
        }

        public static SDKType GetSDKType(PlatformType platform)
        {
            int value = (int)platform;
            if (value < 0 || value >= SDKTypesByPlatform.Length)
                return SDKType.Unknown;

            return SDKTypesByPlatform[value];
        }

        public SDKType GetCurrentSDKType()
        {
            return GetSDKType(m_PlatformType);
        }

        public PlatformType GetCachePlatformType()
        {
            return LoadPlatformType();
        }

        public SDKType GetCacheSDKType()
        {
            return GetSDKType(LoadPlatformType());
        }

        private void SavePlatformType(PlatformType platformType)
        {
            PlayerPrefsUtil.SetInt(PlayerPrefKeyPlatformType, (int)platformType, global: true);
        }

        private PlatformType LoadPlatformType()
        {
            return (PlatformType)PlayerPrefsUtil.GetInt(PlayerPrefKeyPlatformType, -1, global: true);
        }
    }
}