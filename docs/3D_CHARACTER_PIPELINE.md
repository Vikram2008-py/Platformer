# 3D Photorealistic Character Pipeline — THOR VS THANOS

## Honest Engine & Asset Audit

Your current playable game runs on **Python `pygame` (2D SDL2 sprite renderer)** bundled to WebAssembly with **pygbag** (`build/web/platformer.apk` & `build/web/platformer.tar.gz`).

Because of this:
- There is currently **no 3D renderer** (no Three.js / WebGL / Unreal Engine / Godot), **no rigged GLB/GLTF character meshes**, **no PBR texture maps**, and **no skeletal or facial blendshape assets** in the repository.
- This environment has **no Blender, no 3D modeling/sculpting tools, and no network access** to obtain legally licensed photorealistic Thor/Thanos models.
- Rather than fabricating fake "3D" out of flat PNGs or crude box/sphere primitives, all existing `pygame` 2D gameplay, animations, VFX, fullscreen 2P controls, and real-time spatial audio remain **100% intact and untouched**, while this folder provides the **production Three.js GLTF/PBR integration pipeline** ready for real rigged models.

---

## Required Asset Layout

Place your licensed, rigged GLB models (with Draco compression enabled) here:

```text
assets/models/
├── character_manifest.json        # Full bone, material, LOD, & animation contract
├── thor/
│   ├── thor_lod0.glb              # ~55k tris (hero close-ups & intro)
│   ├── thor_lod1.glb              # ~24k tris (normal fight distance)
│   ├── thor_lod2.glb              # ~9k tris  (far / low quality)
│   └── mjolnir.glb                # Separate weapon attached to Weapon_R bone
└── thanos/
    ├── thanos_lod0.glb            # ~68k tris (hero close-ups & intro)
    ├── thanos_lod1.glb            # ~28k tris (normal fight distance)
    ├── thanos_lod2.glb            # ~10k tris (far / low quality)
    └── infinity_gauntlet.glb      # Separate articulated gauntlet w/ 6 stone meshes
```

See [character_manifest.json](../assets/models/character_manifest.json) for:
- Exact required animation clip names (`idle`, `walk`, `run`, `jump`, `fall`, `land`, `dodge`, `block`, `light_1..3`, `heavy`, `air_attack`, `special_1`, `special_2`, `hit_react`, `knockback`, `knockdown`, `getup`, `ultimate`, `victory`, `defeat`).
- Required facial morph targets / blendshapes (`blink_l`, `blink_r`, `eye_look_x`, `eye_look_y`, `brow_angry`, `brow_focus`, `pain_wince`, `mouth_open`, `smirk`).
- PBR texture maps (Albedo sRGB, OpenGL Normal, packed ORM Linear, Emissive sRGB, optional SSS thickness & alpha-tested hair cards).
- Secondary physics bone chains (Thor's hair/cape/tunic; Thanos's pauldrons/faulds).
- Separate Infinity Stone material/mesh hooks (`Stone_Power`, `Stone_Space`, `Stone_Reality`, `Stone_Soul`, `Stone_Time`, `Stone_Mind`).

---

## Previewing Models with the Ready-Made Three.js Pipeline

A standalone Three.js PBR + skeletal animation + facial morph + cinematic lighting loader is prepared in:
- [web3d/character_pipeline.js](../web3d/character_pipeline.js)
- [web3d/viewer.html](../web3d/viewer.html)

It implements:
- `GLTFLoader` + `DRACOLoader` with caching and graceful missing-asset diagnostics (never substitutes fake geometry or static images).
- `THREE.LOD` switching between `LOD0` / `LOD1` / `LOD2`.
- `AnimationMixer` with smooth crossfading across all combat clips.
- Procedural facial controller (natural blinking, anger/pain/smirk/focus blendshapes, eye look-at).
- Secondary spring-damping bone driver for hair, cape, and armor attachments.
- Cinematic lighting rig:
  - **Thor**: cold blue-white directional key/rim + pulsing lightning point lights + emissive eye/armor overdrive.
  - **Thanos**: dark purple rim + warm golden gauntlet lighting + independent per-stone Infinity Stone emissive energy control.
- Graphics quality tiers (`high`, `medium`, `low`) scaling pixel ratio, shadow map resolution, and dynamic lights.
- Cinematic intro camera presets (low-angle Thanos close-up + gauntlet focus; Thor face close-up + lightning rim).

> Note: `web3d/` and `docs/` are ignored in `pygbag.ini` so the existing WebAssembly `build/web/` game stays clean and fast. To serve `web3d/viewer.html` locally once you add your `.glb` files:
> ```bash
> python3 -m http.server 8000
> # Open http://localhost:8000/web3d/viewer.html
> ```

---

## Recommended Creation / Optimization Workflow

1. **Modeling & Texturing**: Sculpt high-res anatomy/armor in Blender/ZBrush, bake normal/AO/curvature maps to clean game topology, author PBR maps in Substance 3D Painter.
2. **Rigging & Blendshapes**: Use a humanoid skeleton with twist bones, `Weapon_R`/`Weapon_L` sockets, articulated Infinity Gauntlet fingers, secondary cape/hair bone chains, and ARKit-style facial morph targets.
3. **Export**: Export glTF 2.0 Binary (`.glb`) with Draco compression (`KHR_draco_mesh_compression`) and embedded 1K/2K textures (convert heavy textures to KTX2/Basis for best WebGL memory efficiency).
4. **Licensing**: Ensure you hold proper licenses/rights for any likeness, armor, or character model you publish or deploy commercially.
