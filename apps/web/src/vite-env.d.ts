/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "api" (default) talks to the Patient4D backend; "fixtures" runs entirely in the browser. */
  readonly VITE_P4D_DATA_SOURCE?: 'api' | 'fixtures';
}
