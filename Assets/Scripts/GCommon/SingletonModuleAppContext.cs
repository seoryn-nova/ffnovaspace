using System.Collections.Generic;

namespace GCommon
{
    /// <summary>
    /// Registers singleton modules in construction order and dispatches
    /// application initialization and cleanup to the registered modules.
    /// Reconstructed from the recovered 1.62.2 module-context control flow.
    /// </summary>
    public static class SingletonModuleAppContext
    {
        private static List<ISingletonModule> Modules;

        static SingletonModuleAppContext()
        {
            Modules = new List<ISingletonModule>();
        }

        internal static void RegisterModule(ISingletonModule module)
        {
            Modules.Add(module);
        }

        public static void InitModules()
        {
            foreach (ISingletonModule module in Modules)
                module.Init();
        }

        public static void CleanupModules()
        {
            foreach (ISingletonModule module in Modules)
                module.Cleanup();
        }
    }
}
