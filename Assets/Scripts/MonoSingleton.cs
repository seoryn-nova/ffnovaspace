using UnityEngine;

/// <summary>
/// Managed reconstruction of the Free Fire 1.62.2 MonoSingleton base.
/// The CIL call flow uses FindObjectOfType, then creates a GameObject named
/// "Singleton of " plus the closed generic type when no instance exists.
/// Native static-field reads have been replaced by a normal CLR static field.
/// </summary>
public abstract class MonoSingleton<T> : MonoBehaviour where T : MonoSingleton<T>
{
    private static T m_Instance;

    public static T instance
    {
        get
        {
            if (m_Instance != null)
                return m_Instance;

            m_Instance = FindObjectOfType(typeof(T)) as T;
            if (m_Instance != null)
                return m_Instance;

            GameObject singletonObject = new GameObject("Singleton of " + typeof(T));
            m_Instance = singletonObject.AddComponent<T>();
            return m_Instance;
        }
    }

    public static bool hasInstance
    {
        get { return m_Instance != null; }
    }

    protected virtual void Awake()
    {
        if (m_Instance == null)
            m_Instance = this as T;
    }

    public virtual void Init()
    {
    }

    protected virtual void OnDestroy()
    {
        if (m_Instance == this)
            m_Instance = null;
    }

    private void OnApplicationQuit()
    {
        // The recovered 1.62.2 method clears the static singleton reference
        // unconditionally when the application is quitting.
        m_Instance = null;
    }
}
