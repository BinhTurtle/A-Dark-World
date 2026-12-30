using UnityEngine;
using UnityEngine.InputSystem;

namespace ADarkWorld.Campfire
{
    public class CampfireController : MonoBehaviour
    {
        [SerializeField] private CampfireConfigSO config;
        [SerializeField] private SpriteRenderer fireRenderer;
        [SerializeField] private InputActionReference stokeAction;
        [SerializeField] private int woodCount = 3;

        private CampfireFuelState _state;

        private void Awake()
        {
            _state = new CampfireFuelState(config.initialFuel, config.maxFuel, config.stokeGain);
        }

        private void OnEnable()
        {
            if (stokeAction != null)
            {
                stokeAction.action.performed += OnStokePerformed;
                stokeAction.action.Enable();
            }
        }

        private void OnDisable()
        {
            if (stokeAction != null)
            {
                stokeAction.action.performed -= OnStokePerformed;
            }
        }

        private void OnStokePerformed(InputAction.CallbackContext ctx)
        {
            if (_state.TryStoke(ref woodCount) && fireRenderer != null && config.burningSprite != null)
            {
                fireRenderer.sprite = config.burningSprite;
            }
        }
    }
}
