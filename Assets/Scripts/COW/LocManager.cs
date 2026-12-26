using System;
using System.Collections.Generic;
using System.IO;
using System.Xml;
using ArabicSupport;
using COW;
using TsiU;
using UnityEngine;

namespace GCommon
{
    /// <summary>
    /// Managed localization runtime reconstructed from the 1.62.2 CIL method
    /// audit and the actual LocGlobal / localization text assets.
    /// </summary>
    public class LocManager : TSingleton<LocManager>
    {
        public enum LocUseCase : byte
        {
            Both = 0,
            LobbyOnly = 1,
            IngameOnly = 2,
            HotFix = 3
        }

        public enum ImageLocalizeType
        {
            Sprite,
            Atlas
        }

        public class LocOptions
        {
            public bool NoArabic;
        }

        private const int CapacityLocTextHash = 30000;
        private const int CapacityLocTextName = 1000;
        private const uint LocTextIdxMask = 0x0000FFFFu;
        private const uint LocTextFlagCleared = 0x80000000u;

        private LocGlobalComponent m_LocGlobal;
        private LocLang m_CurrentLang;
        private string m_CurrentLangAbbr = string.Empty;
        private Dictionary<string, Dictionary<LocLang, LocGlobalComponent.LocFontSet.LocFont>> m_Fonts;
        private Dictionary<string, string> m_LocAtlasSprite;
        private Dictionary<int, uint> m_LocTextHash;
        private Dictionary<string, uint> m_LocTextName;
        private List<string> m_LocTextTranslations;
        // Preserves List.IndexOf semantics while avoiding repeated O(n) scans
        // when loading the ~29k entries in loc_id.txt / loc_en.txt.
        private Dictionary<string, int> m_LocTextFirstIndex;
        private string[] m_TypeList;

        public bool FlagFixArabicNameInOtherLanguage;
        public Dictionary<string, Font> m_DefaultFont;
        public bool HasLobbyOnlyStrings;
        public readonly LocOptions NoArabicSupport;

        public LocLang CurrentLanguage
        {
            get { return m_CurrentLang; }
        }

        public LocManager()
        {
            m_CurrentLang = LocLang.None;
            m_CurrentLangAbbr = string.Empty;
            m_Fonts = new Dictionary<string, Dictionary<LocLang, LocGlobalComponent.LocFontSet.LocFont>>();
            m_LocAtlasSprite = new Dictionary<string, string>();
            m_LocTextHash = new Dictionary<int, uint>(CapacityLocTextHash);
            m_LocTextName = new Dictionary<string, uint>(CapacityLocTextName);
            m_LocTextTranslations = new List<string>(1000);
            m_LocTextFirstIndex = new Dictionary<string, int>(1000);
            m_DefaultFont = new Dictionary<string, Font>();
            m_TypeList = new[] { "text", "image" };
            NoArabicSupport = new LocOptions { NoArabic = true };
        }

        public void Init(LocGlobalComponent global, LocLang currentLang)
        {
            if (global == null)
                throw new ArgumentNullException("global");

            m_LocGlobal = global;
            RefreshCurrLang(currentLang);
            RefreshFont(currentLang);

            m_LocTextHash.Clear();
            m_LocTextName.Clear();
            m_LocAtlasSprite.Clear();
            m_LocTextTranslations.Clear();
            m_LocTextFirstIndex.Clear();

            UIInput.DisplayModifier_Global = FixArabicCustomInput;
            UIInput.DefaultTextProvider_Global = GetUnfixedLocText;
        }

        public void RefreshCurrLang(LocLang currentLang)
        {
            if (currentLang == LocLang.None)
            {
                if (m_LocGlobal != null &&
                    m_LocGlobal.SupportedLanguages != null &&
                    m_LocGlobal.SupportedLanguages.Count > 0)
                {
                    currentLang = m_LocGlobal.SupportedLanguages[0];
                }
            }

            m_CurrentLang = currentLang;
            m_CurrentLangAbbr = GetLanguageAbbreviation(currentLang);
        }

        private static string GetLanguageAbbreviation(LocLang language)
        {
            switch (language)
            {
                case LocLang.English: return "en";
                case LocLang.SimplifiedChinese: return "zh-cn";
                case LocLang.TraditionalChinese: return "zh-tw";
                case LocLang.Thai: return "th";
                case LocLang.Vietnamese: return "vn";
                case LocLang.Indonesia: return "ind";
                case LocLang.BrazilianPortuguese: return "pt-br";
                case LocLang.Spanish: return "es";
                case LocLang.Russian: return "ru";
                case LocLang.Korean: return "ko";
                case LocLang.French: return "fr";
                case LocLang.German: return "de";
                case LocLang.Turkish: return "tr";
                case LocLang.Hindi: return "hi";
                case LocLang.Japanese: return "ja";
                case LocLang.Romanian: return "rou";
                case LocLang.Arabic: return "ar";
                case LocLang.Burmese: return "my";
                default: return "none";
            }
        }

