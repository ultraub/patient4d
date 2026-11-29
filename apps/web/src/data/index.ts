import { ApiDataSource } from './ApiDataSource';
import type { DataSource } from './DataSource';
import { FixtureDataSource } from './FixtureDataSource';

export * from './DataSource';

let instance: DataSource | null = null;

/** The data source for this build: VITE_P4D_DATA_SOURCE=fixtures runs without any backend. */
export function getDataSource(): DataSource {
  if (!instance) {
    instance = import.meta.env.VITE_P4D_DATA_SOURCE === 'fixtures' ? new FixtureDataSource() : new ApiDataSource();
  }
  return instance;
}
