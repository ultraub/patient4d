import { beforeEach, describe, expect, it } from 'vitest';
import { loadRole, roleLabel, saveRole } from './roles';

describe('clinician role', () => {
  beforeEach(() => localStorage.clear());

  it('is remembered in the browser and cleared on change', () => {
    expect(loadRole()).toBeNull();
    saveRole('radiologist');
    expect(loadRole()).toBe('radiologist');
    expect(roleLabel('radiologist')).toBe('Radiologist');
    saveRole(null);
    expect(loadRole()).toBeNull();
  });

  it('ignores a saved value that is not a known role', () => {
    localStorage.setItem('p4d.clinicianRole', 'surgeon');
    expect(loadRole()).toBeNull();
  });
});
