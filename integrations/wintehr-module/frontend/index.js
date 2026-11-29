/**
 * Patient4D launcher: WintEHR module manifest (WintEHR docs/MODULES.md,
 * "External modules"). Source of truth lives in the patient4d repository under
 * integrations/wintehr-module/; WintEHR vendors it with scripts/sync-modules.py.
 *
 * It contributes one patient-chart tab that embeds the separately deployed
 * Patient4D app with the current patient as launch context. No Patient4D
 * logic, 3D code or dependencies enter the WintEHR bundle.
 */

import { ViewInAr as Patient4DIcon } from '@mui/icons-material';
import { categoricalAccents } from '../sdk';

const patient4dModule = {
  id: 'patient4d',
  permissions: ['read'],
  tabs: [
    {
      id: 'patient4d',
      label: 'Patient4D',
      icon: Patient4DIcon,
      // Registered in WintEHR's src/themes/categoricalAccents.js (one-line edit).
      color: categoricalAccents.patient4d,
      description: 'Anatomical, longitudinal view of the patient with imaging evidence',
      insertAfter: 'imaging',
      loader: () => import(/* webpackChunkName: "module-patient4d" */ './Patient4DTab'),
    },
  ],
};

export default patient4dModule;
