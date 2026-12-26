namespace GCommon
{
    /// <summary>
    /// Base class for lazily-created application modules.
    /// The registry and lifecycle control flow are reconstructed from the
    /// Free Fire 1.62.2 native recovery; unsafe IL2CPP layout expressions are
    /// intentionally replaced with managed C# dispatch.
    /// </summary>
    public abstract class SingletonModule<T> : ISingletonModule
        where T : SingletonModule<T>, new()
    {
        private static T _instance;

        private bool m_HasInited;
        private bool m_HasUnloadPartialMemory;

        public static T instance
        {
            get
            {
                if (_instance == null)
                    _instance = new T();

                return _instance;
            }
        }

        public SingletonModule()
        {
            SingletonModuleAppContext.RegisterModule(this);
        }

        public void Init()
        {
            if (!m_HasInited)
            {
                OnInit();
                m_HasInited = true;
            }
        }

        public void Cleanup()
        {
            OnCleanup();
            m_HasInited = false;
        }

        public void UnLoadMemoryIfNecessary()
        {
            OnUnloadMemeory();
            m_HasUnloadPartialMemory = true;
        }

        public void ReloadMemoryIfNecessary()
        {
            if (m_HasUnloadPartialMemory)
            {
                OnReloadMemory();
                m_HasUnloadPartialMemory = false;
            }
        }

        protected abstract void OnInit();
        protected abstract void OnCleanup();

        protected virtual void OnUnloadMemeory()
        {
        }

        protected virtual void OnReloadMemory()
        {
        }
    }
}
