/**
 * Which archive series to show, and how to name them.
 *
 * A synthetic study carries two layers of the same views: AI-generated stills
 * marked `realism` (for display, uncalibrated) and the phantom images marked
 * `computational` (what measurements, segmentations and meshes come from).
 * The viewer opens on the author's default and keeps the phantom series behind
 * a toggle, so the demo shows the good images while nothing is deleted.
 */
import type { DicomImageSet } from '@patient4d/contracts';

export type DicomSeries = DicomImageSet['series'][number];

const AI_SUFFIX = /\s*-\s*AI-GENERATED SYNTHETIC(\s*\(uncalibrated\))?\s*$/i;

export const frames = (series: DicomSeries) => series.instances.reduce((n, i) => n + i.numberOfFrames, 0);

/** True when the study has both layers, so hiding one is meaningful. */
export const hasHiddenLayer = (set: DicomImageSet) =>
  set.series.some((s) => s.layer === 'computational') && set.series.some((s) => s.layer === 'realism');

/** The series to offer: all of them, or only the display layer when the phantom is hidden. */
export function visibleSeries(set: DicomImageSet, showCalibrated: boolean): DicomSeries[] {
  if (showCalibrated || !hasHiddenLayer(set)) return set.series;
  return set.series.filter((s) => s.layer !== 'computational');
}

/** Index (within `series`) to open first: the author's default, else the series with the most images. */
export function defaultSeriesIndex(series: DicomSeries[]): number {
  const marked = series.findIndex((s) => s.displayDefault);
  if (marked >= 0) return marked;
  const sizes = series.map(frames);
  return sizes.length ? sizes.indexOf(Math.max(...sizes)) : 0;
}

/** Short tab label: the view name from the description, else modality and position. */
export function seriesLabel(series: DicomSeries, position: number): string {
  const name = series.description?.replace(AI_SUFFIX, '').trim();
  return name && name.length <= 28 ? name : `${series.modality} ${position + 1}`;
}

/** Caption for the frame: what kind of image this is, when the study says. */
export function layerCaption(series: DicomSeries): string | null {
  if (series.layer === 'realism') return 'AI-generated preview · not for measurement';
  if (series.layer === 'computational') return 'Phantom image · calibrated';
  return null;
}
