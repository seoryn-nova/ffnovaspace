using System;
using System.Collections.Generic;
using UnityEngine;
using TsiU;
using COW;

namespace GCommon
{
    /// <summary>
    /// Serialized localization configuration component from Free Fire 1.62.2.
    /// The field names and nesting match LocGlobal.prefab.
    /// </summary>
    public class LocGlobalComponent : MonoBehaviour
    {
        [Serializable]
        public class LocFontSet
        {
            [Serializable]
            public class LocFont
            {
                public LocLang Lang;
                private Font m_Font;
                public string FontResource;

                public Font Font
                {
                    get
                    {
                        if (m_Font != null)
                            return m_Font;

                        ResourceManager manager = TSingleton<ResourceManager>.instance;
                        ResourceID resourceId = manager.GetResourceIDByName(
                            typeof(ResourceIDDef),
                            FontResource,
                            InLogErr: false);

                        UnityEngine.Object loaded;
                        if (resourceId == ResourceID.INVALID)
                        {
                            loaded = Resources.Load(FontResource);
                        }
                        else
                        {
                            loaded = manager.GetResource(resourceId);
                        }

                        m_Font = loaded as Font;
                        return m_Font;
                    }
                }
            }

            public string Name;
            public List<LocFont> Fonts;
        }

        public List<LocLang> SupportedLanguages;
        public List<LocFontSet> FontSetting;
    }
}
