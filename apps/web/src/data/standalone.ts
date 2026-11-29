import { ApiDataSource } from './ApiDataSource';
import type { DataSource } from './DataSource';
import { FixtureDataSource } from './FixtureDataSource';

/** Standalone app only: VITE_P4D_DATA_SOURCE=fixtures runs without any backend. */
export function createStandaloneDataSource(): DataSource {
  return import.meta.env.VITE_P4D_DATA_SOURCE === 'fixtures' ? new FixtureDataSource() : new ApiDataSource();
}
