/**
 * Outlines without post-processing: an inverted hull extruded in clip space, drawn only outside
 * the structure's silhouette.
 *
 * - A stencil mask (an invisible copy of each mesh; no colour, no depth) writes a reference value
 *   over the silhouette first (`stencilMaskMaterial`).
 * - The outline (`OutlineMaterial`) then draws the mesh's back faces pushed out along the
 *   screen-space normal by a fixed number of CSS pixels, with stencil test "not equal": only the
 *   ring outside the silhouette survives. The offset is applied after projection, so the width is
 *   the same at any zoom and is unaffected by the node's (quantisation) scale.
 *
 * Materials are created once per scene; colour, width, pulse and hatch are uniforms, so changing
 * them never recompiles a program. The pulse is one shared uniform updated once per frame.
 */
import * as THREE from 'three';

/** Stencil reference values, one per outline family. */
export const STENCIL = { lungs: 1, heart: 2, selected: 3, highlighted: 4, pleura: 5 } as const;

/** Shared by every outline material of one scene. */
export interface OutlineUniforms {
  /** Canvas size in CSS pixels. */
  p4dResolution: { value: THREE.Vector2 };
  /** 0..1, updated once per frame; only materials with p4dPulsing = 1 use it. */
  p4dPulse: { value: number };
  /** Device pixel ratio, for the hatch period in device pixels. */
  p4dDpr: { value: number };
}

export function createOutlineUniforms(): OutlineUniforms {
  return { p4dResolution: { value: new THREE.Vector2(1, 1) }, p4dPulse: { value: 0 }, p4dDpr: { value: 1 } };
}

const VERTEX = /* glsl */ `
  uniform vec2 p4dResolution;
  uniform float p4dWidth;
  uniform float p4dPulse;
  uniform float p4dPulsing;
  void main() {
    vec4 clip = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    vec3 n = mat3(projectionMatrix) * (normalMatrix * normal);
    vec2 dir = length(n.xy) > 1e-6 ? normalize(n.xy) : vec2(0.0);
    float width = p4dWidth * mix(1.0, 0.7 + 0.6 * p4dPulse, p4dPulsing);
    clip.xy += dir * width * 2.0 / p4dResolution * clip.w;
    gl_Position = clip;
  }`;

const FRAGMENT = /* glsl */ `
  uniform vec3 p4dColor;
  uniform float p4dHatched;
  uniform float p4dDpr;
  void main() {
    float stripe = step(0.5, fract((gl_FragCoord.x + gl_FragCoord.y) / (7.0 * p4dDpr)));
    vec3 color = mix(p4dColor, vec3(0.86, 0.89, 0.93), stripe * p4dHatched * 0.75);
    gl_FragColor = vec4(color, 1.0);
  }`;

export interface OutlineOptions {
  color: string;
  /** CSS pixels beyond the silhouette. */
  widthPx: number;
  stencilRef: number;
  pulsing?: boolean;
  hatched?: boolean;
  /** Hidden behind nearer surfaces (default false: an x-ray outline, visible through everything). */
  depthTest?: boolean;
}

/** A clip-space outline; set `color`, `hatched` or the width through its uniforms, never rebuild it. */
export class OutlineMaterial extends THREE.ShaderMaterial {
  constructor(shared: OutlineUniforms, { color, widthPx, stencilRef, pulsing = false, hatched = false, depthTest = false }: OutlineOptions) {
    super({
      uniforms: {
        ...shared,
        p4dColor: { value: new THREE.Color(color) },
        p4dWidth: { value: widthPx },
        p4dPulsing: { value: pulsing ? 1 : 0 },
        p4dHatched: { value: hatched ? 1 : 0 },
      },
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      side: THREE.BackSide,
      transparent: true,
      depthWrite: false,
      // By default an x-ray outline: visible through whatever is in front, so a selected structure
      // inside or behind another one is still marked.
      depthTest,
      stencilWrite: true,
      stencilRef,
      stencilFunc: THREE.NotEqualStencilFunc,
      stencilFail: THREE.KeepStencilOp,
      stencilZFail: THREE.KeepStencilOp,
      stencilZPass: THREE.KeepStencilOp,
    });
  }
  setColor(color: string) {
    (this.uniforms.p4dColor.value as THREE.Color).set(color);
  }
  setHatched(hatched: boolean) {
    this.uniforms.p4dHatched.value = hatched ? 1 : 0;
  }
}

/** Invisible copy of a mesh that writes `stencilRef` over its whole silhouette (no colour, no depth). */
export function stencilMaskMaterial(stencilRef: number): THREE.MeshBasicMaterial {
  return new THREE.MeshBasicMaterial({
    colorWrite: false,
    depthWrite: false,
    depthTest: false,
    side: THREE.DoubleSide,
    // Transparent double-sided materials are otherwise drawn twice (back faces, then front faces);
    // a mask has no colour, so one pass is enough.
    forceSinglePass: true,
    transparent: true,
    stencilWrite: true,
    stencilRef,
    stencilFunc: THREE.AlwaysStencilFunc,
    stencilZPass: THREE.ReplaceStencilOp,
    stencilZFail: THREE.ReplaceStencilOp,
  });
}

/** Render order: masks before the fills and outlines that test them. */
export const RENDER_ORDER = {
  lungMask: 0,
  part: 1,
  context: 1,
  skin: 3,
  pleura: 5,
  pleuraMask: 6,
  pleuraEdge: 7,
  heartMask: 8,
  heartOutline: 9,
  selectedMask: 10,
  selectedOutline: 11,
  highlightMask: 12,
  highlightOutlineInk: 13,
  highlightOutlineCore: 14,
} as const;
