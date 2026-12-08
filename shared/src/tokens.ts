/**
 * TexEye AI design tokens — Graphite + Copper, Premium Industrial Minimalism.
 * The single source of colour, type and spacing for the web and mobile apps.
 * Screens must use these tokens; never write a colour value in a screen.
 */

export const brand = {
  graphite: '#2E3136',
  copper: '#C5754A',
  offWhite: '#F7F5F2',
  deepCharcoal: '#1A1D21',
  mutedGrey: '#A4A7AD',
  slate: '#4B4F55',
  copperHover: '#D28A5E',
  deepCopper: '#9C502E',
} as const;

export type ThemeMode = 'dark' | 'light';

export interface ThemeColors {
  background: string;
  sidebar: string;
  sidebarText: string;
  sidebarMuted: string;
  surface: string;          // cards and panels
  surfaceRaised: string;    // elevated / secondary surfaces
  border: string;
  primary: string;          // primary accent / action
  primaryHover: string;
  primaryText: string;      // text on primary buttons
  text: string;
  textSecondary: string;
  textMuted: string;
  focus: string;
  overlay: string;
}

export const dark: ThemeColors = {
  background: '#1A1D21',
  sidebar: '#202327',
  sidebarText: '#F7F5F2',
  sidebarMuted: '#A4A7AD',
  surface: '#26292D',
  surfaceRaised: '#2E3136',
  border: '#383C42',
  primary: '#C5754A',
  primaryHover: '#D28A5E',
  primaryText: '#1A1D21',
  text: '#F7F5F2',
  textSecondary: '#A4A7AD',
  textMuted: '#92969D',
  focus: '#D28A5E',
  overlay: 'rgba(10, 11, 13, 0.6)',
};

export const light: ThemeColors = {
  background: '#F7F5F2',
  sidebar: '#2E3136',
  sidebarText: '#F7F5F2',
  sidebarMuted: '#A4A7AD',
  surface: '#FFFFFF',
  surfaceRaised: '#EDE9E4',
  border: '#DDD8D2',
  primary: '#9C502E',
  primaryHover: '#86421F',
  primaryText: '#FFFFFF',
  text: '#2E3136',
  textSecondary: '#62666C',
  textMuted: '#62666C',
  focus: '#9C502E',
  overlay: 'rgba(26, 29, 33, 0.45)',
};

/** Functional status colours — kept separate from the copper brand colour. */
export interface StatusColor { fg: string; bg: string; border: string }
export type StatusTone = 'success' | 'minor' | 'major' | 'critical' | 'review' | 'info' | 'neutral' | 'brand';

const statusBase: Record<StatusTone, string> = {
  success: '#22C55E', minor: '#EAB308', major: '#F97316', critical: '#EF4444',
  review: '#F59E0B', info: '#60A5FA', neutral: '#9CA3AF', brand: '#C5754A',
};

/** Accessible variants for light mode text (WCAG AA on white / #F7F5F2). */
const statusLightText: Record<StatusTone, string> = {
  success: '#15803D', minor: '#854D0E', major: '#C2410C', critical: '#B91C1C',
  review: '#B45309', info: '#1D4ED8', neutral: '#4B5563', brand: '#9C502E',
};

export function statusColor(tone: StatusTone, mode: ThemeMode): StatusColor {
  const base = statusBase[tone];
  if (mode === 'dark') return { fg: base, bg: hexA(base, 0.14), border: hexA(base, 0.35) };
  return { fg: statusLightText[tone], bg: hexA(base, 0.12), border: hexA(base, 0.4) };
}

export const statusHex = statusBase;

function hexA(hex: string, a: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
}

export const font = {
  family: "'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
  mono: "'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, monospace",
  size: { xs: 12, sm: 13, md: 14, base: 15, lg: 17, xl: 20, xxl: 24, display: 30 },
  weight: { regular: 400, medium: 500, semibold: 600, bold: 700 },
} as const;

/** 8-point grid. */
export const space = { xxs: 2, xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32, xxxl: 48 } as const;
export const radius = { sm: 8, md: 10, lg: 12, pill: 999 } as const;
/** Minimum touch target on the factory floor (mobile). */
export const touch = { min: 48, primary: 56 } as const;
