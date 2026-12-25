using UnityEngine;

namespace COW
{
    /// <summary>
    /// Restored FF 1.62.2 UI utility declarations required by Launcher and NGUI.
    /// Only InitNGUINotchSetting is restored here; unrelated UIUtils APIs remain
    /// unimplemented until their CIL bodies pass the same audit.
    /// </summary>
    internal static class UIUtils
    {
        public enum SpriteScaleType
        {
            WidthFixed,
            HeightFixed,
            Fit,
            BestFillBoarder
        }

        public enum ScreenshotType
        {
            None = 0,
            PlayerProfile = 1,
            GameHistory = 2,
            GachaReward = 3,
            GachaLuckyBag = 4,
            GainItem = 5,
            LeaderBoard = 6,
            RankLobby = 7,
            RankSeasonInfo = 8,
            PreviewCG = 9,
            Pet = 10,
            IAPBundle = 11,
            Manual = 12,
            ChampionshipStats = 13,
            ElitePassShare = 14,
            RankComparison = 15,
            MatchResult = 16,
            MysteryMall = 18,
            WeaponSkinMain = 19,
            WeaponSkinUpgrader = 20,
            Bounty = 21,
            IngamePhotograph = 22,
            PortraitCloseup = 23,
            FriendGraph = 24,
            HDYard = 25,
            BR_MVP_Show = 26,
            CS_MVP_Show = 27,
            SplashBannerLiveTv = 28,
            CupMatch = 29,
            FourSymbols = 30
        }

        public enum ShareUrlType
        {
            None = 1000,
            InviteFriend = 1001,
            InviteToGroup = 1002,
            FriendCallback = 1003,
            InviteToClan = 1005,
            InviteToRoom = 1006,
            SuperCarInvite = 1008
        }

        public enum EShareScreenType
        {
            LandScape,
            Portrait
        }

        public delegate void OnSavedScreenshot(bool result);

        /// <summary>
        /// Applies the original Free Fire 1.62.2 Android notch and ultra-wide settings.
        /// The recovered body contains no unsupported ISIL instructions and no analysis
        /// warnings. The reset parameter exists in the original signature but is unused.
        /// </summary>
        public static void InitNGUINotchSetting(bool reset = false)
        {
            NGUITools.NotchForAndroidThreshold = GameVarDef.NotchForAndroidThreshold;
            NGUITools.NotchSizeForAndroid = GameVarDef.NotchSizeForAndroid;
            NGUITools.NotchSizeForiOS = GameVarDef.NotchSizeForiOS;

            if (GameVarDef.LeavesNotchForAndroid)
            {
                int width = Screen.width;
                float height = Screen.height;
                float aspectRatio = width / height;
                if (aspectRatio >= GameVarDef.NotchForAndroidThreshold)
                    NGUITools.IsUltraWideScreen = true;
            }

            if (NGUITools.IsUltraWideScreen && GameSettingData.GetNotchScreen() == ENotchScreen.On)
            {
                NGUITools.m_HasNotch = true;
                NGUITools.notchWidth = GameVarDef.NotchSizeForAndroid;
            }
        }
    }
}