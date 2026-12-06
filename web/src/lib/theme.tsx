import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { brand, dark, light, font, radius, statusColor, type StatusTone, type ThemeMode } from '@texeye/shared';

/**
 * Writes the shared design tokens into CSS custom properties, so every stylesheet
 * rule uses var(--…) and no colour value is repeated in a screen.
 */
const TONES: StatusTone[] = ['success', 'minor', 'major', 'critical', 'review', 'info', 'neutral', 'brand'];

function applyTokens(mode: ThemeMode) {
  const c = mode === 'dark' ? dark : light;
  const root = document.documentElement;
  const set = (k: string, v: string) => root.style.setProperty(k, v);
  set('--bg', c.background); set('--sidebar', c.sidebar); set('--sidebar-text', c.sidebarText);
  set('--sidebar-muted', c.sidebarMuted); set('--surface', c.surface); set('--surface-raised', c.surfaceRaised);
  set('--border', c.border); set('--primary', c.primary); set('--primary-hover', c.primaryHover);
  set('--primary-text', c.primaryText); set('--text', c.text); set('--text-2', c.textSecondary);
  set('--text-3', c.textMuted); set('--focus', c.focus); set('--overlay', c.overlay);
  set('--font', font.family); set('--mono', font.mono);
  set('--r-sm', `${radius.sm}px`); set('--r-md', `${radius.md}px`); set('--r-lg', `${radius.lg}px`);
  for (const t of TONES) {
    const s = statusColor(t, mode);
    set(`--st-${t}-fg`, s.fg); set(`--st-${t}-bg`, s.bg); set(`--st-${t}-border`, s.border);
  }
  set('--brand-graphite', brand.graphite); set('--brand-copper', brand.copper); set('--brand-copper-hover', brand.copperHover);
  set('--brand-charcoal', brand.deepCharcoal); set('--brand-offwhite', brand.offWhite); set('--brand-muted', brand.mutedGrey);
  set('--brand-slate', brand.slate);
  root.dataset.theme = mode;
  root.style.colorScheme = mode;
}

const KEY = 'texeye.theme';
const Ctx = createContext<{ mode: ThemeMode; toggle: () => void }>({ mode: 'dark', toggle: () => {} });

function initialMode(): ThemeMode {
  try { const v = localStorage.getItem(KEY); if (v === 'dark' || v === 'light') return v; } catch { /* storage blocked */ }
  return 'dark'; // dark mode is the default
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<ThemeMode>(initialMode);
  useEffect(() => {
    applyTokens(mode);
    try { localStorage.setItem(KEY, mode); } catch { /* ignore */ }
  }, [mode]);
  const value = useMemo(() => ({ mode, toggle: () => setMode((m) => (m === 'dark' ? 'light' : 'dark')) }), [mode]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useTheme = () => useContext(Ctx);