        public void RefreshFont(LocLang currentLang)
        {
            m_Fonts.Clear();
            m_DefaultFont.Clear();

            if (m_LocGlobal == null || m_LocGlobal.FontSetting == null)
                return;

            for (int i = 0; i < m_LocGlobal.FontSetting.Count; i++)
            {
                LocGlobalComponent.LocFontSet set = m_LocGlobal.FontSetting[i];
                if (set == null || string.IsNullOrEmpty(set.Name))
                    continue;

                Dictionary<LocLang, LocGlobalComponent.LocFontSet.LocFont> languageFonts =
                    new Dictionary<LocLang, LocGlobalComponent.LocFontSet.LocFont>();

                if (set.Fonts != null)
                {
                    for (int j = 0; j < set.Fonts.Count; j++)
                    {
                        LocGlobalComponent.LocFontSet.LocFont font = set.Fonts[j];
                        if (font == null)
                            continue;

                        languageFonts[font.Lang] = font;
                        if (font.Lang == LocLang.English && font.Font != null)
                            m_DefaultFont[set.Name] = font.Font;
                    }
                }

                m_Fonts[set.Name] = languageFonts;
            }
        }

        public Font GetDefaultFont(string fontSetName)
        {
            Font font;
            return m_DefaultFont.TryGetValue(fontSetName, out font) ? font : null;
        }

        public Font GetFont(string fontSetName, LocLang language)
        {
            Dictionary<LocLang, LocGlobalComponent.LocFontSet.LocFont> languageFonts;
            if (m_Fonts.TryGetValue(fontSetName, out languageFonts) && languageFonts != null)
            {
                LocGlobalComponent.LocFontSet.LocFont fontData;
                if (languageFonts.TryGetValue(language, out fontData) &&
                    fontData != null && fontData.Font != null)
                    return fontData.Font;
            }

            return GetDefaultFont(fontSetName);
        }

        public Font GetFont(string fontSetName)
        {
            return GetFont(fontSetName, m_CurrentLang);
        }

        public string[] GetTypeList()
        {
            return m_TypeList;
        }

        public void AfterTranslationsAdded()
        {
            if (m_LocTextTranslations.Capacity - m_LocTextTranslations.Count > 1024)
                m_LocTextTranslations = new List<string>(m_LocTextTranslations);
        }

        public void UnloadUselessData()
        {
            const uint lobbyOnlyFlag = 1u << 24;
            List<string> nameKeysToMark = new List<string>();
            List<int> hashKeysToMark = new List<int>();

            // Preserve the native two-pass behavior: collect keys while
            // enumerating, clear the shared string slot, then mark dictionary
            // entries only after enumeration has finished.
            foreach (KeyValuePair<string, uint> entry in m_LocTextName)
            {
                if ((entry.Value & lobbyOnlyFlag) == 0)
                    continue;

                int index = (int)(entry.Value & LocTextIdxMask);
                if (index >= 0 && index < m_LocTextTranslations.Count)
                    ReplaceTranslationAtIndex(index, string.Empty);

                nameKeysToMark.Add(entry.Key);
            }

            for (int i = 0; i < nameKeysToMark.Count; i++)
            {
                string key = nameKeysToMark[i];
                uint flags;
                if (m_LocTextName.TryGetValue(key, out flags))
                    m_LocTextName[key] = flags | LocTextFlagCleared;
            }

            foreach (KeyValuePair<int, uint> entry in m_LocTextHash)
            {
                if ((entry.Value & lobbyOnlyFlag) == 0)
                    continue;

                int index = (int)(entry.Value & LocTextIdxMask);
                if (index >= 0 && index < m_LocTextTranslations.Count)
                    ReplaceTranslationAtIndex(index, string.Empty);

                hashKeysToMark.Add(entry.Key);
            }

            for (int i = 0; i < hashKeysToMark.Count; i++)
            {
                int key = hashKeysToMark[i];
                uint flags;
                if (m_LocTextHash.TryGetValue(key, out flags))
                    m_LocTextHash[key] = flags | LocTextFlagCleared;
            }
        }

