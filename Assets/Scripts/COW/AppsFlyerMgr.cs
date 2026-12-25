using System;
using System.Collections.Generic;
using System.Globalization;
using COW.GamePlay;
using GCommon;
using GarenaMSDK;
using proto;
using TsiU;
using UnityEngine;

namespace COW
{
    /// <summary>
    /// Managed reconstruction of the Free Fire 1.62.2 AppsFlyer event bridge.
    /// Event names and payload keys are taken from the recovered original type.
    /// Obfuscated native object-layout reads are replaced with managed values.
    /// </summary>
    public class AppsFlyerMgr
    {
        public class GDPR_Identity
        {
            public string identity_type;
            public string identity_value;
            public string identity_format;
        }

        public class GDPR_Req
        {
            public string subject_request_id;
            public string subject_request_type;
            public GDPR_Identity[] subject_identities;
            public string submitted_time;
            public string property_id;
        }

        private static uint eventActivityAwardedCount;
        private static uint eventStoreClicks;

        public static string EnterLobbyKey;

        public const string PRODUCT_TYPE_REBATE_CARD = "RebateCard";
        public const string PRODUCT_TYPE_IAP = "IAP";

        private static string Timestamp()
        {
            return DateTimeUtil.GetCurrentTimeStamp().ToString(CultureInfo.InvariantCulture);
        }

        private static Dictionary<string, string> NewPayload()
        {
            return new Dictionary<string, string>(StringComparer.Ordinal);
        }

        private static void AddCommon(Dictionary<string, string> payload)
        {
            payload["time"] = Timestamp();
            payload["device id"] = DeviceIdentifier.Read() ?? string.Empty;
        }

        private static string OpenId()
        {
            SDKManager manager = SDKManager.Instance;
            return manager != null ? (manager.OpenID ?? string.Empty) : string.Empty;
        }

        private static string AccountType()
        {
            GarenaMSDKMgr manager = GarenaMSDKMgr.Instance;
            if (manager == null)
                return string.Empty;

            return SDKManager.AppsFlyerAccountType((PlatformType)manager.Platform) ?? string.Empty;
        }

        public static void OnLogout()
        {
            SendCacheEvent();
        }

        private static bool IsFrontEndGameActive()
        {
            // GameFacade and FrontEndGame are internal to Assembly-CSharp.
            // Reflection keeps the recovered type check while this bridge is also
            // compiled in isolated tooling assemblies.
            Type facadeType = typeof(AppsFlyerMgr).Assembly.GetType("COW.GamePlay.GameFacade");
            if (facadeType == null)
                return false;

            System.Reflection.PropertyInfo property = facadeType.GetProperty(
                "CurrentGame",
                System.Reflection.BindingFlags.Public |
                System.Reflection.BindingFlags.NonPublic |
                System.Reflection.BindingFlags.Static);
            object currentGame = property != null ? property.GetValue(null, null) : null;
            return currentGame != null && currentGame.GetType().Name == "FrontEndGame";
        }

        public static void OnApplicationPause(bool paused)
        {
            Debugger.Log("@AppsFlyerMgr.OnApplicationPause() paused: " + paused);
            if (paused && IsFrontEndGameActive())
                SendCacheEvent();
        }

        public static void OnApplicationQuit()
        {
            Debugger.Log("@AppsFlyerMgr.OnApplicationQuit()");
            if (GameVarDef.NeedSendEventLogOnGameQuit)
                SendCacheEvent();
        }

        public static void SendCacheEvent()
        {
            SendEventActivityAwarded();
            SendEventStoreClicks();
        }

        // Kept with the original spelling because AppsFlyerObject.Start calls it.
        public static void tractEventAppOpen()
        {
            Dictionary<string, string> payload = NewPayload();
            payload["app open"] = string.Empty;
            AppsFlyer.trackRichEvent("App open", payload);
        }

        public static void trackEventAppStart(string local_version, string region)
        {
            Dictionary<string, string> payload = NewPayload();
            AddCommon(payload);
            payload["app version"] = local_version ?? string.Empty;
            payload["game region"] = region ?? string.Empty;
            payload["channel"] = "GP";
            AppsFlyer.trackRichEvent("ApkStart", payload);
        }

        public static void trackEventUpdatePanelBtnClick(string BtnName)
        {
            Dictionary<string, string> payload = NewPayload();
            AddCommon(payload);
            payload["click type"] = BtnName ?? string.Empty;
            AppsFlyer.trackRichEvent("UpdatePanelBtnClick", payload);
        }

        public static void trackEventHotUpdateComplete(bool ispass)
        {
            Dictionary<string, string> payload = NewPayload();
            AddCommon(payload);
            payload["hotupdate result"] = ispass ? "pass" : "complete";
            AppsFlyer.trackRichEvent("HotfixComplete", payload);
        }

        public static void trackEventLoginMethod()
        {
            Dictionary<string, string> payload = NewPayload();
            AddCommon(payload);
            string accountType = AccountType();
            if (!string.IsNullOrEmpty(accountType))
                payload["accout type"] = accountType;
            AppsFlyer.trackRichEvent("LoginMethod", payload);
        }

        public static void TrackEventObbDownload(string lang)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["language"] = lang ?? string.Empty;
            AppsFlyer.trackRichEvent("OBB download", payload);
        }

