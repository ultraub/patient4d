import { alpha, createTheme, type Theme, type ThemeOptions } from '@mui/material';

/**
 * Patient4D runs as a tab inside WintEHR, so it borrows WintEHR's look.
 *
 * - Inside WintEHR the host's theme is used as is; `withWorkspaceStyle` only
 *   adds what WintEHR draws with its own components (SectionCard, StatusChip)
 *   and Patient4D draws with plain MUI.
 * - Standalone, `standaloneTheme` reproduces WintEHR's Standard theme
 *   (WintEHR/frontend/src/themes/medicalTheme.js + auroraPalette.js) in its
 *   daytime phase (light) and night phase (dark). Keep the two in step.
 */

type Phase = 'sunrise' | 'day' | 'sunset' | 'night';

/** WintEHR's card surface per phase (auroraPalette.js: cardBorder, cardShadow). */
const CARD: Record<Phase, { border: string; shadow: string }> = {
  sunrise: { border: 'rgba(253, 186, 154, 0.22)', shadow: 'none' },
  day: { border: '#E6DECB', shadow: '0 1px 2px rgba(90, 65, 20, 0.08), 0 8px 22px rgba(90, 65, 20, 0.09)' },
  sunset: { border: 'rgba(246, 199, 107, 0.2)', shadow: 'none' },
  night: { border: 'rgba(165, 180, 252, 0.16)', shadow: 'none' },
};

const phaseOf = (theme: Theme): Phase => {
  const phase = (theme as Theme & { phase?: Phase }).phase;
  return phase && phase in CARD ? phase : theme.palette.mode === 'dark' ? 'night' : 'day';
};

/** The frame of a top-level workspace card, as WintEHR's SectionCard draws it. */
export const cardSx = (theme: Theme) => {
  const card = CARD[phaseOf(theme)];
  return { borderRadius: 2.25, border: '1px solid', borderColor: card.border, boxShadow: card.shadow, backgroundImage: 'none' };
};

/** Additions on top of the host theme. Kept small so WintEHR's own theme decides the rest. */
export function workspaceOverrides(base: Theme): ThemeOptions {
  const dark = base.palette.mode === 'dark';
  return {
    components: {
      MuiChip: {
        styleOverrides: {
          // Coloured chips carry a status: drawn like WintEHR's StatusChip (tinted, square-ish, toned text).
          filled: ({ ownerState }) => {
            const key = ownerState.color;
            if (!key || key === 'default') return {};
            const color = base.palette[key];
            return {
              borderRadius: 4,
              backgroundColor: `color-mix(in srgb, ${color.main} ${dark ? 18 : 10}%, transparent)`,
              color: dark ? color.light : color.dark,
            };
          },
        },
      },
      // WintEHR's action.active is its primary blue, which would make unselected toggles look selected.
      MuiToggleButton: {
        styleOverrides: {
          root: {
            color: base.palette.text.secondary,
            '&.Mui-selected': {
              color: base.palette.primary.main,
              backgroundColor: alpha(base.palette.primary.main, dark ? 0.18 : 0.1),
              '&:hover': { backgroundColor: alpha(base.palette.primary.main, dark ? 0.24 : 0.14) },
            },
          },
        },
      },
      MuiListItemButton: {
        styleOverrides: {
          root: {
            '&.Mui-selected': {
              backgroundColor: alpha(base.palette.primary.main, dark ? 0.16 : 0.08),
              boxShadow: `inset 3px 0 0 ${base.palette.primary.main}`,
            },
          },
        },
      },
    },
  };
}

/** Wraps a host theme with the workspace additions. Pass to a nested ThemeProvider. */
export const withWorkspaceStyle = (outer: Theme) => createTheme(outer, workspaceOverrides(outer));

// ---- Standalone: WintEHR's Standard theme ----

