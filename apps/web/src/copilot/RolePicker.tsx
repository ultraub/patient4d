import { Button, Link, Paper, Stack, Tooltip, Typography } from '@mui/material';
import { useWorkspace } from '../state/workspaceStore';
import { ROLES, roleLabel } from './roles';

/**
 * "What is your role?": asked once, before the suggested questions. The choice is remembered in this
 * browser and tailors which questions are suggested and how answers are framed. It never changes the rules.
 */
export function RolePicker() {
  const role = useWorkspace((s) => s.role);
  const setRole = useWorkspace((s) => s.setRole);
  if (role) {
    return (
      <Stack direction="row" spacing={0.75} alignItems="baseline" sx={{ mb: 1 }}>
        <Typography variant="caption" color="text.secondary">Tailored for: <strong>{roleLabel(role)}</strong></Typography>
        <Link component="button" type="button" variant="caption" onClick={() => setRole(null)}>Change</Link>
      </Stack>
    );
  }
  return (
    <Paper variant="outlined" sx={{ p: 1.25, mb: 1, borderColor: 'primary.main' }}>
      <Typography variant="subtitle2">What is your role?</Typography>
      <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
        The copilot suggests questions and frames answers for you. You can change this any time.
      </Typography>
      <Stack direction="row" spacing={0.75} flexWrap="wrap" rowGap={0.75}>
        {ROLES.map((r) => (
          <Tooltip key={r.id} title={r.focus}>
            <Button size="small" variant="outlined" onClick={() => setRole(r.id)} sx={{ textTransform: 'none' }}>{r.label}</Button>
          </Tooltip>
        ))}
      </Stack>
    </Paper>
  );
}
