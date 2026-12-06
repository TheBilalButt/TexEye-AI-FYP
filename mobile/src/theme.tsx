import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import * as SecureStore from 'expo-secure-store';
import { dark, light, radius, space, statusColor, touch, type StatusTone, type ThemeColors, type ThemeMode } from '@texeye/shared';

/** Mobile theme built from the shared Graphite + Copper tokens. Dark mode is the default. */
export interface Theme {
  mode: ThemeMode;
  c: ThemeColors;
  status: (tone: StatusTone) => { fg: string; bg: string; border: string };
  radius: typeof radius;
  space: typeof space;
  touch: typeof touch;
  font: { regular: string; medium: string; semibold: string; bold: string };
}

const FONT = { regular: 'Inter_400Regular', medium: 'Inter_500Medium', semibold: 'Inter_600SemiBold', bold: 'Inter_700Bold' };

function make(mode: ThemeMode): Theme {
  return { mode, c: mode === 'dark' ? dark : light, status: (t) => statusColor(t, mode), radius, space, touch, font: FONT };
}

const KEY = 'texeye.theme';
const Ctx = createContext<{ theme: Theme; toggle: () => void }>({ theme: make('dark'), toggle: () => {} });

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<ThemeMode>('dark');
  useEffect(() => { SecureStore.getItemAsync(KEY).then((v) => { if (v === 'light' || v === 'dark') setMode(v); }).catch(() => {}); }, []);
  const value = useMemo(() => ({
    theme: make(mode),
    toggle: () => setMode((m) => { const n = m === 'dark' ? 'light' : 'dark'; SecureStore.setItemAsync(KEY, n).catch(() => {}); return n; }),
  }), [mode]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useTheme = () => useContext(Ctx).theme;
export const useThemeToggle = () => useContext(Ctx).toggle;