        public static void trackEventLogin(LoginRes loginRes)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = string.Empty;
            payload["open id"] = OpenId();
            payload["event_value_1"] = AccountType();
            AppsFlyer.trackRichEvent("Login", payload);
        }

        public static void trackEventVersionCheck(string local_version, bool is_auto_update)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["app version"] = local_version ?? string.Empty;
            LocManager manager = TSingleton<LocManager>.instance;
            if (manager != null)
                payload["app language"] = LocLangConvert.GetAbbr(manager.CurrentLanguage);
            AddCommon(payload);
            payload["network type"] = PlatformUtility.GetNetworkType() ?? string.Empty;
            payload["is auto update"] = is_auto_update ? "true" : "false";
            AppsFlyer.trackRichEvent("eventtypehfbegin", payload);
        }

        public static void trackEventHotUpdateComplete(string local_version, ResErrorCode error_code)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["app version"] = local_version ?? string.Empty;
            LocManager manager = TSingleton<LocManager>.instance;
            if (manager != null)
                payload["app language"] = LocLangConvert.GetAbbr(manager.CurrentLanguage);
            AddCommon(payload);
            payload["network type"] = PlatformUtility.GetNetworkType() ?? string.Empty;
            payload["hotupdate result"] = error_code.ToString();
            AppsFlyer.trackRichEvent("eventtypehfcomplete", payload);
        }

        public static void trackEventFirstEnterLobby(ulong accountID)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = accountID.ToString(CultureInfo.InvariantCulture);
            payload["open id"] = OpenId();
            AppsFlyer.trackRichEvent("EnterLobby", payload);
        }

        public static void trackEventAddFriend(ulong accountID)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = accountID.ToString(CultureInfo.InvariantCulture);
            payload["open id"] = OpenId();
            AppsFlyer.trackRichEvent("Add in-game friend", payload);
        }

        public static void trackEventInviteFriend(ulong accountID)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = accountID.ToString(CultureInfo.InvariantCulture);
            payload["open id"] = OpenId();
            AppsFlyer.trackRichEvent("Invite friend", payload);
        }

        public static void trackEventPurchase(
            ulong accountID, string productType, string productID, string currency, double revenue)
        {
            Dictionary<string, string> payload = NewPayload();
            string openId = OpenId();
            if (!string.IsNullOrEmpty(openId))
            {
                payload["af_customer_user_id"] = openId;
                payload["open id"] = openId;
            }
            payload["af_revenue"] = Math.Round(revenue, 2).ToString("0.00", CultureInfo.InvariantCulture);
            if (!string.IsNullOrEmpty(currency))
                payload["af_currency"] = currency;
            if (!string.IsNullOrEmpty(productType))
                payload["af_content_type"] = productType;
            if (!string.IsNullOrEmpty(productID))
                payload["af_content_id"] = productID;
            payload["game uid"] = accountID.ToString(CultureInfo.InvariantCulture);
            AppsFlyer.trackRichEvent("af_purchase", payload);
        }

        public static void trackEventGooglePlayGiftCard(ulong accountID, string productID, int amount)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["af_customer_user_id"] = OpenId();
            payload["af_content_id"] = productID ?? string.Empty;
            payload["af_diamonds"] = amount.ToString(CultureInfo.InvariantCulture);
            payload["game uid"] = accountID.ToString(CultureInfo.InvariantCulture);
            payload["open id"] = OpenId();
            AppsFlyer.trackRichEvent("af_gpcard", payload);
        }

        public static void trackEventActivityAwarded()
        {
            eventActivityAwardedCount++;
        }

        public static void SendEventActivityAwarded()
        {
            if (eventActivityAwardedCount == 0)
                return;

            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = string.Empty;
            payload["open id"] = OpenId();
            payload["awarded count"] = eventActivityAwardedCount.ToString(CultureInfo.InvariantCulture);
            AppsFlyer.trackRichEvent("activity_awarded", payload);
            eventActivityAwardedCount = 0;
        }

        public static void trackEventUnlockAndrew(ulong accountID)
        {
            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = accountID.ToString(CultureInfo.InvariantCulture);
            payload["open id"] = OpenId();
            AppsFlyer.trackRichEvent("unlock_andrew", payload);
        }

        public static void trackEventStoreClicks()
        {
            eventStoreClicks++;
        }

        public static void SendEventStoreClicks()
        {
            if (eventStoreClicks == 0)
                return;

            Dictionary<string, string> payload = NewPayload();
            payload["game uid"] = string.Empty;
            payload["open id"] = OpenId();
            payload["click count"] = eventStoreClicks.ToString(CultureInfo.InvariantCulture);
            AppsFlyer.trackRichEvent("store_clicks", payload);
            eventStoreClicks = 0;
        }

        public static void SetTrackEnable(bool enable)
        {
            AppsFlyer.setDeviceTrackingDisabled(!enable);
        }

        public static void RequestDelPersonalData()
        {
            // The original native GDPR/advertising-ID erasure payload contains
            // unresolved native field reads. Do not send a fabricated deletion request.
            Debug.LogWarning("AppsFlyer GDPR deletion request is not fully recovered.");
        }
    }
}