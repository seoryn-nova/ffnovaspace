using System;
using GCommon;
using UnityEngine;

namespace COW
{
    /// <summary>
    /// AppsFlyer bootstrap and callback receiver recovered from Free Fire 1.62.2.
    /// IL2CPP class-initialization and native field-offset scaffolding were replaced
    /// with ordinary managed static/property and field operations.
    /// </summary>
    public class AppsFlyerObject : MonoBehaviour
    {
        private static AppsFlyerObject _instance;

        public TimeSpan LocalRegistrationTime;

        public static AppsFlyerObject Instance
        {
            get { return _instance; }
            private set { _instance = value; }
        }

        private void Awake()
        {
            DontDestroyOnLoad(gameObject);

            AppsFlyer.setIsDebug(false);
            AppsFlyer.init("RQz33k7wn3WSF7iAa5FzRh");
            AppsFlyer.setAppID("com.dts.freefireth");
            AppsFlyer.loadConversionData("AppsFlyerObject");

            LocalRegistrationTime = TimeSpan.MinValue;
            Instance = this;
        }

        private void Start()
        {
            AppsFlyerMgr.tractEventAppOpen();
            Application.logMessageReceived += HandleLog;
        }

        private void HandleLog(string logString, string stackTrace, LogType type)
        {
            // The 1.62.2 callback body is intentionally empty.
        }

        public void didReceiveConversionData(string conversionData)
        {
            Debugger.Log("AppsFlyerTrackerCallbacks:: got conversion data = " + conversionData);
        }

        public void didReceiveConversionDataWithError(string error)
        {
            Debugger.Log("AppsFlyerTrackerCallbacks:: got conversion data error = " + error);
        }

        public void onAppOpenAttribution(string validateResult)
        {
            Debugger.Log("AppsFlyerTrackerCallbacks:: got onAppOpenAttribution  = " + validateResult);
        }

        public void onAppOpenAttributionFailure(string error)
        {
            Debugger.Log("AppsFlyerTrackerCallbacks:: got onAppOpenAttributionFailure error = " + error);
        }
    }
}