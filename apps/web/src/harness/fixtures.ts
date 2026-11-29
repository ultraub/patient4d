import type { AgentResponse, PatientState, VisualCommand } from '@patient4d/contracts';
import agentIndex from '@fixtures/agent-responses/index.json';
import invalidCommands from '@fixtures/errors/invalid-visual-commands.json';
import stateIndex from '@fixtures/patient-states/index.json';
import validCommands from '@fixtures/visual-commands/valid.json';

const stageFiles = import.meta.glob<PatientState>('@fixtures/patient-states/stage-*.json', { eager: true, import: 'default' });
const errorFiles = import.meta.glob<PatientState>('@fixtures/errors/patient-state-*.json', { eager: true, import: 'default' });
const agentFiles = import.meta.glob<AgentResponse>('@fixtures/agent-responses/stage-*.json', { eager: true, import: 'default' });
const find = <T,>(files: Record<string, T>, name: string) => Object.entries(files).find(([path]) => path.endsWith(`/${name}`))![1];

/** Every committed patient-state fixture, staged ones first, then the error scenarios. */
export const STATE_FIXTURES: { id: string; label: string; state: PatientState }[] = [
  ...stateIndex.stages.map((s) => ({ id: s.id, label: s.label, state: find(stageFiles, s.file) })),
  ...Object.entries(errorFiles).map(([path, state]) => {
    const id = path.split('/').pop()!.replace('.json', '');
    return { id, label: `Error scenario: ${id.replace('patient-state-', '').replace(/-/g, ' ')}`, state };
  }),
];

export const AGENT_FIXTURES = agentIndex.responses.map((r) => ({ ...r, response: find(agentFiles, r.file) }));
export const VALID_COMMANDS = validCommands as VisualCommand[];
export const INVALID_COMMANDS = invalidCommands as { reason: string; command: unknown }[];
