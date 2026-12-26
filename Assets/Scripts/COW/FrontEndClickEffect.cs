using UnityEngine;

/// <summary>
/// Free Fire 1.62.2 front-end click effect.
/// Reconstructed from the recovered CIL control flow. The callback registration,
/// mouse/touch selection and animator activation are managed equivalents.
/// The world projection preserves the assigned Animator's existing camera depth
/// because the original ScreenToWorldPoint argument was not fully recovered.
/// </summary>
namespace COW
{
    internal class FrontEndClickEffect : MonoSingleton<FrontEndClickEffect>
    {
        public Animator m_ClickEffect;

        private void Start()
        {
            UICamera.onCustomInput += OnUICameraCustomInput;
        }

        private new void OnDestroy()
        {
            UICamera.onCustomInput -= OnUICameraCustomInput;
        }

        public override void Init()
        {
            base.Init();

            if (m_ClickEffect != null)
                m_ClickEffect.gameObject.SetActive(false);
        }

        public void Show()
        {
            if (m_ClickEffect == null)
                return;

            m_ClickEffect.gameObject.SetActive(true);
        }

        public void Hide()
        {
            if (m_ClickEffect == null)
                return;

            m_ClickEffect.gameObject.SetActive(false);
        }

        private void OnUICameraCustomInput()
        {
            Camera inputCamera = UICamera.mainCamera;
            Animator clickEffect = m_ClickEffect;
            if (inputCamera == null || clickEffect == null)
                return;

            Vector3 screenPosition;
            if (Input.GetMouseButtonDown(0))
            {
                screenPosition = Input.mousePosition;
            }
            else
            {
                bool foundTouchBegin = false;
                screenPosition = Vector3.zero;

                int touchCount = Input.touchCount;
                for (int i = 0; i < touchCount; i++)
                {
                    Touch touch = Input.GetTouch(i);
                    if (touch.phase != TouchPhase.Began)
                        continue;

                    screenPosition = touch.position;
                    foundTouchBegin = true;
                    break;
                }

                if (!foundTouchBegin)
                    return;
            }

            Transform effectTransform = clickEffect.transform;
            float depth = Vector3.Dot(
                effectTransform.position - inputCamera.transform.position,
                inputCamera.transform.forward);

            if (depth < inputCamera.nearClipPlane)
                depth = inputCamera.nearClipPlane;

            screenPosition.z = depth;
            effectTransform.position = inputCamera.ScreenToWorldPoint(screenPosition);
            clickEffect.gameObject.SetActive(true);
            clickEffect.Play(0);
        }
    }
}
