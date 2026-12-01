import { Component, useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from 'react';
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber';
import { OrbitControls, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib';
import type { PatientState, VisualLayer } from '@patient4d/contracts';
import { heartOutlineStyle, INK_COLOR, NOT_ASSESSED_COLOR, organStyle, SELECTED_COLOR } from './colors';
import { buildAnatomyModel, ENVELOPE_IDS, focusFadedIds, gapAnchors, isLungId, pickAnatomy, type AnatomyModel, type AnatomyPart } from './anatomyModel';
import { createOutlineUniforms, OutlineMaterial, RENDER_ORDER, STENCIL, stencilMaskMaterial } from './outline';
import { HATCH_MATERIAL_PROPS, PATTERN_UNIFORMS, STIPPLE_MATERIAL_PROPS } from './patterns';
import { BADGE_HEIGHT_PX, InfoGapLayer } from './InfoGapBadges';
import modelUrl from './assets/hra-male-avatar.glb?url';

interface SceneProps {
  patientState: PatientState;
  layer: VisualLayer;
  selectedAnatomyId: string | null;
  highlightedAnatomyIds: string[];
  focusAnatomyIds: string[];
  /** Incremented by the reset-view button: returns the camera to its home framing even when nothing is focused. */
  resetToken?: number;
  onAnatomySelect: (anatomyId: string | null) => void;
  onModelReady: (model: AnatomyModel) => void;
  /** A DOM element over the canvas, shown at the canvas edge when the selected structure is off screen. */
  edgeCue: RefObject<HTMLDivElement>;
  /** A DOM layer over the canvas for the information-gap badges and trajectory tags. */
  markers: RefObject<HTMLDivElement>;
  /** Dark host theme: lighter context anatomy, outlines and lighting, so the body reads on a dark ground. */
  dark?: boolean;
}

export const CAMERA_FOV = 40;
/** How far past the whole-body (home) framing the user may zoom out, as a multiple of its distance. */
const MAX_ZOOM_OUT = 1.25;
/** Starting camera before the model is placed; also fixes the home viewing direction (anterior, slightly above). */
export const HOME_CAMERA_POSITION: [number, number, number] = [0, 0.1, 3.3];
const HOME_DIRECTION = new THREE.Vector3(...HOME_CAMERA_POSITION).normalize();
/** Home view frames the whole model (skin included), centred horizontally and vertically. */
/** Breathing room around the whole body in the home view (fitBoxDistance is a tight fit). */
const HOME_MARGIN = 1.08;
const FOCUS_MARGIN = 1.15;
/** Space kept above the top badge in the home view (CSS pixels), on top of HOME_MARGIN. */
const BADGE_GAP_PX = 2;
const NEUTRAL = '#9aa5b4';
/** Context anatomy (skin, supporting heart structures) on a dark ground: lighter, so it does not sink into the background. */
const NEUTRAL_DARK = '#dde3ec';
/** Iris (orientation only): dark, outside the clinical colour scales. The eye globes are the selectable structure 'eyes'. */
const EYE_IRIS = '#2b3140';
/** Opacity factor for structures outside an active focus. */
const FOCUS_FADE = 0.27;
/** Outline widths in CSS pixels. */
const HEART_OUTLINE_PX = 3;
const SELECTED_OUTLINE_PX = 1.5;
const HIGHLIGHT_OUTLINE_PX = 6;
const HIGHLIGHT_CORE_PX = 3.5;
/** Pleura rim edge: thinner and lower contrast than the selection outline, so it never reads as selected. */
const PLEURA_EDGE_PX = 1.25;
const PLEURA_EDGE_COLOR = '#5b6275';
const PLEURA_EDGE_COLOR_DARK = '#a9b3c6';
/** Not-assessed wireframes on a dark ground: a little more opaque, so the grey lines stay visible. */
const WIREFRAME_OPACITY_DARK = 0.55;
const EDGE_CUE_INSET = 28;
/** Lungs, their lobes and the pleural envelopes: faded together on hover. */
const isLungRegion = (id: string) => /^(lung_(left|right)|pleural_space_(left|right))(\.|$)/.test(id);

/** Catches a failed model load inside the canvas so the rest of the avatar keeps working. */
export class ModelBoundary extends Component<{ children: ReactNode; onError: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    this.props.onError();
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

type PleuraMode = 'rim' | 'full' | null;

function Part({ part, style, seeThrough, focusFaded, pleura, dark }: {
  part: AnatomyPart;
  dark: boolean;
  style: ReturnType<typeof organStyle>;
  /** See-through while the pointer is over the lungs, so the heart behind them is visible. */
  seeThrough: boolean;
  /** Outside an active focus: drawn at about a quarter of its opacity. */
  focusFaded: boolean;
  /**
   * Pleural spaces only. 'rim': drawn only outside the lungs' silhouette (stencil), so the envelope
   * shows as a rim around each lung and never over it. 'full': the whole envelope, translucent
   * (when the pleura is selected or highlighted).
   */
  pleura: PleuraMode;
}) {
  const base = dark && style.pattern === 'wireframe' ? Math.max(style.opacity, WIREFRAME_OPACITY_DARK) : style.opacity;
  let opacity = pleura === 'rim' ? Math.min(base, 0.5) : pleura === 'full' ? Math.min(base, 0.3) : base;
  if (seeThrough) opacity = Math.min(opacity, 0.12);
  if (focusFaded) opacity *= FOCUS_FADE;
  return (
    <mesh
      geometry={part.geometry}
      position={part.position}
      quaternion={part.quaternion}
      scale={part.scale}
      userData={{ anatomyId: part.anatomyId }}
      renderOrder={pleura ? RENDER_ORDER.pleura : RENDER_ORDER.part}
    >
      <meshStandardMaterial
        // A new material only when the pattern changes (layer or state change), never per frame.
        // Opacity, depth writes and the stencil test are plain properties: changing them does not recompile.
        key={style.pattern}
        color={style.color}
        transparent
        opacity={opacity}
        depthWrite={!pleura && !seeThrough && !focusFaded}
        wireframe={style.pattern === 'wireframe'}
        side={pleura ? THREE.DoubleSide : THREE.FrontSide}
        roughness={0.65}
        stencilWrite={pleura === 'rim'}
        stencilRef={STENCIL.lungs}
        stencilFunc={THREE.NotEqualStencilFunc}
        {...(style.pattern === 'hatched' ? HATCH_MATERIAL_PROPS : style.pattern === 'stippled' ? STIPPLE_MATERIAL_PROPS : {})}
      />
    </mesh>
  );
}

const noRaycast = () => null;

/** A copy of a part drawn with a shared mask or outline material; never picked by clicks. */
function Overlay({ part, material, renderOrder }: { part: AnatomyPart; material: THREE.Material; renderOrder: number }) {
  return (
    <mesh
      geometry={part.geometry}
      position={part.position}
      quaternion={part.quaternion}
      scale={part.scale}
      material={material}
      renderOrder={renderOrder}
      raycast={noRaycast}
    />
  );
}

/** Skin and supporting heart structures: neutral, translucent, never selectable (no handlers, outside the clickable group). */
function ContextPart({ part, dark }: { part: AnatomyPart; dark: boolean }) {
  const skin = part.sourceNode.includes('VH_M_skin');
  const look = part.sourceNode.some((n) => n.startsWith('VH_M_iris_')) ? { color: EYE_IRIS, opacity: 0.7 }
    : { color: dark ? NEUTRAL_DARK : NEUTRAL, opacity: skin ? (dark ? 0.14 : 0.1) : (dark ? 0.36 : 0.25) };
  return (
    <mesh geometry={part.geometry} position={part.position} quaternion={part.quaternion} scale={part.scale} renderOrder={skin ? RENDER_ORDER.skin : RENDER_ORDER.context} raycast={noRaycast}>
      <meshStandardMaterial color={look.color} transparent opacity={look.opacity} depthWrite={false} roughness={0.8} />
    </mesh>
  );
}

/** Masks and outline materials, created once per scene and disposed with it. */
function useOutlineKit(dark: boolean) {
  const kit = useMemo(() => {
    const uniforms = createOutlineUniforms();
    return {
      uniforms,
      masks: {
        lungs: stencilMaskMaterial(STENCIL.lungs),
        heart: stencilMaskMaterial(STENCIL.heart),
        selected: stencilMaskMaterial(STENCIL.selected),
        highlighted: stencilMaskMaterial(STENCIL.highlighted),
      },
      pleuraMask: stencilMaskMaterial(STENCIL.pleura),
      pleuraEdge: new OutlineMaterial(uniforms, { color: PLEURA_EDGE_COLOR, widthPx: PLEURA_EDGE_PX, stencilRef: STENCIL.pleura, depthTest: true }),
      heart: new OutlineMaterial(uniforms, { color: NOT_ASSESSED_COLOR, widthPx: HEART_OUTLINE_PX, stencilRef: STENCIL.heart }),
      selected: new OutlineMaterial(uniforms, { color: SELECTED_COLOR, widthPx: SELECTED_OUTLINE_PX, stencilRef: STENCIL.selected }),
      highlightInk: new OutlineMaterial(uniforms, { color: INK_COLOR, widthPx: HIGHLIGHT_OUTLINE_PX, stencilRef: STENCIL.highlighted, pulsing: true }),
      highlightCore: new OutlineMaterial(uniforms, { color: '#ffffff', widthPx: HIGHLIGHT_CORE_PX, stencilRef: STENCIL.highlighted, pulsing: true }),
    };
  }, []);
  useEffect(() => () => {
    for (const material of [...Object.values(kit.masks), kit.pleuraMask, kit.pleuraEdge, kit.heart, kit.selected, kit.highlightInk, kit.highlightCore]) material.dispose();
  }, [kit]);
  // Theme switch: a uniform change, no new material.
  useEffect(() => kit.pleuraEdge.setColor(dark ? PLEURA_EDGE_COLOR_DARK : PLEURA_EDGE_COLOR), [kit, dark]);
  return kit;
}

/**
 * When the selected structure is entirely out of view (its bounds outside the camera frustum),
 * pins the cue element to the canvas edge in the direction of its centre and points it there.
 * Writes the element's style directly, only when it changes: no React render per frame.
 */
function EdgeCue({ target, cue }: { target: THREE.Box3 | null; cue: RefObject<HTMLDivElement> }) {
  const { camera, size } = useThree();
  const last = useRef('');
  const scratch = useMemo(() => ({ projected: new THREE.Vector3(), frustum: new THREE.Frustum(), matrix: new THREE.Matrix4() }), []);
  useFrame(() => {
    const el = cue.current;
    if (!el) return;
    let next = 'none';
    const { projected, frustum, matrix } = scratch;
    if (target && !frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)).intersectsBox(target)) {
      target.getCenter(projected).project(camera);
      const behind = projected.z > 1;
      const dx = behind ? -projected.x : projected.x;
      const dy = behind ? -projected.y : projected.y;
      const m = Math.max(Math.abs(dx), Math.abs(dy), 1e-6);
      const x = THREE.MathUtils.clamp(((dx / m + 1) / 2) * size.width, EDGE_CUE_INSET, size.width - EDGE_CUE_INSET);
      const y = THREE.MathUtils.clamp(((1 - dy / m) / 2) * size.height, EDGE_CUE_INSET, size.height - EDGE_CUE_INSET);
      next = `${x.toFixed(0)},${y.toFixed(0)},${Math.atan2(-dy, dx).toFixed(2)}`;
    }
    if (next === last.current) return;
    last.current = next;
    if (next === 'none') {
      el.style.display = 'none';
      return;
    }
    const [x, y, angle] = next.split(',').map(Number);
    el.style.display = 'flex';
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    // Anchor the label inside the edge it is pinned to (left edge: its left side; right edge: its right side).
    const tx = -100 * (x - EDGE_CUE_INSET) / Math.max(1, size.width - 2 * EDGE_CUE_INSET);
    const ty = -100 * (y - EDGE_CUE_INSET) / Math.max(1, size.height - 2 * EDGE_CUE_INSET);
    el.style.transform = `translate(${tx.toFixed(0)}%, ${ty.toFixed(0)}%)`;
    el.style.setProperty('--p4d-cue-angle', `${angle}rad`);
  });
  return null;
}

/** Camera distance at which a box's bounding sphere fits the narrower of the two fields of view. */
/** Camera distance that fits a box's front face (height and width) seen head-on: tighter than a sphere for a tall body. */
function fitBoxDistance(box: THREE.Box3, aspect: number): number {
  const size = box.getSize(new THREE.Vector3());
  const tanHalfVertical = Math.tan(THREE.MathUtils.degToRad(CAMERA_FOV / 2));
  const tanHalfHorizontal = tanHalfVertical * aspect;
  return Math.max(size.y / 2 / tanHalfVertical, size.x / 2 / tanHalfHorizontal) + size.z / 2;
}

/**
 * Home framing that counts the question badges as part of the picture: the box is extended upward
 * to the top of the highest badge, then centred. Badges are a fixed pixel height, so their height in
 * world units depends on the distance being solved for; a few passes converge.
 */
function fitHome(box: THREE.Box3, aspect: number, heightPx: number, badgeTopY: number | null): { target: THREE.Vector3; distance: number } {
  const framed = box.clone();
  let distance = fitBoxDistance(framed, aspect) * HOME_MARGIN;
  if (badgeTopY !== null && heightPx > 0) {
    const tanHalfVertical = Math.tan(THREE.MathUtils.degToRad(CAMERA_FOV / 2));
    for (let i = 0; i < 4; i++) {
      const worldPerPx = (2 * distance * tanHalfVertical) / heightPx;
      framed.max.y = Math.max(box.max.y, badgeTopY + (BADGE_HEIGHT_PX + BADGE_GAP_PX) * worldPerPx);
      distance = fitBoxDistance(framed, aspect) * HOME_MARGIN;
    }
  }
  return { target: framed.getCenter(new THREE.Vector3()), distance };
}

function fitDistance(box: THREE.Box3, aspect: number): number {
  const radius = box.getSize(new THREE.Vector3()).length() / 2;
  const halfVertical = THREE.MathUtils.degToRad(CAMERA_FOV / 2);
  const halfHorizontal = Math.atan(Math.tan(halfVertical) * aspect);
  return radius / Math.sin(Math.min(halfVertical, halfHorizontal));
}

/**
 * Home = the whole body framed from the front (from the model's bounding boxes);
 * focus = the focused structures framed. reset_view (no focus) returns home.
 */
function CameraRig({ model, focusAnatomyIds, resetToken, badgeTopY }: { model: AnatomyModel; focusAnatomyIds: string[]; resetToken: number; badgeTopY: number | null }) {
  const controls = useRef<OrbitControlsImpl>(null);
  const { camera, get } = useThree();
  // Only the home framing uses the badges; outside home this stays null so badge changes do not move a focused camera.
  const homeBadgeTopY = focusAnatomyIds.length === 0 ? badgeTopY : null;
  const goal = useMemo(() => {
    const { width, height } = get().size;
    const home = focusAnatomyIds.length === 0;
    // Home: every mesh, including the unlabelled skin (the 'body' id alone leaves out the head).
    const wholeModel = model.parts.reduce((acc, part) => acc.union(part.box), new THREE.Box3());
    const box = (home ? null : model.box(focusAnatomyIds)) ?? wholeModel;
    const aspect = width / Math.max(1, height);
    // Zooming out stops a little past the whole-body framing: further out only shrinks the body.
    const maxDistance = fitHome(wholeModel, aspect, height, null).distance * MAX_ZOOM_OUT;
    if (home) {
      const fit = fitHome(box, aspect, height, homeBadgeTopY);
      const distance = THREE.MathUtils.clamp(fit.distance, 0.45, 6);
      return { target: fit.target, distance, home, maxDistance: Math.max(maxDistance, distance * MAX_ZOOM_OUT) };
    }
    const distance = THREE.MathUtils.clamp(fitDistance(box, aspect) * FOCUS_MARGIN, 0.45, 6);
    return { target: box.getCenter(new THREE.Vector3()), distance, home, maxDistance: Math.max(maxDistance, distance) };
    // resetToken: a new goal object restarts the animation home after the user has moved the camera.
  }, [model, focusAnatomyIds, get, resetToken, homeBadgeTopY]); // eslint-disable-line react-hooks/exhaustive-deps
  const placed = useRef(false);
  const settled = useRef(true);
  const lastGoal = useRef(goal);
  if (lastGoal.current !== goal) {
    lastGoal.current = goal;
    settled.current = false;
  }
  useFrame(() => {
    const orbit = controls.current;
    if (!orbit) return;
    if (!placed.current) {
      // First frame with the model: jump straight to the goal (no animation from the starting camera).
      orbit.target.copy(goal.target);
      camera.position.copy(goal.target).addScaledVector(HOME_DIRECTION, goal.distance);
      orbit.update();
      placed.current = true;
      settled.current = true;
      return;
    }
    if (settled.current) return;
    orbit.target.lerp(goal.target, 0.12);
    if (goal.home) {
      // Home is a fixed framing: ease the camera back to the anterior viewing direction too.
      const homePosition = goal.target.clone().addScaledVector(HOME_DIRECTION, goal.distance);
      camera.position.lerp(homePosition, 0.12);
      orbit.update();
      if (orbit.target.distanceTo(goal.target) < 0.004 && camera.position.distanceTo(homePosition) < 0.01) settled.current = true;
      return;
    }
    // Focus keeps the user's current viewing direction and moves target and distance.
    const offset = camera.position.clone().sub(orbit.target);
    offset.setLength(THREE.MathUtils.lerp(offset.length(), goal.distance, 0.12));
    camera.position.copy(orbit.target).add(offset);
    orbit.update();
    if (orbit.target.distanceTo(goal.target) < 0.004 && Math.abs(offset.length() - goal.distance) < 0.01) settled.current = true;
  });
  // The target is set imperatively above; passing it as a prop would reset it on every re-render.
  return <OrbitControls ref={controls} makeDefault enablePan minDistance={0.3} maxDistance={goal.maxDistance} onStart={() => { settled.current = true; }} />;
}

/**
 * The anatomical model (generic reference anatomy; see assets/MODEL_LICENCE.md).
 * Suspends while the GLB loads; meshopt is decoded locally, Draco is off, so no
 * decoder is fetched from a CDN.
 */
export function AvatarScene({ patientState, layer, selectedAnatomyId, highlightedAnatomyIds, focusAnatomyIds, resetToken = 0, onAnatomySelect, onModelReady, edgeCue, markers, dark = false }: SceneProps) {
  const { scene } = useGLTF(modelUrl, false, true);
  const model = useMemo(() => buildAnatomyModel(scene), [scene]);
  useEffect(() => onModelReady(model), [model, onModelReady]);
  const gl = useThree((s) => s.gl);
  const camera = useThree((s) => s.camera);
  const size = useThree((s) => s.size);
  const dpr = useThree((s) => s.viewport.dpr);
  useEffect(() => {
    // DEVELOPMENT ONLY: lets test scripts read renderer.info (draw calls, triangles) and the live camera
    // (for the click test). Absent from production builds.
    if (import.meta.env.DEV) Object.assign(window, { __p4dRenderer: gl, __p4dCamera: camera });
  }, [gl, camera]);

  const kit = useOutlineKit(dark);
  // Pattern period and outline width follow the canvas size and pixel ratio (uniforms: no recompile).
  useEffect(() => {
    PATTERN_UNIFORMS.p4dDpr.value = dpr;
    kit.uniforms.p4dDpr.value = dpr;
    kit.uniforms.p4dResolution.value.set(size.width, size.height);
  }, [kit, dpr, size.width, size.height]);

  const highlighted = useMemo(() => new Set(highlightedAnatomyIds.flatMap(model.resolve)), [model, highlightedAnatomyIds]);
  const selected = useMemo(() => new Set(selectedAnatomyId ? model.resolve(selectedAnatomyId) : []), [model, selectedAnatomyId]);
  const faded = useMemo(() => focusFadedIds(model, focusAnatomyIds), [model, focusAnatomyIds]);
  const selectedBox = useMemo(() => (selectedAnatomyId ? model.box([selectedAnatomyId]) : null), [model, selectedAnatomyId]);
  // Height of the highest question-badge anchor in the home view (a number, so a state reload with the same badges keeps the camera still).
  const badgeTopY = useMemo(() => {
    const ys = gapAnchors(model, patientState.organs).map((a) => a.point.y);
    return ys.length ? Math.max(...ys) : null;
  }, [model, patientState.organs]);

  // The pulse: one shared uniform, updated once per frame.
  useFrame(({ clock }) => {
    kit.uniforms.p4dPulse.value = 0.5 + 0.5 * Math.sin(clock.elapsedTime * 4);
  });

  // Whole-heart state: a thin x-ray outline around the heart's silhouette. Never paints a chamber.
  const heartOutline = heartOutlineStyle(patientState.organs.heart, layer);
  useEffect(() => {
    if (!heartOutline) return;
    kit.heart.setColor(heartOutline.color);
    kit.heart.setHatched(heartOutline.hatched);
  }, [kit, heartOutline?.color, heartOutline?.hatched]); // eslint-disable-line react-hooks/exhaustive-deps

  const lungParts = useMemo(() => model.anatomyParts.filter((part) => isLungId(part.anatomyId!)), [model]);
  const heartParts = useMemo(() => model.partsFor(['heart']), [model]);
  // Pleura rim edge: a thin ink line on the rim's outer border, so it separates from a same-coloured
  // lung. Only for a drawn rim (not a wireframe, not selected, highlighted or faded by a focus).
  const pleuraEdgeParts = model.anatomyParts.filter((part) => {
    const id = part.anatomyId!;
    return ENVELOPE_IDS.has(id) && !selected.has(id) && !highlighted.has(id) && !faded.has(id)
      && organStyle(patientState.organs[id], layer).pattern !== 'wireframe';
  });
  const selectedParts = useMemo(() => model.anatomyParts.filter((part) => selected.has(part.anatomyId!)), [model, selected]);
  const highlightedParts = useMemo(() => model.anatomyParts.filter((part) => highlighted.has(part.anatomyId!)), [model, highlighted]);

  // Hovering a lung (or its pleural envelope) makes the lungs and pleura see-through.
  const [seeThrough, setSeeThrough] = useState(false);
  const overLung = (event: ThreeEvent<PointerEvent>) => {
    const first = event.intersections.map((hit) => hit.object.userData.anatomyId).find((id): id is string => typeof id === 'string');
    const over = !!first && isLungRegion(first);
    if (over !== seeThrough) setSeeThrough(over);
  };

  // One handler for every anatomy mesh: R3F hands it all hits along the ray, nearest first,
  // and pickAnatomy applies the documented rule (envelopes pass through; chambers yield to valves).
  const click = (event: ThreeEvent<MouseEvent>) => {
    event.stopPropagation();
    const ids = event.intersections.map((hit) => hit.object.userData.anatomyId).filter((id): id is string => typeof id === 'string');
    if (!ids.length) return;
    // Clicking the selected structure again moves to the next one behind it, then deselects.
    onAnatomySelect(pickAnatomy(ids, selectedAnatomyId));
  };

  return (
    <>
      {/* Dark ground: a little more fill, and a cool rim light from behind so the silhouette separates from the background. */}
      <ambientLight intensity={dark ? 0.85 : 0.75} />
      <directionalLight position={[2, 3, 4]} intensity={1.1} />
      <directionalLight position={[-3, 1, -2]} intensity={dark ? 0.7 : 0.35} color={dark ? '#c7d2fe' : '#ffffff'} />
      <group>
        {model.contextParts.map((part) => <ContextPart key={part.name} part={part} dark={dark} />)}
      </group>
      <group
        onClick={click}
        onPointerOver={(e) => { e.stopPropagation(); document.body.style.cursor = 'pointer'; }}
        onPointerMove={overLung}
        onPointerOut={() => { document.body.style.cursor = ''; setSeeThrough(false); }}
      >
        {model.anatomyParts.map((part) => {
          const id = part.anatomyId!;
          return (
            <Part
              key={part.name}
              part={part}
              style={organStyle(patientState.organs[id], layer)}
              seeThrough={seeThrough && isLungRegion(id)}
              focusFaded={faded.has(id)}
              dark={dark}
              pleura={ENVELOPE_IDS.has(id) ? (selected.has(id) || highlighted.has(id) ? 'full' : 'rim') : null}
            />
          );
        })}
      </group>
      {/* Stencil masks and outlines: outside the clickable group, never raycast. */}
      <group>
        {lungParts.map((part) => <Overlay key={`lung-mask-${part.name}`} part={part} material={kit.masks.lungs} renderOrder={RENDER_ORDER.lungMask} />)}
        {pleuraEdgeParts.map((part) => <Overlay key={`pleura-mask-${part.name}`} part={part} material={kit.pleuraMask} renderOrder={RENDER_ORDER.pleuraMask} />)}
        {pleuraEdgeParts.map((part) => <Overlay key={`pleura-edge-${part.name}`} part={part} material={kit.pleuraEdge} renderOrder={RENDER_ORDER.pleuraEdge} />)}
        {heartOutline && heartParts.map((part) => <Overlay key={`heart-mask-${part.name}`} part={part} material={kit.masks.heart} renderOrder={RENDER_ORDER.heartMask} />)}
        {heartOutline && heartParts.map((part) => <Overlay key={`heart-outline-${part.name}`} part={part} material={kit.heart} renderOrder={RENDER_ORDER.heartOutline} />)}
        {selectedParts.map((part) => <Overlay key={`sel-mask-${part.name}`} part={part} material={kit.masks.selected} renderOrder={RENDER_ORDER.selectedMask} />)}
        {selectedParts.map((part) => <Overlay key={`sel-outline-${part.name}`} part={part} material={kit.selected} renderOrder={RENDER_ORDER.selectedOutline} />)}
        {highlightedParts.map((part) => <Overlay key={`hl-mask-${part.name}`} part={part} material={kit.masks.highlighted} renderOrder={RENDER_ORDER.highlightMask} />)}
        {highlightedParts.map((part) => <Overlay key={`hl-ink-${part.name}`} part={part} material={kit.highlightInk} renderOrder={RENDER_ORDER.highlightOutlineInk} />)}
        {highlightedParts.map((part) => <Overlay key={`hl-core-${part.name}`} part={part} material={kit.highlightCore} renderOrder={RENDER_ORDER.highlightOutlineCore} />)}
      </group>
      <CameraRig model={model} focusAnatomyIds={focusAnatomyIds} resetToken={resetToken} badgeTopY={badgeTopY} />
      <EdgeCue target={selectedBox} cue={edgeCue} />
      <InfoGapLayer model={model} organs={patientState.organs} layer={layer} focusAnatomyIds={focusAnatomyIds} container={markers} onAnatomySelect={onAnatomySelect} />
    </>
  );
}
