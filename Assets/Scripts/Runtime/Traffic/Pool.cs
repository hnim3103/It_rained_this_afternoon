using System.Collections.Generic;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Reuses instances so traffic never instantiates once the level is running.</summary>
    public sealed class Pool<T> where T : Component {
        private readonly T _prefab;
        private readonly Transform _parent;
        private readonly Stack<T> _idle = new Stack<T>();

        public Pool(T prefab, Transform parent, int warm) {
            _prefab = prefab;
            _parent = parent;
            for (int i = 0; i < warm; i++) {
                T item = Create();
                item.gameObject.SetActive(false);
                _idle.Push(item);
            }
        }

        public int Created { get; private set; }
        public int Active { get; private set; }

        public T Get() {
            T item = _idle.Count > 0 ? _idle.Pop() : Create();
            item.gameObject.SetActive(true);
            Active++;
            return item;
        }

        public void Release(T item) {
            item.gameObject.SetActive(false);
            _idle.Push(item);
            Active--;
        }

        private T Create() {
            Created++;
            return Object.Instantiate(_prefab, _parent);
        }
    }
}