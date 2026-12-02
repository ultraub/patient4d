import { describe, expect, it } from 'vitest';
import type { DicomImageSet } from '@patient4d/contracts';
import { defaultSeriesIndex, hasHiddenLayer, layerCaption, seriesLabel, visibleSeries } from './seriesDisplay';

const inst = (n: number, frames = 1) => Array.from({ length: n }, (_, i) => ({ sopInstanceUid: `1.${i}`, instanceNumber: i + 1, numberOfFrames: frames }));
const set: DicomImageSet = {
  studyInstanceUid: '1',
  series: [
    { seriesInstanceUid: 'ai', modality: 'US', instances: inst(1), description: 'A4C 2D - AI-GENERATED SYNTHETIC (uncalibrated)', layer: 'realism', displayDefault: true, measurementCalibrated: false, seriesNumber: 101 },
    { seriesInstanceUid: 'phantom', modality: 'US', instances: inst(1, 12), description: 'A4C 2D', layer: 'computational', displayDefault: false, measurementCalibrated: true, seriesNumber: 1 },
  ],
};
const plain: DicomImageSet = { studyInstanceUid: '2', series: [{ seriesInstanceUid: 'a', modality: 'CT', instances: inst(2) }, { seriesInstanceUid: 'b', modality: 'CT', instances: inst(140) }] };

describe('series display', () => {
  it('hides the phantom layer unless asked, and only when both layers exist', () => {
    expect(visibleSeries(set, false).map((s) => s.seriesInstanceUid)).toEqual(['ai']);
    expect(visibleSeries(set, true).map((s) => s.seriesInstanceUid)).toEqual(['ai', 'phantom']);
    expect(hasHiddenLayer(plain)).toBe(false);
    expect(visibleSeries(plain, false)).toHaveLength(2);
  });

  it("opens on the author's default, else the biggest stack", () => {
    expect(defaultSeriesIndex(set.series)).toBe(0);
    expect(defaultSeriesIndex(plain.series)).toBe(1);
  });

  it('labels tabs by view and captions the layer', () => {
    expect(seriesLabel(set.series[0], 0)).toBe('A4C 2D');
    expect(seriesLabel(plain.series[1], 1)).toBe('CT 2');
    expect(layerCaption(set.series[0])).toMatch(/AI-generated/);
    expect(layerCaption(set.series[1])).toMatch(/calibrated/);
    expect(layerCaption(plain.series[0])).toBeNull();
  });
});
