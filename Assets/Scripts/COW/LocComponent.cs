using TsiU;
using UnityEngine;

namespace GCommon
{
    /// <summary>
    /// Free Fire 1.62.2 localization bridge attached to UI labels and sprites.
    /// Method flow reconstructed from the original ARMv7 CIL and checked against
    /// serialized component fields in the original UI prefabs.
    /// </summary>
    public class LocComponent : MonoBehaviour
    {
        public enum Alignment
        {
            Automatic,
            Left,
            Center,
            Right,
            Justified
        }

        public string StringID;
        public string FontSetName;
        public string LocType;
        public string SpriteName;
        public string AtlasName;
        public bool NoArabic;
        public bool FixArabicInOtherLang;
        public bool FixArabicNoRegion;
        public bool UseArabicAlignment;
        public Alignment ArabicAlignment;
        public bool ClearStringIDAfterDoLoc;

        private UILabel m_UILabel;
        private UISprite m_UISprite;

        // These defaults are grounded in the serialized UI assets: BigFont and
        // LocType=text are the common prefab defaults; individual prefabs can
        // and do override FontSetName (for example NEWFont).
        private const string DefaultFontSetName = "BigFont";
        private const string DefaultLocType = "text";

        public LocComponent()
        {
            FontSetName = string.Empty;
            LocType = string.Empty;
            ClearStringIDAfterDoLoc = true;
        }

        private void Awake()
        {
            if (string.IsNullOrEmpty(FontSetName))
                FontSetName = DefaultFontSetName;

            if (string.IsNullOrEmpty(LocType))
                LocType = DefaultLocType;

            FindTargetUILabel();
            FindTargetUISprite();
            ProcessUILabel();
            ProcessUISprite();
        }

        private void FindTarget()
        {
            FindTargetUILabel();
            FindTargetUISprite();
        }

        private void Process()
        {
            ProcessUILabel();
            ProcessUISprite();
        }

        public UILabel GetTargetUILabel()
        {
            if (m_UILabel == null)
                FindTargetUILabel();

            return m_UILabel;
        }

        private void FindTargetUILabel()
        {
            m_UILabel = GetComponent<UILabel>();
            if (m_UILabel == null)
                return;

            LocManager manager = TSingleton<LocManager>.instance;
            bool isArabic = manager.CurrentLanguage == LocLang.Arabic;

            if (!isArabic && manager.FlagFixArabicNameInOtherLanguage)
                isArabic = FixArabicInOtherLang;

            m_UILabel.IsArabic = isArabic;
            m_UILabel.FixArabicNoRegion = FixArabicNoRegion;
        }

        private void ProcessUILabel()
        {
            if (m_UILabel == null)
                return;

            LocManager manager = TSingleton<LocManager>.instance;
            LocLang currentLanguage = manager.CurrentLanguage;

            Font font = manager.GetFont(FontSetName, currentLanguage);
            if (font != null && m_UILabel.ambigiousFont != font)
                m_UILabel.ambigiousFont = font;

            if (!string.IsNullOrEmpty(StringID))
            {
                if (Application.isPlaying)
                    manager.DoLocWithOptions(m_UILabel, StringID, NoArabic, null);

                if (ClearStringIDAfterDoLoc)
                    StringID = string.Empty;
            }

            if (currentLanguage == LocLang.Arabic && UseArabicAlignment)
                m_UILabel.alignment = (NGUIText.Alignment)ArabicAlignment;

            if (currentLanguage == LocLang.Hindi)
                m_UILabel.NeedShape = true;
        }

        private void FindTargetUISprite()
        {
            m_UISprite = GetComponent<UISprite>();
        }

        private void ProcessUISprite()
        {
            if (m_UISprite == null)
                return;

            LocManager manager = TSingleton<LocManager>.instance;

            if (!string.IsNullOrEmpty(SpriteName))
                manager.DoLoc(m_UISprite, SpriteName, LocManager.ImageLocalizeType.Sprite, null);

            if (!string.IsNullOrEmpty(AtlasName))
                manager.DoLoc(m_UISprite, AtlasName, LocManager.ImageLocalizeType.Atlas, null);
        }
    }
}
