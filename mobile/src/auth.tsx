import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import type { Me } from '@texeye/shared';
import { api, initApi, setToken, setUnauthorizedHandler } from './api';

interface AuthState {
  me: Me | null;
  ready: boolean;
  notice: string | null;
  signIn: (u: string, p: string) => Promise<void>;
  signOut: () => Promise<void>;
  clearNotice: () => void;
}
const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [ready, setReady] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const signedIn = useRef(false);
  useEffect(() => { signedIn.current = !!me; }, [me]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (signedIn.current) setNotice('Your session has ended. Please sign in again.');
      setToken(null).catch(() => {});
      setMe(null);
    });
    (async () => {
      try {
        const stored = await initApi();
        if (stored) setMe(await api.me());          // resume a session that is still valid on the server
      } catch { setMe(null); } finally { setReady(true); }
    })();
  }, []);

  const signIn = useCallback(async (u: string, p: string) => {
    const res = await api.signIn(u, p, 'mobile');   // server rejects non-operator roles (WRONG_APP)
    await setToken(res.token ?? null);
    setNotice(null);
    setMe(res.user);
  }, []);

  const signOut = useCallback(async () => {
    try { await api.signOut(); } catch { /* the token is removed below either way */ }
    await setToken(null);                            // UC-28: credentials removed from the phone
    setMe(null);
  }, []);

  const value = useMemo(() => ({ me, ready, notice, signIn, signOut, clearNotice: () => setNotice(null) }), [me, ready, notice, signIn, signOut]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error('useAuth outside AuthProvider');
  return v;
}
