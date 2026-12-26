namespace TsiU
{
    /// <summary>
    /// Managed reconstruction of TsiU.TSingleton<T>.
    /// The recovered generic constraint is class,new(); the CIL getter lazily
    /// initializes the static instance when it is null.
    /// </summary>
    public class TSingleton<T> where T : class, new()
    {
        private static T _instance;

        public static T instance
        {
            get
            {
                if (_instance == null)
                    _instance = new T();

                return _instance;
            }
        }
    }
}
