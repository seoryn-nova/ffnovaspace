namespace GCommon
{
    /// <summary>
    /// Contract used by the recovered application module registry.
    /// </summary>
    public interface ISingletonModule
    {
        void Init();
        void Cleanup();
    }
}
