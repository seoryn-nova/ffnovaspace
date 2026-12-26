namespace GCommon
{
    public abstract class BaseGameContext
    {
        private bool m_HasInit;

        public BaseGame CurrentGame { get; internal set; }

        public void Init()
        {
            if (!m_HasInit)
            {
                OnInit();
                m_HasInit = true;
            }
        }

        public void Destory()
        {
            if (m_HasInit)
            {
                OnDestroy();
                m_HasInit = false;
            }
        }

        protected virtual void OnInit()
        {
        }

        protected virtual void OnDestroy()
        {
        }
    }
}
