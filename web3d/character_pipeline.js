/**
 * Three.js PBR + Skeletal Animation + Facial Blendshape + Cinematic Lighting Pipeline
 * for THOR VS THANOS (awaits real rigged GLB/GLTF models in assets/models/).
 *
 * Intentionally does NOT fake photorealistic characters with primitives or flat PNGs.
 */

import * as THREE from 'https://unpkg.com/three@0.168.0/build/three.module.js';
import { GLTFLoader } from 'https://unpkg.com/three@0.168.0/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'https://unpkg.com/three@0.168.0/examples/jsm/loaders/DRACOLoader.js';

export const QUALITY_PRESETS = {
  high:   { pixelRatio: Math.min(window.devicePixelRatio || 1, 2), shadowSize: 2048, fogDensity: 0.025, enableDynamicLights: true },
  medium: { pixelRatio: Math.min(window.devicePixelRatio || 1, 1.5), shadowSize: 1024, fogDensity: 0.032, enableDynamicLights: true },
  low:    { pixelRatio: 1, shadowSize: 512, fogDensity: 0.04, enableDynamicLights: false },
};

const STONE_COLORS = {
  Stone_Power:   0xd946ef,
  Stone_Space:   0x38bdf8,
  Stone_Reality: 0xef4444,
  Stone_Soul:    0xf97316,
  Stone_Time:    0x22c55e,
  Stone_Mind:    0xfde047,
};

export class CinematicCharacterRig {
  constructor(charId, manifestEntry, lodGroup, animations) {
    this.charId = charId;
    this.manifest = manifestEntry;
    this.root = lodGroup;
    this.mixer = new THREE.AnimationMixer(lodGroup);
    this.actions = new Map();
    this.activeAction = null;
    this.morphMeshes = [];
    this.springBones = [];
    this.stoneMaterials = new Map();
    this.emissiveEyeMaterials = [];
    this.blinkTimer = 2.0 + Math.random() * 2.5;
    this.expressionTarget = { brow_angry: 0.25, brow_focus: 0.35, pain_wince: 0, smirk: 0, mouth_open: 0 };

    for (const clip of animations || []) {
      this.actions.set(clip.name.toLowerCase(), this.mixer.clipAction(clip));
    }

    lodGroup.traverse((obj) => {
      if (obj.isMesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
        if (obj.morphTargetDictionary && obj.morphTargetInfluences) {
          this.morphMeshes.push(obj);
        }
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const m of mats) {
          if (!m) continue;
          if (this.charId === 'thor' && /eye/i.test(m.name || '')) {
            this.emissiveEyeMaterials.push(m);
          }
          if (this.charId === 'thanos' && STONE_COLORS[obj.name]) {
            this.stoneMaterials.set(obj.name, m);
          }
        }
      }
      if (obj.isBone && /(hair|cape|tunic|fauld|pauldron)/i.test(obj.name || '')) {
        this.springBones.push({ bone: obj, restRot: obj.rotation.clone(), phase: Math.random() * Math.PI * 2 });
      }
    });
  }

  playAction(name, { fade = 0.16, loop = true, timeScale = 1.0 } = {}) {
    const action = this.actions.get(name.toLowerCase());
    if (!action || action === this.activeAction) return false;
    action.reset();
    action.setEffectiveTimeScale(timeScale);
    action.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, loop ? Infinity : 1);
    action.clampWhenFinished = !loop;
    action.fadeIn(fade).play();
    if (this.activeAction) this.activeAction.fadeOut(fade);
    this.activeAction = action;
    return true;
  }

  setExpression(partial) {
    Object.assign(this.expressionTarget, partial);
  }

  setPowerGlow(intensity) {
    const k = THREE.MathUtils.clamp(intensity, 0, 1);
    for (const m of this.emissiveEyeMaterials) {
      if ('emissiveIntensity' in m) m.emissiveIntensity = 0.4 + k * 4.5;
    }
    for (const [stoneName, m] of this.stoneMaterials.entries()) {
      if ('emissive' in m) {
        m.emissive.setHex(STONE_COLORS[stoneName] || 0xd946ef);
        m.emissiveIntensity = 0.6 + k * 5.0;
      }
    }
  }

  update(dt, elapsed, windStrength = 0.35) {
    this.mixer.update(dt);

    // Natural blinking + facial expression interpolation
    this.blinkTimer -= dt;
    const blinking = this.blinkTimer <= 0.12 && this.blinkTimer >= 0;
    if (this.blinkTimer < 0) this.blinkTimer = 2.6 + Math.random() * 2.8;

    for (const mesh of this.morphMeshes) {
      const dict = mesh.morphTargetDictionary;
      const inf = mesh.morphTargetInfluences;
      if (dict.blink_l !== undefined) inf[dict.blink_l] = blinking ? 1.0 : 0.0;
      if (dict.blink_r !== undefined) inf[dict.blink_r] = blinking ? 1.0 : 0.0;
      for (const [key, val] of Object.entries(this.expressionTarget)) {
        if (dict[key] !== undefined) {
          inf[dict[key]] += (val - inf[dict[key]]) * Math.min(1, dt * 8);
        }
      }
    }

    // Secondary motion for hair/cape/armor chains
    for (const sb of this.springBones) {
      const sway = Math.sin(elapsed * 4.2 + sb.phase) * 0.08 * (0.4 + windStrength);
      sb.bone.rotation.x = sb.restRot.x + sway;
      sb.bone.rotation.z = sb.restRot.z + sway * 0.45;
    }
  }
}

