import Constants from 'expo-constants';
import * as SecureStore from 'expo-secure-store';
import { createApi } from '@texeye/shared';

/**
 * Mobile transport: the session token is kept in SecureStore (Android Keystore encrypted)
 * and sent as a bearer token. The server address is set in app.json (extra.apiUrl) and can
 * be changed on the sign-in screen for the mill's local network.
 */
const TOKEN = 'texeye.token';
const SERVER = 'texeye.server';
const DEFAULT_URL = (Constants.expoConfig?.extra as { apiUrl?: string } | undefined)?.apiUrl ?? 'http://192.168.1.10:8000';

let token: string | null = null;
let baseUrl = DEFAULT_URL;
let onUnauthorized: () => void = () => {};

export async function loadStoredSession() {
  token = await SecureStore.getItemAsync(TOKEN);
  baseUrl = (await SecureStore.getItemAsync(SERVER)) ?? DEFAULT_URL;
  return token;
}
export async function setToken(t: string | null) {
  token = t;
  if (t) await SecureStore.setItemAsync(TOKEN, t); else await SecureStore.deleteItemAsync(TOKEN);
}
export const getServer = () => baseUrl;
export async function setServer(url: string) {
  baseUrl = url.trim().replace(/\/+$/, '');
  await SecureStore.setItemAsync(SERVER, baseUrl);
  rebuild();
}
export const setUnauthorizedHandler = (fn: () => void) => { onUnauthorized = fn; };

function build() {
  return createApi({
    baseUrl,
    credentials: 'omit',
    headers: (): Record<string, string> => (token ? { Authorization: `Bearer ${token}` } : {}),
    onUnauthorized: () => onUnauthorized(),
    timeoutMs: 12000,
  });
}
export let api = build();
function rebuild() { api = build(); }
export async function initApi() { const t = await loadStoredSession(); rebuild(); return t; }

/** Selected inspection machine for this phone (UC-01 needs "the machine"). */
const MACHINE = 'texeye.machine';
export const getMachineId = async () => { const v = await SecureStore.getItemAsync(MACHINE); return v ? Number(v) : null; };
export const setMachineId = (id: number) => SecureStore.setItemAsync(MACHINE, String(id));
