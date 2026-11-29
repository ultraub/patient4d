/**
 * Patient4D: WintEHR module manifest (WintEHR docs/MODULES.md, "External
 * modules"). This directory lives in the patient4d repository under
 * integrations/wintehr-module/ and is composed into a WintEHR deployment by
 * scripts/sync-modules.py. Nothing about Patient4D is committed to WintEHR.
 *
 * The workspace itself is the same source the standalone app uses (app/ and
 * contracts/ are links into the repository). Packages this module adds to a
 * WintEHR build are declared in package.json next to this file.
 */

import { ViewInAr as Patient4DIcon } from '@mui/icons-material';
import pkg from './package.json';

// A module brings its own accent; it is not registered in WintEHR's theme.
const ACCENT = '#7C3AED';

const patient4dModule = {
  id: 'patient4d',
  accent: ACCENT,
  permissions: ['read'],
  // Shown on the Command Center's Modules tab: what this module adds to the build.
  packages: pkg.dependencies,
  settings: ['module.patient4d.api_url'],
  tabs: [
    {
      id: 'patient4d',
      label: 'Patient4D',
      icon: Patient4DIcon,
      color: ACCENT,
      description: 'Anatomical, longitudinal view of the patient with imaging evidence',
      insertAfter: 'imaging',
      loader: () => import(/* webpackChunkName: "module-patient4d" */ './Patient4DTab'),
    },
  ],
};

export default patient4dModule;
