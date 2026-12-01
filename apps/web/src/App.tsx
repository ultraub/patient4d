import { useMemo } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { CssBaseline, ThemeProvider, useMediaQuery } from '@mui/material';
import { AvatarHarness } from './harness/AvatarHarness';
import { ClinicalHarness, CopilotHarness, ImagingHarness } from './harness/PanelHarnesses';
import { StandaloneWorkspaceRoute } from './StandaloneWorkspaceRoute';
import { standaloneTheme, withWorkspaceStyle } from './ui/theme';

export function App() {
  const dark = useMediaQuery('(prefers-color-scheme: dark)');
  const theme = useMemo(() => withWorkspaceStyle(standaloneTheme(dark)), [dark]);
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      {/* basename follows the Vite base, so the app also works under /patient4d/ behind WintEHR. */}
      <BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/$/, '')}>
        <Routes>
          <Route path="/" element={<StandaloneWorkspaceRoute />} />
          <Route path="/harness/avatar" element={<AvatarHarness />} />
          <Route path="/harness/clinical" element={<ClinicalHarness />} />
          <Route path="/harness/imaging" element={<ImagingHarness />} />
          <Route path="/harness/copilot" element={<CopilotHarness />} />
          <Route path="*" element={<StandaloneWorkspaceRoute />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