export class ThorThanos3DPipeline {
  constructor(canvas, quality = 'high') {
    this.canvas = canvas;
    this.quality = quality;
    this.preset = QUALITY_PRESETS[quality] || QUALITY_PRESETS.high;
    this.cache = new Map();
    this.rigs = new Map();
    this.elapsed = 0;

    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(this.preset.pixelRatio);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x090616);
    this.scene.fog = new THREE.FogExp2(0x0c0820, this.preset.fogDensity);

    this.camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.1, 120);
    this.camera.position.set(0, 1.65, 6.4);
    this.cameraTarget = new THREE.Vector3(0, 1.25, 0);

    this.dracoLoader = new DRACOLoader();
    this.dracoLoader.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
    this.gltfLoader = new GLTFLoader();
    this.gltfLoader.setDRACOLoader(this.dracoLoader);

    this._setupLighting();
  }

  _setupLighting() {
    this.scene.add(new THREE.HemisphereLight(0x88b4ff, 0x241236, 0.65));

    this.keyLight = new THREE.DirectionalLight(0xfff4e0, 2.2);
    this.keyLight.position.set(4, 7, 5);
    this.keyLight.castShadow = true;
    this.keyLight.shadow.mapSize.set(this.preset.shadowSize, this.preset.shadowSize);
    this.scene.add(this.keyLight);

    // Character-specific cinematic rim lights
    this.thanosRim = new THREE.DirectionalLight(0xa855f7, 2.4);
    this.thanosRim.position.set(-5, 3, -3);
    this.scene.add(this.thanosRim);

    this.thorRim = new THREE.DirectionalLight(0x38bdf8, 2.4);
    this.thorRim.position.set(5, 3.5, -3);
    this.scene.add(this.thorRim);

    this.thanosGlow = new THREE.PointLight(0xd946ef, 3.0, 9);
    this.thanosGlow.position.set(-1.6, 1.5, 1.2);
    this.thorLightning = new THREE.PointLight(0x7ce8ff, 0.0, 10);
    this.thorLightning.position.set(1.6, 2.2, 1.2);
    if (this.preset.enableDynamicLights) {
      this.scene.add(this.thanosGlow);
      this.scene.add(this.thorLightning);
    }

    // Subtle reflective ground plane
    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(32, 32),
      new THREE.MeshStandardMaterial({ color: 0x161024, roughness: 0.58, metalness: 0.35 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    this.scene.add(floor);
  }

  async loadManifest(manifestUrl = '../assets/models/character_manifest.json') {
    const res = await fetch(manifestUrl);
    if (!res.ok) throw new Error(`Manifest load failed: ${res.status}`);
    this.manifest = await res.json();
    return this.manifest;
  }

  async loadGLB(url) {
    if (this.cache.has(url)) return this.cache.get(url);
    const gltf = await this.gltfLoader.loadAsync(url);
    this.cache.set(url, gltf);
    return gltf;
  }

  async loadCharacter(charId, positionX = 0, facingY = 0) {
    const entry = this.manifest?.characters?.[charId];
    if (!entry) throw new Error(`Unknown character: ${charId}`);

    const lod = new THREE.LOD();
    const distances = { lod0: 0, lod1: 8, lod2: 18 };
    let animations = [];
    const missing = [];

    for (const [tier, url] of Object.entries(entry.lod_paths)) {
      try {
        const gltf = await this.loadGLB(url);
        if (tier === 'lod0') animations = gltf.animations || [];
        lod.addLevel(gltf.scene.clone(true), distances[tier] ?? 10);
      } catch {
        missing.push(url);
      }
    }

    if (lod.levels.length === 0) {
      return { ok: false, charId, missing };
    }

    lod.position.set(positionX, 0, 0);
    lod.rotation.y = facingY;
    this.scene.add(lod);

    const rig = new CinematicCharacterRig(charId, entry, lod, animations);
    rig.playAction('idle');
    this.rigs.set(charId, rig);
    return { ok: true, charId, rig, missing };
  }

  setIntroCamera(shot) {
    if (shot === 'thanos_closeup') {
      this.camera.position.set(-1.35, 1.35, 2.35); // low-angle menacing close-up
      this.cameraTarget.set(-1.6, 2.05, 0);
    } else if (shot === 'thor_closeup') {
      this.camera.position.set(1.25, 1.75, 2.05);
      this.cameraTarget.set(1.6, 1.65, 0);
    } else {
      this.camera.position.set(0, 1.75, 6.4);
      this.cameraTarget.set(0, 1.25, 0);
    }
  }

  setQuality(quality) {
    this.quality = quality;
    this.preset = QUALITY_PRESETS[quality] || QUALITY_PRESETS.high;
    this.renderer.setPixelRatio(this.preset.pixelRatio);
    this.scene.fog.density = this.preset.fogDensity;
    this.keyLight.shadow.mapSize.set(this.preset.shadowSize, this.preset.shadowSize);
  }

  resize(width, height) {
    this.camera.aspect = width / Math.max(1, height);
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);
  }

  update(dt) {
    this.elapsed += dt;
    for (const rig of this.rigs.values()) {
      rig.update(dt, this.elapsed);
    }
    if (this.preset.enableDynamicLights) {
      this.thanosGlow.intensity = 2.6 + Math.sin(this.elapsed * 3.5) * 0.7;
      this.thorLightning.intensity = Math.random() < 0.04 ? 8.5 : Math.max(0, this.thorLightning.intensity - dt * 28);
    }
    this.camera.lookAt(this.cameraTarget);
    this.renderer.render(this.scene, this.camera);
  }
}
