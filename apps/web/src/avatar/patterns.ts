/**
 * Screen-space fill patterns, added to MeshStandardMaterial with onBeforeCompile:
 * - hatch: diagonal stripes (partially assessed, uncertainty layer);
 * - stipple: a dot grid (assessed with no findings, severity and trajectory layers).
 * Both are computed from gl_FragCoord (one extra fragment operation) and stay fixed on screen
 * while the model rotates. gl_FragCoord is in device pixels, so the period is multiplied by the
 * device pixel ratio (a shared uniform, not a constant baked into the shader): the pattern has the
 * same size in CSS pixels on standard and high-density screens, and a ratio change never recompiles.
 * Each pattern has its own cache key, so its program is compiled once and shared by every material.
 */
import type * as THREE from 'three';

/** Shared by every patterned material; AvatarScene keeps it equal to the renderer's pixel ratio. */
export const PATTERN_UNIFORMS = { p4dDpr: { value: 1 } };

/** CSS pixels. */
export const HATCH_PERIOD_PX = 7;
export const STIPPLE_PERIOD_PX = 5;
const PATTERN_LIGHT = 'vec3(0.86, 0.89, 0.93)';

function patternProps(key: string, glsl: string) {
  return {
    onBeforeCompile: (shader: THREE.WebGLProgramParametersWithUniforms) => {
      shader.uniforms.p4dDpr = PATTERN_UNIFORMS.p4dDpr;
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float p4dDpr;')
        .replace('#include <dithering_fragment>', `#include <dithering_fragment>\n${glsl}`);
    },
    customProgramCacheKey: () => key,
  };
}

export const HATCH_MATERIAL_PROPS = patternProps('p4d-hatch-v2', `
  float p4dStripe = step(0.5, fract((gl_FragCoord.x + gl_FragCoord.y) / (${HATCH_PERIOD_PX.toFixed(1)} * p4dDpr)));
  gl_FragColor.rgb = mix(gl_FragColor.rgb, ${PATTERN_LIGHT}, p4dStripe * 0.75);`);

export const STIPPLE_MATERIAL_PROPS = patternProps('p4d-stipple-v1', `
  float p4dPeriod = ${STIPPLE_PERIOD_PX.toFixed(1)} * p4dDpr;
  vec2 p4dCell = mod(gl_FragCoord.xy, p4dPeriod) - 0.5 * p4dPeriod;
  float p4dDot = 1.0 - smoothstep(0.24 * p4dPeriod - 0.5, 0.24 * p4dPeriod + 0.5, length(p4dCell));
  gl_FragColor.rgb = mix(gl_FragColor.rgb, ${PATTERN_LIGHT}, p4dDot * 0.85);`);
