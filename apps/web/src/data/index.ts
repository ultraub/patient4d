import type { DataSource } from './DataSource';

export * from './DataSource';

let instance: DataSource | null = null;

/**
 * The host decides where data comes from and registers it once at startup:
 * the standalone app in main.tsx (API or fixtures), the WintEHR module in its
 * tab (API under the WintEHR origin). Nothing in the workspace imports a
 * concrete implementation, so a host only bundles the one it uses.
 */
export function setDataSource(source: DataSource): void {
  instance = source;
}

export function getDataSource(): DataSource {
  if (!instance) throw new Error('Patient4D: no data source registered. Call setDataSource() before rendering the workspace.');
  return instance;
}
