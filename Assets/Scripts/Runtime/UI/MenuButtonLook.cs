using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;

namespace ItRained.UI {
    /// <summary>
    /// A title-menu button as in the reference menu (designer, 2026-11-22): the selected one is yellow with navy text and a
    /// glow, the others navy with white text. The mouse selects what it points at, so mouse and keys share one look.
    /// </summary>
    public sealed class MenuButtonLook : MonoBehaviour, ISelectHandler, IDeselectHandler, IPointerEnterHandler {
        [SerializeField] private TMP_Text _label;
        [SerializeField] private GameObject _glow;
        [SerializeField] private Color _labelColor = Color.white;
        [SerializeField] private Color _selectedLabelColor = new Color32(0x1E, 0x2A, 0x44, 0xFF);   // palette 28

        private void OnEnable() => Show(EventSystem.current != null && EventSystem.current.currentSelectedGameObject == gameObject);

        public void OnSelect(BaseEventData eventData) => Show(true);

        public void OnDeselect(BaseEventData eventData) => Show(false);

        public void OnPointerEnter(PointerEventData eventData) => EventSystem.current.SetSelectedGameObject(gameObject);

        private void Show(bool selected) {
            _label.color = selected ? _selectedLabelColor : _labelColor;
            _glow.SetActive(selected);
        }
    }
}
