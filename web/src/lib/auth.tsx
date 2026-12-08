import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import type { Me } from '@texeye/shared';
import { api, setUnauthorizedHandler } from './api';

/** Home route of each office role (FR-ACC-04). The Floor Operator uses the mobile app. */
export const HOME: Record<string, string> = {
  Administrator: '/admin',
  'Inventory Manager': '/inventory',
  'Quality Inspector': '/quality',
  'Production Manager': '/production',
};

interface AuthState {
  me: Me | null;
  loading: boolean;
  signIn: (u: string, p: string) => Promise<Me>;
  signOut: () => Promise<void>;
  can: (perm: string) => boolean;
  expired: boolean;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const [expired, setExpired] = useState(false);
  const navigate = useNavigate();
  const signedIn = useRef(false);
  useEffect(() => { signedIn.current = !!me; }, [me]);

  useEffect(() => {
    // A 401 while signed in means the session ended on the server (time-out, sign-out elsewhere,
    // deactivation or role change). A 401 on the first check just means "not signed in yet".
    setUnauthorizedHandler(() => {
      if (signedIn.current) setExpired(true);
      setMe(null);
      navigate('/sign-in', { replace: true });
    });
    api.me().then(setMe).catch(() => setMe(null)).finally(() => setLoading(false));
  }, [navigate]);

  const signIn = useCallback(async (u: string, p: string) => {
    const { user } = await api.signIn(u, p, 'web');
    setExpired(false);
    setMe(user);
    return user;
  }, []);

  const signOut = useCallback(async () => {
    try { await api.signOut(); } finally {
      setMe(null);                                   // nothing about the user is kept in the browser
      navigate('/sign-in', { replace: true });
    }
  }, [navigate]);

  const value = useMemo<AuthState>(() => ({
    me, loading, signIn, signOut, expired, can: (perm) => !!me?.permissions.includes(perm),
  }), [me, loading, signIn, signOut, expired]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error('useAuth outside AuthProvider');
  return v;
}
