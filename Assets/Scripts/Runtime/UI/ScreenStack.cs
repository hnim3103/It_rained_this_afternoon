using System;
using System.Collections.Generic;

namespace ItRained.UI {
    /// <summary>Menu screens as a stack: push a screen over the current one, Back returns to it; the root never pops.</summary>
    public sealed class ScreenStack<T> {
        private readonly Stack<T> _screens = new Stack<T>();

        public ScreenStack(T root) {
            _screens.Push(root);
        }

        public event Action<T, T> Changed;   // (hide, show)

        public T Top => _screens.Peek();

        public void Push(T screen) {
            T hide = Top;
            _screens.Push(screen);
            Changed?.Invoke(hide, screen);
        }

        public bool Back() {
            if (_screens.Count <= 1) {
                return false;
            }
            T hide = _screens.Pop();
            Changed?.Invoke(hide, Top);
            return true;
        }
    }
}
