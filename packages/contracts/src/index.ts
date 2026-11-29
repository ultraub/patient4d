/**
 * Patient4D shared contracts for TypeScript.
 *
 * Types come from ./generated (built from schemas/patient4d.schema.json).
 * Runtime validation uses the same schema through ajv, so a payload that
 * type-checks here and one that validates in Python mean the same thing.
 */
import Ajv2020 from 'ajv/dist/2020';
import addFormats from 'ajv-formats';
import schema from '../schemas/patient4d.schema.json';
import registryJson from '../anatomy/registry.json';
import type { AnatomyRegistry, AnatomyStructure, PatientState, VisualCommand } from './generated';

export * from './generated';
export { schema };

export type ContractName = keyof typeof schema.$defs;

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats(ajv);
ajv.addSchema(schema, 'patient4d');

/** Violations of one contract definition; empty when the payload conforms. */
export function contractErrors(name: ContractName, payload: unknown): string[] {
  const validate = ajv.getSchema(`patient4d#/$defs/${name}`);
  if (!validate) throw new Error(`unknown contract '${name}'`);
  if (validate(payload)) return [];
  return (validate.errors ?? []).map((e) => `${e.instancePath || '<root>'}: ${e.message}`);
}

export function conforms<T>(name: ContractName, payload: unknown): payload is T {
  return contractErrors(name, payload).length === 0;
}

// ---- Anatomy registry ---------------------------------------------------
export const anatomyRegistry = registryJson as AnatomyRegistry;
const byId = new Map<string, AnatomyStructure>(anatomyRegistry.structures.map((s) => [s.id, s]));

export const anatomy = {
  ids: (): string[] => anatomyRegistry.structures.map((s) => s.id),
  has: (id: string): boolean => byId.has(id),
  label: (id: string): string => byId.get(id)?.label ?? id,
  parent: (id: string): string | undefined => byId.get(id)?.parentId,
  children: (id: string): string[] => anatomyRegistry.structures.filter((s) => s.parentId === id).map((s) => s.id),
};

// ---- Visual command validation -------------------------------------------
export interface CommandCheck {
  ok: boolean;
  errors: string[];
}

/**
 * The only gate between an agent and the view. A command is applied only when
 * it matches the schema AND every id it names exists (anatomy in the registry,
 * study and evidence in the patient state it will be applied to).
 */
export function validateVisualCommand(command: unknown, state: PatientState | null): CommandCheck {
  const errors = contractErrors('VisualCommand', command);
  if (errors.length === 0) {
    const c = command as VisualCommand;
    for (const id of c.anatomyIds ?? []) if (!anatomy.has(id)) errors.push(`unknown anatomy '${id}'`);
    if (c.studyId && !state?.imagingStudies.some((s) => s.id === c.studyId)) errors.push(`unknown study '${c.studyId}'`);
    for (const id of c.evidenceIds ?? []) {
      if (!state?.evidence.some((e) => e.id === id)) errors.push(`unknown evidence '${id}'`);
    }
  }
  return { ok: errors.length === 0, errors };
}