        public void AddTranslation(string translation, bool use_new = true, bool is_hotfix = false)
        {
            // The native implementation gates the XML localization parser behind
            // both the caller's use_new flag and GameVarDef.EnableNewLocParse.
            // Keep this gate: 1.62.2 also contains a separate legacy line parser.
            if (!use_new || !GameVarDef.EnableNewLocParse || string.IsNullOrEmpty(translation))
                return;

            XmlDocument document = new XmlDocument();
            document.LoadXml(translation);
            XmlNodeList entries = document.SelectNodes("/localization/l");
            if (entries == null)
                return;

            LocUseCase useCase = is_hotfix ? LocUseCase.HotFix : LocUseCase.Both;
            for (int i = 0; i < entries.Count; i++)
            {
                XmlElement entry = entries[i] as XmlElement;
                if (entry == null)
                    continue;

                string id = entry.GetAttribute("id");
                string type = entry.GetAttribute("type");
                if (string.IsNullOrEmpty(id))
                    continue;

                string value = entry.GetAttribute(m_CurrentLangAbbr);
                if (string.IsNullOrEmpty(value))
                    value = id;

                if (type == "text")
                {
                    AddTranslation(id, value.Replace("\\n", "\n"), useCase, true, false);
                }
                else if (type == "sprite" || type == "atlas")
                {
                    m_LocAtlasSprite[id] = value;
                }
            }
        }

        public void AddCurrentTranslation(string idStr, string transStr, bool needOverWrite = true)
        {
            ParseTranslation(idStr, transStr, needOverWrite);
        }

        private void ParseTranslation(string idStr, string transStr, bool needOverWrite)
        {
            using (StringReader idReader = new StringReader(idStr ?? string.Empty))
            using (StringReader translationReader = new StringReader(transStr ?? string.Empty))
            {
                string idLine;
                while ((idLine = idReader.ReadLine()) != null)
                {
                    string[] columns = idLine.Split(',');
                    if (columns.Length < 2 || string.IsNullOrEmpty(columns[0]))
                        continue;

                    string value = translationReader.ReadLine();
                    if (string.IsNullOrEmpty(value))
                        value = columns[0];

                    string type = columns[1].Trim();
                    LocUseCase useCase = LocUseCase.Both;
                    if (columns.Length >= 3 && !string.IsNullOrEmpty(columns[2]))
                    {
                        // The original client uses Enum.Parse, so both the
                        // serialized numeric values ("1") and enum names
                        // ("LobbyOnly") are valid in this column.
                        try
                        {
                            useCase = (LocUseCase)Enum.Parse(typeof(LocUseCase), columns[2]);
                        }
                        catch (ArgumentException)
                        {
                            useCase = LocUseCase.Both;
                        }
                        catch (OverflowException)
                        {
                            useCase = LocUseCase.Both;
                        }
                    }

                    bool nameHashCollided = columns.Length >= 4 && columns[3] == "1";
                    if (useCase == LocUseCase.LobbyOnly)
                        HasLobbyOnlyStrings = true;

                    if (type.StartsWith("text", StringComparison.OrdinalIgnoreCase))
                    {
                        AddTranslation(columns[0], value.Replace("\\n", "\n"),
                            useCase, needOverWrite, nameHashCollided);
                    }
                    else if (type == "sprite" || type == "atlas")
                    {
                        m_LocAtlasSprite[columns[0]] = value;
                    }
                }
            }
        }

        private void AddTranslation(
            string id,
            string translation,
            LocUseCase useCase,
            bool needOverWrite,
            bool nameHashCollided)
        {
            if (string.IsNullOrEmpty(id))
                return;

            if (nameHashCollided)
            {
                AddTranslationCore(m_LocTextName, id, translation, useCase, needOverWrite);
            }
            else
            {
                int hash = StringConverter.ToHashCode(id);
                AddTranslationCore(m_LocTextHash, hash, translation, useCase, needOverWrite);
            }
        }

