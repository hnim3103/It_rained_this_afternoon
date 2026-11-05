# Third-party packs

Asset Store packs are not in Git: the Asset Store licence forbids redistributing their files. Import each one from
your own Asset Store account (Package Manager → My Assets → Download → Import), then move its folder here under the
name below. The street segments, materials and sky reference these paths.

| Folder | Pack (Asset Store) | Publisher | Used for |
|---|---|---|---|
| `SimplePolyCity/` | SimplePoly City – Low Poly Assets | VenCreations | Shop buildings, sidewalk, street props, trees |
| `CustomizableSkybox/` | Customizable skybox | Key Mouse | `Stylized/Sky` shader for the sky gradient |

After importing SimplePoly City, its materials use Built-in shaders: run **It Rained → Art → Build Street Segments**
(it converts nothing) only after converting them to URP Lit (Edit → Rendering → Materials → Convert Selected Built-in
Materials to URP, or the `_MainTex` → `_BaseMap` copy described in `Docs/art_direction.md`).
