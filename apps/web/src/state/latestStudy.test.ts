import { describe, expect, it } from 'vitest';
import type { ImagingStudy } from '@patient4d/contracts';
import { latestStudyId } from './workspaceStore';

const study = (id: string, performedAt: string, availableAt = performedAt) => ({ id, performedAt, availableAt }) as ImagingStudy;

describe('latestStudyId', () => {
  it('is null without studies', () => {
    expect(latestStudyId(null)).toBeNull();
    expect(latestStudyId({ imagingStudies: [] })).toBeNull();
  });

  it('picks the study performed last, whatever the list order or timestamp format', () => {
    const studies = [study('ct', '2026-11-23T08:20:00Z'), study('cxr', '2026-11-20T10:00:00Z'), study('echo', '2026-11-21T09:00:00+00:00')];
    expect(latestStudyId({ imagingStudies: studies })).toBe('ct');
  });

  it('breaks a tie on performedAt by availableAt', () => {
    const studies = [study('a', '2026-11-20T10:00:00Z', '2026-11-20T12:00:00Z'), study('b', '2026-11-20T10:00:00Z', '2026-11-20T11:00:00Z')];
    expect(latestStudyId({ imagingStudies: studies })).toBe('a');
  });
});