        private void AddTranslationCore<TKey>(
            Dictionary<TKey, uint> dictionary,
            TKey key,
            string translation,
            LocUseCase useCase,
            bool needOverWrite)
        {
            translation = translation ?? string.Empty;

            uint oldFlag;
            if (dictionary.TryGetValue(key, out oldFlag))
            {
                bool wasCleared = (oldFlag & LocTextFlagCleared) != 0;

                // Existing live entries are left untouched when overwrite is
                // disabled. Cleared entries are always eligible for restoration.
                if (!needOverWrite && !wasCleared)
                    return;

                int oldIndex = (int)(oldFlag & LocTextIdxMask);
                if (oldIndex >= 0 && oldIndex < m_LocTextTranslations.Count)
                {
                    ReplaceTranslationAtIndex(oldIndex, translation);

                    // The original code preserves the old LocUseCase bits when
                    // restoring a Cleared entry; it only clears the high bit.
                    if (wasCleared)
                        dictionary[key] = oldFlag & ~LocTextFlagCleared;

                    return;
                }

                // A corrupt index should not poison the dictionary; allow the
                // normal insertion path to allocate a fresh, valid index.
                dictionary.Remove(key);
            }

            int index;
            if (!m_LocTextFirstIndex.TryGetValue(translation, out index))
            {
                index = m_LocTextTranslations.Count;
                if (index >= ushort.MaxValue)
                    return;

                m_LocTextTranslations.Add(translation);
                m_LocTextFirstIndex.Add(translation, index);
            }

            dictionary[key] = ((uint)useCase << 24) | (uint)index;
        }

        private void ReplaceTranslationAtIndex(int index, string translation)
        {
            string oldValue = m_LocTextTranslations[index];
            if (string.Equals(oldValue, translation, StringComparison.Ordinal))
                return;

            m_LocTextTranslations[index] = translation;

            int firstIndex;
            if (m_LocTextFirstIndex.TryGetValue(oldValue, out firstIndex) &&
                firstIndex == index)
            {
                m_LocTextFirstIndex.Remove(oldValue);

                // If this text exists at another index, preserve the same
                // first-match result that List<string>.IndexOf would return.
                for (int i = 0; i < m_LocTextTranslations.Count; i++)
                {
                    if (string.Equals(m_LocTextTranslations[i], oldValue, StringComparison.Ordinal))
                    {
                        m_LocTextFirstIndex[oldValue] = i;
                        break;
                    }
                }
            }

            if (!m_LocTextFirstIndex.TryGetValue(translation, out firstIndex) ||
                index < firstIndex)
            {
                m_LocTextFirstIndex[translation] = index;
            }
        }

        private bool TryGetTranslationFlagIndex(string stringID, out uint flagIndex)
        {
            if (m_LocTextName.TryGetValue(stringID, out flagIndex))
                return true;

            return m_LocTextHash.TryGetValue(StringConverter.ToHashCode(stringID), out flagIndex);
        }

        private bool GetRawTranslation(string stringID, out string translation)
        {
            uint flagIndex;
            if (TryGetTranslationFlagIndex(stringID, out flagIndex))
            {
                translation = GetTranslationByIndex((ushort)(flagIndex & LocTextIdxMask));
                return true;
            }

            translation = string.Empty;
            return false;
        }

        private bool _HasLoc(string stringID)
        {
            uint unused;
            return m_LocTextName.ContainsKey(stringID) ||
                m_LocTextHash.TryGetValue(StringConverter.ToHashCode(stringID), out unused);
        }

        public string GetTranslationByIndex(ushort index)
        {
            if (index == ushort.MaxValue || index >= m_LocTextTranslations.Count)
                return string.Empty;

            return m_LocTextTranslations[index];
        }

        private string GetTranslationByFlagIndex(uint flagIndex)
        {
            return GetTranslationByIndex((ushort)(flagIndex & LocTextIdxMask));
        }

        public ushort GetTranslationIndex(string stringID)
        {
            uint flagIndex;
            if (!TryGetTranslationFlagIndex(stringID, out flagIndex))
                return ushort.MaxValue;

            return (ushort)(flagIndex & LocTextIdxMask);
        }

        private string _DoLoc(string stringID, out bool needFix, object[] parameters)
        {
            needFix = false;
            if (string.IsNullOrEmpty(stringID))
                return string.Empty;

            string translation;
            if (!GetRawTranslation(stringID, out translation))
                return stringID;

            needFix = true;
            if (parameters != null && parameters.Length > 0)
                return string.Format(translation, parameters);

            return translation;
        }

        public string DoLoc(string stringID, object[] parameters)
        {
            bool needFix;
            string text = _DoLoc(stringID, out needFix, parameters);
            if (needFix && m_CurrentLang == LocLang.Arabic)
                text = ArabicFixer.FixRTL(text, false, false);

            return text;
        }

        public string DoLocOriginal(string stringID, object[] parameters)
        {
            bool needFix;
            return _DoLoc(stringID, out needFix, parameters);
        }

        public string LocOrFix(string stringID, object[] parameters)
        {
            bool needFix;
            string text = _DoLoc(stringID, out needFix, parameters);
            if (m_CurrentLang == LocLang.Arabic)
                text = ArabicFixer.FixRTL(text, false, false);

            return text;
        }

