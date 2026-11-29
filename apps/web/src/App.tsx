import { useMemo } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { CssBaseline, ThemeProvider, createTheme, useMediaQuery } from '@mui/material';
import { AvatarHarness } from './harness/AvatarHarness';
import { ClinicalHarness, CopilotHarness, ImagingHarness } from './harness/PanelHarnesses';
import { StandaloneWorkspaceRoute } from './StandaloneWorkspaceRoute';

export function App() {
  const dark = useMediaQuery('(prefers-color-scheme: dark)');
  const theme = useMemo(
    () =>
      createTheme({
        palette: { mode: dark ? 'dark' : 'light', primary: { main: dark ? '#7aa7ff' : '#2456b8' }, background: dark ? { default: '#0f1318', paper: '#161b22' } : { default: '#f2f4f7', paper: '#ffffff' } },
        typography: { fontSize: 13, h6: { fontSize: '1.05rem' } },
        shape: { borderRadius: 6 },
      }),
    [dark],
  );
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
