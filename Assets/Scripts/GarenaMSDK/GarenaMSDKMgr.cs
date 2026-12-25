using System;
using System.Reflection;
using UnityEngine;

namespace GarenaMSDK
{
    /// <summary>
    /// Managed reconstruction of the original Free Fire 1.62.2 Garena SDK bridge.
    /// The IL2CPP class-init guards and native field-offset access were removed;
    /// all SDK operations remain routed through the original SdkUnity/SDKLogin/SDKBind APIs.
    /// </summary>
    public class GarenaMSDKMgr : MonoBehaviour
    {
        public bool EnableDebugLog;

        private string appId;
        private string appKey;
        private string appPushKey;
        private SDKLogin sdkLogin;
        private SDKBind sdkBind;

        private static GarenaMSDKMgr instance;
        private static bool InitFlag;

        public string GuestOpenID { get; set; }
        public string GuestAccessToken { get; set; }
        public string OpenID { get; set; }
        public string AccessToken { get; set; }
        public AccountPlatform Platform { get; set; }

        public static GarenaMSDKMgr Instance
        {
            get { return instance; }
        }

        public GarenaMSDKMgr()
        {
            sdkLogin = new SDKLogin();
            sdkBind = new SDKBind();
        }

        private void Awake()
        {
            instance = this;
            gameObject.name = "GarenaMSDK";
            DontDestroyOnLoad(gameObject);
        }

        private void Start()
        {
        }

        private void Update()
        {
        }

        public bool IsPlatformInstalled(AccountPlatform platform)
        {
            SdkUnity sdk = SdkUnity.Instance;
            return sdk != null && sdk.Call<bool>("isPlatformInstalled", new object[] { platform });
        }

        public void InitSDK(string appId, string appKey, string appPushKey, bool production, bool force = false)
        {
            if (InitFlag && !force)
                return;

            this.appId = appId;
            this.appKey = appKey;
            this.appPushKey = appPushKey;

            SdkUnity sdk = SdkUnity.Instance;
            if (sdk == null)
            {
                Debug.LogError("GarenaMSDKMgr.InitSDK failed: SdkUnity.Instance is unavailable.");
                return;
            }

            if (EnableDebugLog)
            {
                sdk.Call("enableDebugLog", new object[0]);
                sdk.SetLog(true, true);
            }

            sdk.Call("init", new object[] { appId, appKey, appPushKey, production });
            InitFlag = true;
        }

        public static void SetGoogleClientID(string googleClientID)
        {
            SdkUnity sdk = SdkUnity.Instance;
            if (sdk != null)
                sdk.Call("setGoogleClientID", new object[] { googleClientID });
        }

        public AccountPlatform GetLoginRecord()
        {
            return sdkLogin != null ? sdkLogin.GetLoginRecord() : default(AccountPlatform);
        }

        public bool PlatformAvailable(AccountPlatform platform)
        {
            return sdkLogin != null && sdkLogin.PlatformAvailable(platform);
        }

        public void Login(
            AccountPlatform accountPlatform,
            bool autoLogin,
            SDKLogin.LoginSuccessCb loginSuccess,
            SDKLogin.LoginFailCb loginFail)
        {
            if (sdkLogin == null)
            {
                Debug.LogError("GarenaMSDKMgr.Login failed: SDKLogin is unavailable.");
                return;
            }

            sdkLogin.Login(accountPlatform, autoLogin, loginSuccess, loginFail);
        }

        public void Logout()
        {
            if (sdkLogin != null)
                sdkLogin.Logout();
        }

        public void OnLogin(string msg)
        {
            if (sdkLogin != null)
                sdkLogin.OnLogin(msg);
        }

        public void GetBindSession(
            AccountPlatform platform,
            SDKBind.GetBindSessionSuccessCb getBindSessionSuccess,
            SDKBind.GetBindSessionFaildCb getBindSessionFaild)
        {
            if (sdkBind != null)
                sdkBind.GetBindSession(platform, getBindSessionSuccess, getBindSessionFaild);
        }

        public void OnGetBindSession(string msg)
        {
            if (sdkBind != null)
                sdkBind.OnGetBindSession(msg);
        }