        public string DoLocWithOptions(string stringID, LocOptions options, object[] parameters)
        {
            if (options != null && options.NoArabic)
                return DoLocOriginal(stringID, parameters);

            return DoLoc(stringID, parameters);
        }

        public void DoLoc(UILabel label, string stringID, object[] parameters)
        {
            if (label != null)
                label.text = DoLoc(stringID, parameters);
        }

        public void DoLocWithOptions(UILabel label, string stringID, LocOptions options, object[] parameters)
        {
            if (label == null)
                return;

            label.text = options == null
                ? DoLoc(stringID, parameters)
                : DoLocWithOptions(stringID, options, parameters);
        }

        public void DoLocWithOptions(UILabel label, string stringID, bool noArabic, object[] parameters)
        {
            DoLocWithOptions(label, stringID, noArabic ? NoArabicSupport : null, parameters);
        }

        public string DoLoc(string stringID, Dictionary<string, string> dictionary, object[] parameters)
        {
            if (string.IsNullOrEmpty(stringID))
                return string.Empty;

            string value;
            if (dictionary == null || !dictionary.TryGetValue(stringID, out value))
                return stringID;

            if (parameters != null && parameters.Length > 0)
                return string.Format(value, parameters);

            return value;
        }

        public void DoLoc(UISprite sprite, string spriteID, ImageLocalizeType type, object[] parameters)
        {
            if (sprite == null || string.IsNullOrEmpty(spriteID))
                return;

            string localizedName = DoLoc(spriteID, m_LocAtlasSprite, parameters);
            if (string.IsNullOrEmpty(localizedName))
                return;

            ResourceManager manager = TSingleton<ResourceManager>.instance;
            if (manager == null)
                return;

            ResourceID resourceId = manager.GetResourceIDByName(typeof(ResourceID), localizedName);
            if (resourceId == ResourceID.INVALID)
                return;

            GameObject resourceObject = manager.GetResource(resourceId) as GameObject;
            if (resourceObject == null)
                return;

            UIAtlas atlas = resourceObject.GetComponent<UIAtlas>();
            if (atlas == null)
                return;

            sprite.atlas = atlas;
            if (type == ImageLocalizeType.Sprite)
                sprite.spriteName = manager.GetAtlasOrSpriteResourceIDName(resourceId);
        }

        public void DoLocSpecifiedLanguage(UILabel label, LocLang language, string stringID, object[] parameters)
        {
            if (label == null)
                return;

            LocComponent component = label.GetComponent<LocComponent>();
            if (component == null)
                return;

            Font font = GetFont(component.FontSetName, language);
            if (font != null)
                label.ambigiousFont = font;

            label.text = DoLoc(stringID, parameters);
        }

        public void SetFont(UILabel label, LocLang language)
        {
            if (label == null)
                return;

            LocComponent component = label.GetComponent<LocComponent>();
            if (component == null)
                return;

            Font font = GetFont(component.FontSetName, language);
            if (font != null)
                label.ambigiousFont = font;
        }

        public string Fix(string text, bool all = false)
        {
            if (text == null)
                return string.Empty;

            if (!all && m_CurrentLang != LocLang.Arabic)
                return text;

            return ArabicFixer.FixRTL(text, false, false);
        }

        public string FixArabicInOthersLang(string text, bool needReverse = true)
        {
            if (m_CurrentLang == LocLang.Arabic || !FlagFixArabicNameInOtherLanguage)
                return text;

            return FixArabicWhenIsArabic(text, needReverse);
        }

        public string FixArabicCustomInput(string text, bool noRegion)
        {
            if (m_CurrentLang == LocLang.Arabic || FlagFixArabicNameInOtherLanguage)
                return FixArabicWhenIsArabic(text, false);

            if (noRegion && ArabicFixer.MaybeArabic(text, 0.5f))
                return FixArabicWhenIsArabic(text, true);

            return text;
        }

        public static string FixArabicWhenIsArabic(string text, bool needReverse)
        {
            if (!ArabicFixer.IsArabic(text))
                return text;

            return ArabicFixer.FixRTL(text, false, needReverse);
        }

        private static string FixArabic(string text, bool needReverse = false)
        {
            return ArabicFixer.FixRTL(text, false, needReverse);
        }

        private static string GetUnfixedLocText(UIInput input)
        {
            if (input == null || input.label == null)
                return string.Empty;

            LocComponent component = input.label.GetComponent<LocComponent>();
            if (component == null)
                return input.label.text;

            bool ignored;
            return TSingleton<LocManager>.instance._DoLoc(
                component.StringID, out ignored, null);
        }
    }
}
