import type { ReactNode } from 'react';
import { Link as RouterLink, useLocation } from 'react-router-dom';
import { Box, Button, MenuItem, Stack, TextField, Typography } from '@mui/material';
import { STATE_FIXTURES } from './fixtures';

const PAGES = [
  ['/harness/avatar', 'Avatar'],
  ['/harness/clinical', 'Clinical state'],
  ['/harness/imaging', 'Imaging'],
  ['/harness/copilot', 'Copilot'],
  ['/', 'Integrated workspace'],
] as const;

/** Shared chrome for the standalone harnesses: navigation plus a fixture picker. No backend involved. */
export function HarnessShell({ title, fixtureId, onFixtureChange, controls, children }: {
  title: string;
  fixtureId?: string;
  onFixtureChange?: (id: string) => void;
  controls?: ReactNode;
  children: ReactNode;
}) {
  const { pathname } = useLocation();
  return (
    <Box component="div" sx={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider', flexWrap: 'wrap', rowGap: 1 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>Harness: {title}</Typography>
        {PAGES.map(([to, label]) => <Button key={to} size="small" component={RouterLink} to={to} variant={pathname === to ? 'contained' : 'text'}>{label}</Button>)}
        <Box component="div" sx={{ flex: 1 }} />
        {onFixtureChange && (
          <TextField select size="small" label="Patient state fixture" value={fixtureId} onChange={(e) => onFixtureChange(e.target.value)} sx={{ minWidth: 300 }}>
            {STATE_FIXTURES.map((f) => <MenuItem key={f.id} value={f.id}>{f.label}</MenuItem>)}
          </TextField>
        )}
      </Stack>
      {controls && <Box component="div" sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider' }}>{controls}</Box>}
      <Box component="div" sx={{ flex: 1, minHeight: 0 }}>{children}</Box>
    </Box>
  );
}
