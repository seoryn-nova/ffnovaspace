using GCommon;
using UnityEngine;

namespace COW
{
    /// <summary>
    /// Restored from the Free Fire 1.62.2 ARMv7 method body.
    /// The native IL2CPP class-initialization guard is not copied: Unity's
    /// managed runtime initializes the referenced static types automatically.
    /// </summary>
    public class GlobalUIEditorHelper : MonoBehaviour
    {
        private void OnEnable()
        {
            UILabel.LocComponentType = typeof(LocComponent);
            UINetworkTexture.LoadingSpritePath =
                "Assets/Arts/UI/Atlas_OB/FF_UI_Common_icon/FF_UI_Common_icon.prefab";
            UINetworkTexture.LoadingSpriteName = "UI_Icon_loadingCircle";
        }
    }
}