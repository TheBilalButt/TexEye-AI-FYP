import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { ApiError, type Inspection, type Machine } from '@texeye/shared';
import { api, getMachineId, setMachineId } from './api';

/** The operator's inspection station: selected machine and its current (Ready/Running) inspection. */
interface Station {
  machines: Machine[];
  machine: Machine | null;
  current: Inspection | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  choose: (id: number) => Promise<void>;
  setCurrent: (i: Inspection | null) => void;
}
const Ctx = createContext<Station | null>(null);

export function StationProvider({ children }: { children: ReactNode }) {
  const [machines, setMachines] = useState<Machine[]>([]);
  const [machineId, setId] = useState<number | null>(null);
  const [current, setCurrent] = useState<Inspection | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true); setError(null);
    try {
      const list = await api.machines();
      setMachines(list);
      let id = machineId ?? (await getMachineId());
      if (id && !list.some((m) => m.machine_id === id)) id = null;
      if (!id && list.length === 1) { id = list[0].machine_id; await setMachineId(id); }
      setId(id);
      setCurrent(id ? await api.currentInspection(id) : null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load the inspection station.');
    } finally { setLoading(false); }
  }, [machineId]);

  useEffect(() => { refresh(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const choose = useCallback(async (id: number) => {
    await setMachineId(id); setId(id);
    try { setCurrent(await api.currentInspection(id)); } catch { /* shown on next refresh */ }
  }, []);

  const value = useMemo<Station>(() => ({
    machines, machine: machines.find((m) => m.machine_id === machineId) ?? null, current, loading, error, refresh, choose, setCurrent,
  }), [machines, machineId, current, loading, error, refresh, choose]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useStation() {
  const v = useContext(Ctx);
  if (!v) throw new Error('useStation outside StationProvider');
  return v;
}
