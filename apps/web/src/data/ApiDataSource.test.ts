import { describe, expect, it } from 'vitest';
import { ApiDataSource } from './ApiDataSource';

describe('ApiDataSource.dicomImageUrl', () => {
  const data = new ApiDataSource('/p4d/api');
  const ref = { studyInstanceUid: '1.2.3', seriesInstanceUid: '1.2.3.4', sopInstanceUid: '1.2.3.4.5', frame: 2 };

  it('addresses one frame under the API base, so it works through the WintEHR module proxy', () => {
    expect(data.dicomImageUrl(ref)).toBe('/p4d/api/dicom/studies/1.2.3/series/1.2.3.4/instances/1.2.3.4.5/image?frame=2');
  });

  it('passes a window as whole numbers', () => {
    expect(data.dicomImageUrl({ ...ref, window: { center: -600.4, width: 1500 } })).toMatch(/\?frame=2&windowCenter=-600&windowWidth=1500$/);
  });
});
