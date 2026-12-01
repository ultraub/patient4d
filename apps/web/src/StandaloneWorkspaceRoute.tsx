import { useSearchParams } from 'react-router-dom';
import { WorkspacePage } from './workspace/WorkspacePage';

/** Standalone launch contract: ?patient=<FHIR Patient id>[&encounter=<FHIR Encounter id>]. */
export function StandaloneWorkspaceRoute() {
  const [params] = useSearchParams();
  return <WorkspacePage patient={params.get('patient')} encounter={params.get('encounter')} height="100vh" />;
}
