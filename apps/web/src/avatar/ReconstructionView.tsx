import { Component, Suspense, useState, type ReactNode } from 'react';
import { Canvas } from '@react-three/fiber';
import { Bounds, Center, OrbitControls, useGLTF } from '@react-three/drei';
import { Alert, Chip, Stack, Typography } from '@mui/material';
import { anatomy, type OrganGeometry, type PatientState } from '@patient4d/contracts';

class MeshBoundary extends Component<{ children: ReactNode; onFail: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    this.props.onFail();
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

function Mesh({ url, offset }: { url: string; offset: number }) {
  const { scene } = useGLTF(url);
  return <primitive object={scene} position={[offset, 0, 0]} />;
}

/**
 * Imaging-derived geometry shown in isolation. These meshes are NOT registered
 * to the avatar, so they are never drawn inside it; this view says so, and
 * says when a mesh is only a placeholder shape.
 */
export function ReconstructionView({ patientState, resolveAssetUrl }: { patientState: PatientState; resolveAssetUrl: (relative: string) => string }) {
  const [failed, setFailed] = useState<string[]>([]);
  const entries = Object.entries(patientState.organs)
    .filter((entry): entry is [string, typeof entry[1] & { geometry: OrganGeometry }] => entry[1].geometry?.type === 'patient_specific');
  if (!entries.length) {
    return <Alert severity="info" sx={{ m: 2 }}>No imaging-derived geometry is available at this timepoint.</Alert>;
  }
  const anyPlaceholder = entries.some(([, organ]) => organ.geometry.placeholder);
  const study = patientState.imagingStudies.find((s) => s.id === entries[0][1].geometry.sourceStudyId);
  return (
    <div style={{ position: 'relative', height: '100%' }}>
      <Canvas camera={{ position: [0, 0.4, 4], fov: 40 }}>
        <ambientLight intensity={0.8} />
        <directionalLight position={[2, 3, 4]} intensity={1.1} />
        <Suspense fallback={null}>
          <Bounds fit clip observe margin={1.3}>
            <Center>
              {entries.map(([id, organ], index) => (
                <MeshBoundary key={organ.geometry.assetId} onFail={() => setFailed((previous) => [...new Set([...previous, id])])}>
                  <Mesh url={resolveAssetUrl(organ.geometry.assetUrl)} offset={(index - (entries.length - 1) / 2) * 1.5} />
                </MeshBoundary>
              ))}
            </Center>
          </Bounds>
        </Suspense>
        <OrbitControls makeDefault zoomToCursor />
      </Canvas>
      <Stack spacing={0.5} sx={{ position: 'absolute', top: 8, left: 8, right: 8, pointerEvents: 'none' }}>
        {anyPlaceholder && (
          <Alert severity="warning" sx={{ py: 0 }}>
            PLACEHOLDER shapes. These are stand-ins for the mesh pipeline, not reconstructions from the patient&apos;s imaging.
          </Alert>
        )}
        {failed.length > 0 && (
          <Alert severity="error" sx={{ py: 0 }}>Could not load the mesh for: {failed.map(anatomy.label).join(', ')}.</Alert>
        )}
        <Typography variant="caption" color="text.secondary">
          {study ? `Source: ${study.description}. ` : ''}Shown in isolation: not registered to the avatar, scale and position are not comparable.
        </Typography>
        <Stack direction="row" spacing={0.5} flexWrap="wrap">
          {entries.map(([id, organ]) => (
            <Chip key={id} size="small" label={`${anatomy.label(id)}${organ.geometry.placeholder ? ' (placeholder)' : ''}`} />
          ))}
        </Stack>
      </Stack>
    </div>
  );
}
