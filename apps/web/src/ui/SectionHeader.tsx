import type { ReactNode } from 'react';
import { Box, Stack, Typography, alpha, useTheme } from '@mui/material';

/** The tinted tile that carries a section's icon (WintEHR's SectionIconTile). */
export function SectionIconTile({ children, size = 36 }: { children: ReactNode; size?: number }) {
  const theme = useTheme();
  return (
    <Box
      component="span"
      aria-hidden
      sx={{
        flex: `0 0 ${size}px`,
        height: size,
        borderRadius: 1.5,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: 'primary.main',
        backgroundColor: alpha(theme.palette.primary.main, theme.palette.mode === 'dark' ? 0.2 : 0.1),
        '& svg': { fontSize: Math.round(size * 0.55) },
      }}
    >
      {children}
    </Box>
  );
}

/** A card heading as WintEHR's SectionCard draws it: icon tile, bold title, optional note and action. */
export function SectionHeader({ icon, title, note, action, dense = false }: {
  icon?: ReactNode;
  title: ReactNode;
  note?: ReactNode;
  action?: ReactNode;
  dense?: boolean;
}) {
  return (
    <Stack direction="row" alignItems="center" spacing={1.5} sx={{ px: dense ? 2 : 2.5, pt: dense ? 1.25 : 2.25, pb: dense ? 1 : 1.75, flexShrink: 0 }}>
      {icon && <SectionIconTile size={dense ? 32 : 36}>{icon}</SectionIconTile>}
      <Box component="div" sx={{ flexGrow: 1, minWidth: 0 }}>
        <Typography component="h2" sx={{ fontWeight: 700, fontSize: dense ? '1rem' : '1.125rem', letterSpacing: '-0.01em', lineHeight: 1.3 }}>
          {title}
        </Typography>
        {note && <Typography variant="caption" color="text.secondary" component="div">{note}</Typography>}
      </Box>
      {action}
    </Stack>
  );
}
