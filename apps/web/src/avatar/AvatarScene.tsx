import { useMemo, useRef } from 'react';
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib';
import type { PatientState, VisualLayer } from '@patient4d/contracts';
import { organStyle } from './colors';
import { SCHEMATIC_PARTS, centroid, drawnIds, type SchematicPart } from './schematicLayout';

interface SceneProps {
  patientState: PatientState;
  layer: VisualLayer;
  selectedAnatomyId: string | null;
  highlightedAnatomyIds: string[];
  focusAnatomyIds: string[];
  onAnatomySelect: (anatomyId: string | null) => void;
}

const HOME_TARGET = new THREE.Vector3(0, 0.05, 0);
const HOME_DISTANCE = 3.1;

function Part({ part, style, selected, highlighted, onSelect }: {
  part: SchematicPart;
  style: ReturnType<typeof organStyle>;
  selected: boolean;
  highlighted: boolean;
  onSelect: (id: string) => void;
}) {
  const material = useRef<THREE.MeshStandardMaterial>(null);
  useFrame(({ clock }) => {
    if (!material.current) return;
    // Highlight = slow pulse of emissive light; selection = steady glow.
    const pulse = highlighted ? 0.35 + 0.3 * Math.sin(clock.elapsedTime * 4) : 0;
    material.current.emissiveIntensity = selected ? 0.55 : pulse;
  });
  const click = (event: ThreeEvent<MouseEvent>) => {
    event.stopPropagation();
    onSelect(part.anatomyId);
  };
  const geometry =
    part.shape === 'capsule' ? <capsuleGeometry args={[part.size[0], part.size[1], 8, 20]} />
    : part.shape === 'torus' ? <torusGeometry args={[part.size[0], part.size[1], 12, 32]} />
    : <sphereGeometry args={[1, 32, 24]} />;
  return (
    <mesh
      position={part.position}
      rotation={part.rotation}
      scale={part.shape === 'ellipsoid' ? part.size : 1}
      onClick={click}
      onPointerOver={(e) => { e.stopPropagation(); document.body.style.cursor = 'pointer'; }}
      onPointerOut={() => { document.body.style.cursor = ''; }}
    >
      {geometry}
      <meshStandardMaterial
        ref={material}
        color={style.color}
        emissive={selected ? '#ffffff' : '#ffd166'}
        emissiveIntensity={0}
        transparent
        opacity={part.shell ? Math.min(style.opacity, 0.22) : style.opacity}
        depthWrite={!part.shell}
        wireframe={!style.solid}
        roughness={0.65}
      />
    </mesh>
  );
}

function CameraRig({ focusAnatomyIds }: { focusAnatomyIds: string[] }) {
  const controls = useRef<OrbitControlsImpl>(null);
  const { camera } = useThree();
  const goal = useMemo(() => {
    const target = centroid(focusAnatomyIds);
    return target ? { target: new THREE.Vector3(...target), distance: 1.15 } : { target: HOME_TARGET, distance: HOME_DISTANCE };
  }, [focusAnatomyIds]);
  const settled = useRef(true);
  const lastGoal = useRef(goal);
  if (lastGoal.current !== goal) {
    lastGoal.current = goal;
    settled.current = false;
  }
  useFrame(() => {
    if (settled.current || !controls.current) return;
    const orbit = controls.current;
    orbit.target.lerp(goal.target, 0.12);
    const offset = camera.position.clone().sub(orbit.target);
    offset.setLength(THREE.MathUtils.lerp(offset.length(), goal.distance, 0.12));
    camera.position.copy(orbit.target).add(offset);
    orbit.update();
    if (orbit.target.distanceTo(goal.target) < 0.004 && Math.abs(offset.length() - goal.distance) < 0.01) settled.current = true;
  });
  return <OrbitControls ref={controls} makeDefault enablePan minDistance={0.5} maxDistance={6} target={HOME_TARGET.toArray()} onStart={() => { settled.current = true; }} />;
}

export function AvatarScene({ patientState, layer, selectedAnatomyId, highlightedAnatomyIds, focusAnatomyIds, onAnatomySelect }: SceneProps) {
  const highlighted = useMemo(() => new Set(highlightedAnatomyIds.flatMap(drawnIds)), [highlightedAnatomyIds]);
  const selected = useMemo(() => new Set(selectedAnatomyId ? drawnIds(selectedAnatomyId) : []), [selectedAnatomyId]);
  return (
    <>
      <ambientLight intensity={0.75} />
      <directionalLight position={[2, 3, 4]} intensity={1.1} />
      <directionalLight position={[-3, 1, -2]} intensity={0.35} />
      {/* Head and arms: body outline only, not addressable anatomy. */}
      <mesh position={[0, 0.98, 0]}><sphereGeometry args={[0.14, 24, 18]} /><meshStandardMaterial color="#9aa5b4" transparent opacity={0.16} /></mesh>
      {[-0.46, 0.46].map((x) => (
        <mesh key={x} position={[x, 0.2, 0]} rotation={[0, 0, x > 0 ? 0.12 : -0.12]}><capsuleGeometry args={[0.06, 0.75, 6, 14]} /><meshStandardMaterial color="#9aa5b4" transparent opacity={0.16} /></mesh>
      ))}
      {SCHEMATIC_PARTS.map((part, index) =>
        part.container ? (
          <mesh key={index} position={part.position} scale={part.size} onClick={(e) => { e.stopPropagation(); onAnatomySelect(part.anatomyId); }}>
            <sphereGeometry args={[1, 32, 24]} />
            <meshStandardMaterial color="#9aa5b4" transparent opacity={selected.has(part.anatomyId) ? 0.28 : 0.12} depthWrite={false} />
          </mesh>
        ) : (
          <Part
            key={index}
            part={part}
            style={organStyle(patientState.organs[part.anatomyId], layer)}
            selected={selected.has(part.anatomyId)}
            highlighted={highlighted.has(part.anatomyId)}
            onSelect={onAnatomySelect}
          />
        ),
      )}
      <CameraRig focusAnatomyIds={focusAnatomyIds} />
    </>
  );
}
