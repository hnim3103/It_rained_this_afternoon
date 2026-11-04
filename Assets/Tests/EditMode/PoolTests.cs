using System.Collections.Generic;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class PoolTests {
        private Transform _prefab;
        private Transform _parent;

        [SetUp]
        public void SetUp() {
            _prefab = new GameObject("Prefab").transform;
            _parent = new GameObject("Pool").transform;
        }

        [TearDown]
        public void TearDown() {
            Object.DestroyImmediate(_parent.gameObject);
            Object.DestroyImmediate(_prefab.gameObject);
        }

        [Test]
        public void WarmUp_CreatesInactiveItemsUnderTheParent() {
            var pool = new Pool<Transform>(_prefab, _parent, 5);
            Assert.That(pool.Created, Is.EqualTo(5));
            Assert.That(pool.Active, Is.EqualTo(0));
            Assert.That(_parent.childCount, Is.EqualTo(5));
            foreach (Transform child in _parent) {
                Assert.That(child.gameObject.activeSelf, Is.False);
            }
        }

        [Test]
        public void Get_ReturnsAnActiveItem_AndReleaseDeactivatesIt() {
            var pool = new Pool<Transform>(_prefab, _parent, 2);
            Transform item = pool.Get();
            Assert.That(item.gameObject.activeSelf, Is.True);
            Assert.That(pool.Active, Is.EqualTo(1));
            pool.Release(item);
            Assert.That(item.gameObject.activeSelf, Is.False);
            Assert.That(pool.Active, Is.EqualTo(0));
        }

        [Test]
        public void AfterWarmUp_GetAndReleaseCreateNothing() {
            var pool = new Pool<Transform>(_prefab, _parent, 20);
            var held = new List<Transform>();
            for (int cycle = 0; cycle < 1000; cycle++) {
                held.Add(pool.Get());
                if (held.Count == 20) {
                    foreach (Transform item in held) {
                        pool.Release(item);
                    }
                    held.Clear();
                }
            }
            Assert.That(pool.Created, Is.EqualTo(20));
        }

        [Test]
        public void AnEmptyPool_GrowsWhenNeeded() {
            var pool = new Pool<Transform>(_prefab, _parent, 1);
            pool.Get();
            pool.Get();
            Assert.That(pool.Created, Is.EqualTo(2));
            Assert.That(pool.Active, Is.EqualTo(2));
        }
    }
}