        public void OnClearThirdPartySession()
        {
            if (sdkBind == null)
                return;

            // The original callback field is internal to the game assembly.
            // Resolve that exact field reflectively so the bridge can be compiled
            // and validated independently without widening SDKBind's visibility.
            FieldInfo field = typeof(SDKBind).GetField(
                "clearThirdPartySessionCb",
                BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            Action callback = field != null ? field.GetValue(sdkBind) as Action : null;
            if (callback != null)
                callback();
        }

        public void ResetGuest()
        {
            if (sdkBind == null)
                return;

            sdkBind.ResetGuest();
            OpenID = sdkBind.bindOpenId;
            AccessToken = sdkBind.bindAccessToken;
            Platform = sdkBind.bindPlatform;
        }

        public void SendGameToSessionException(string message) { }
        public void SendGameToSessionCallback(string pluginResult) { }
        public void SendMediaToSessionCallback(string pluginResult) { }
        public void SendLinkToSessionCallback(string pluginResult) { }
        public void ShareToFacebookException(string message) { }
        public void ShareToFacebookCallback(string pluginResult) { }
        public void SendLinkToFacebookCallback(string pluginResult) { }
        public void SendRequestInvitationToFacebookCallback(string pluginResult) { }
        public void ShareToVkCallback(string pluginResult) { }

        public void SendGameRequestToFacebookUserCallback(string pluginResult)
        {
            DebugCallback<SDKShare_Android.PluginResult>(
                "SendGameRequestToFacebookUserCallback", pluginResult);
            MethodInfo callback = typeof(SDKShare_Android).GetMethod(
                "SendGameRequestToFacebookUserCallback",
                BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static);
            if (callback != null)
                callback.Invoke(null, new object[] { pluginResult });
        }

        public void onGetRebateOptions(string getRebateOptionsResult)
        {
            DebugCallback<SDKIAP_Android.GetRebateOptionsResult>(
                "onGetRebateOptions", getRebateOptionsResult);
            SDKIAP_Android.OnGetRebateOptions(getRebateOptionsResult);
        }

        public void onRedeemResultObtained(string redeemResult)
        {
            DebugCallback<SDKIAP_Android.RedeemResult>(
                "onRedeemResultObtained", redeemResult);
            SDKIAP_Android.OnRedeemed(redeemResult);
        }

        public void onPaymentOptionsLoaded(string loadPaymentOptionsResult)
        {
            DebugCallback<SDKIAP_Android.LoadPaymentOptionsResult>(
                "onPaymentOptionsLoaded", loadPaymentOptionsResult);
            SDKIAP_Android.OnPaymentOptionsLoaded(loadPaymentOptionsResult);
        }

        public void onPaymentProcessed_Exception(string transactionInfo)
        {
            DebugCallback<SDKIAP_Android.TransactionInfo>(
                "onPaymentProcessed_Exception", transactionInfo);
            SDKIAP_Android.onPaymentProcessed_Exception(transactionInfo);
        }

        public void onPaymentProcessed(string transactionInfo)
        {
            DebugCallback<SDKIAP_Android.TransactionInfo>(
                "onPaymentProcessed", transactionInfo);
            SDKIAP_Android.onPaymentProcessed(transactionInfo);
        }

        public void onScanGoogleInAppPurchaseInventoryResult(string result)
        {
            DebugCallback<SDKIAP_Android.ScanGoogleIAPInventoryResult>(
                "onScanGoogleInAppPurchaseInventoryResult", result);
            SDKIAP_Android.onScanGoogleIAPInventoryResult(result);
        }

        private static void DebugCallback<T>(string callbackName, string value)
        {
            if (Instance != null && Instance.EnableDebugLog)
                Debug.Log("[GarenaMSDK] " + callbackName + ": " + value);
        }

        public bool ShouldLogoutForErrorCode(ErrorCode errorCode)
        {
            if ((int)errorCode + 100 == (int)ErrorCode.SUCCESS)
                return true;
            if (errorCode == ErrorCode.GOP_ERROR_TOKEN)
                return true;
            return errorCode == ErrorCode.ACCESS_TOKEN_INVALID_GRANT;
        }
    }
}