const FONT = ['Inter', '-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'Roboto', '"Helvetica Neue"', 'Arial', 'sans-serif'].join(',');

const typography: ThemeOptions['typography'] = {
  fontFamily: FONT,
  h6: { fontSize: '1.125rem', fontWeight: 600, lineHeight: 1.4 },
  subtitle1: { fontSize: '1rem', fontWeight: 500, lineHeight: 1.5 },
  subtitle2: { fontSize: '0.875rem', fontWeight: 500, lineHeight: 1.5 },
  body1: { fontSize: '1rem', fontWeight: 400, lineHeight: 1.6 },
  body2: { fontSize: '0.875rem', fontWeight: 400, lineHeight: 1.5 },
  caption: { fontSize: '0.75rem', fontWeight: 400, lineHeight: 1.4, letterSpacing: '0.01em' },
  overline: { fontSize: '0.75rem', fontWeight: 600, lineHeight: 1.4, letterSpacing: '0.08em', textTransform: 'uppercase' },
  button: { fontSize: '0.875rem', fontWeight: 500, lineHeight: 1.4, letterSpacing: '0.01em', textTransform: 'none' },
};

/** Standard light palette with the daytime phase applied. */
const dayPalette = {
  mode: 'light' as const,
  primary: { main: '#1A66C2', light: '#5B9BE3', dark: '#124A8F', contrastText: '#FFFFFF' },
  secondary: { main: '#C98A14', light: '#F2B632', dark: '#9A6808', contrastText: '#FFFFFF' },
  error: { main: '#D32F2F', light: '#EF5350', dark: '#C62828', contrastText: '#FFFFFF' },
  warning: { main: '#F57C00', light: '#FFB74D', dark: '#E65100', contrastText: '#FFFFFF' },
  info: { main: '#6366F1', light: '#818CF8', dark: '#4F46E5', contrastText: '#FFFFFF' },
  success: { main: '#0F8A7E', light: '#5ED6BF', dark: '#0B5F57', contrastText: '#FFFFFF' },
  background: { default: '#F4EFE4', paper: '#FFFDF8' },
  text: { primary: '#1B2A3F', secondary: '#5C6470', disabled: '#A29D92' },
  divider: '#E6DECB',
  action: { active: '#1A66C2', hover: 'rgba(26, 102, 194, 0.06)', selected: 'rgba(26, 102, 194, 0.12)', disabled: 'rgba(0, 0, 0, 0.26)', disabledBackground: 'rgba(0, 0, 0, 0.12)' },
};

/** Standard dark palette on the night ground. */
const nightPalette = {
  mode: 'dark' as const,
  primary: { main: '#818CF8', light: '#A5B4FC', dark: '#6366F1', contrastText: '#FFFFFF' },
  secondary: { main: '#FB923C', light: '#FDBA74', dark: '#F97316', contrastText: '#000000' },
  error: { main: '#F87171', light: '#FCA5A5', dark: '#DC2626', contrastText: '#FFFFFF' },
  warning: { main: '#FCD34D', light: '#FDE68A', dark: '#F59E0B', contrastText: '#000000' },
  info: { main: '#818CF8', light: '#A5B4FC', dark: '#6366F1', contrastText: '#FFFFFF' },
  success: { main: '#5ED6BF', light: '#A7F0E1', dark: '#0F8A7E', contrastText: '#000000' },
  background: { default: '#121129', paper: '#222236' },
  text: { primary: '#F8FAFC', secondary: '#CBD5E1', disabled: '#64748B' },
  divider: '#2A2A40',
  action: { active: '#818CF8', hover: 'rgba(129, 140, 248, 0.12)', selected: 'rgba(129, 140, 248, 0.16)', disabled: 'rgba(255, 255, 255, 0.3)', disabledBackground: 'rgba(255, 255, 255, 0.12)' },
};

/** WintEHR's component overrides (medicalTheme.js getComponentOverrides), the parts Patient4D uses. */
function hostComponents(p: typeof dayPalette | typeof nightPalette): ThemeOptions['components'] {
  const dark = p.mode === 'dark';
  const tint = (c: string) => `color-mix(in srgb, ${c} ${dark ? 10 : 5}%, transparent)`;
  return {
    MuiCssBaseline: {
      styleOverrides: {
        '::selection': { backgroundColor: `color-mix(in srgb, ${p.primary.main} ${dark ? 45 : 24}%, transparent)` },
        body: { scrollbarWidth: 'thin', scrollbarColor: `${p.action.active} transparent`, WebkitFontSmoothing: 'antialiased' },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: { borderRadius: 8, backgroundImage: 'none' },
        outlined: { boxShadow: dark ? '0 1px 3px rgba(0,0,0,0.25)' : '0 1px 3px rgba(0,0,0,0.06)' },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: { borderRadius: 6, textTransform: 'none', fontWeight: 500, fontSize: '0.875rem', padding: '8px 16px', '&:active': { transform: 'translateY(1px)' } },
        sizeSmall: { padding: '4px 10px', fontSize: '0.8125rem' },
        contained: { boxShadow: 'none', '&:hover': { boxShadow: '0 2px 6px rgba(0, 0, 0, 0.10)' } },
      },
    },
    MuiChip: { styleOverrides: { root: { borderRadius: 22, fontSize: '0.75rem', fontWeight: 500, height: 24 } } },
    MuiOutlinedInput: { styleOverrides: { root: { borderRadius: 8, '&.Mui-focused': { boxShadow: `0 0 0 3px ${p.action.selected}` } } } },
    MuiAlert: {
      styleOverrides: {
        root: { borderRadius: 8, border: '1px solid', '& .MuiAlert-icon': { marginRight: 12 } },
        standardSuccess: { borderColor: p.success.light, backgroundColor: tint(p.success.main) },
        standardError: { borderColor: p.error.light, backgroundColor: tint(p.error.main) },
        standardWarning: { borderColor: p.warning.light, backgroundColor: tint(p.warning.main) },
        standardInfo: { borderColor: p.info.light, backgroundColor: tint(p.info.main) },
      },
    },
    MuiDialog: { styleOverrides: { paper: { borderRadius: 16 } } },
    MuiTab: { styleOverrides: { root: { textTransform: 'none', fontWeight: 500 } } },
  };
}

/** The standalone app's theme: WintEHR Standard, daytime (light) or night (dark). */
export function standaloneTheme(dark: boolean): Theme {
  const palette = dark ? nightPalette : dayPalette;
  return createTheme({
    palette,
    typography,
    shape: { borderRadius: 8 },
    components: hostComponents(palette),
    phase: dark ? 'night' : 'day',
  } as ThemeOptions);
}
