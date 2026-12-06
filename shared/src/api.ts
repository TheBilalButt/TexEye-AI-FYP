/**
 * API types and a small typed client shared by the web and mobile apps.
 * Each app supplies how it sends credentials (cookie on web, bearer token on mobile).
 */

export interface ApiErrorDetail { field?: string; code?: string; message: string }
export interface ApiFailure { ok: false; error: { code: string; message: string; details: ApiErrorDetail[] } }
export interface ApiSuccess<T> { ok: true; data: T }

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public details: ApiErrorDetail[] = []) {
    super(message);
  }
  /** Field errors as a map, for forms. */
  fieldErrors(): Record<string, string> {
    const out: Record<string, string> = {};
    for (const d of this.details) if (d.field && !out[d.field]) out[d.field] = d.message;
    return out;
  }
  get isNetwork() { return this.code === 'NETWORK_ERROR'; }
  get isAuth() { return this.status === 401; }
}

export interface Me {
  user_id: number; name: string; username: string; is_active: boolean;
  role_id: number; role_name: string; permissions: string[]; client: 'web' | 'mobile';
}
export interface UserRow { user_id: number; name: string; username: string; is_active: boolean; role_id: number; role_name: string }
export interface RoleRow { role_id: number; name: string; permissions: string[] }
export interface UserStats { total: number; active: number; deactivated: number; active_by_role: { role_id: number; role_name: string; count: number }[] }

export interface Roll {
  roll_id: number; roll_code: string; article_no: string; lot_no: string;
  length_m: string; width_cm: string; status: string; status_label: string;
  result: string | null; result_label: string | null; added_at: string; added_by_name: string | null;
}
export interface RollHistoryRow {
  history_id: number; type: string; type_label: string; old_value: string | null; new_value: string | null;
  old_value_label: string | null; new_value_label: string | null; changed_at: string; changed_by_name: string | null;
}
export interface RollDetail extends Roll { history: RollHistoryRow[] }
export interface RollStats { total: number; by_status: { status: string; status_label: string; count: number }[] }

export interface DeviceState { state: 'not_integrated' | 'connected' | 'disconnected'; label: string; detail: string }
export interface Machine {
  machine_id: number; name: string; is_set_up: boolean;
  devices: { camera: DeviceState; encoder: DeviceState };
  can_start_inspection: boolean;
  active_inspection: { inspection_id: number; status: string; roll_code: string; operator_name: string } | null;
}
export interface Inspection {
  inspection_id: number; status: string; status_label: string; scanned_at: string;
  roll_code: string; roll_status: string; roll_status_label: string;
  machine_id: number; machine_name: string; operator_id: number; operator_name: string;
  can_cancel: boolean; can_start: boolean; start_unavailable_reason: string;
}
export interface ScanCheck {
  roll: Roll; machine: { machine_id: number; name: string };
  can_prepare: boolean; already_prepared: Inspection | null; blockers: { code: string; message: string }[];
}

export interface PointRule { defect_type_id: number; defect_type_name?: string; min_size_cm: string; max_size_cm: string; severity: string; points: number }
export interface GradeLimit { grade: string; max_points_per_100m: string }
export interface QualityRules {
  rules_id: number; version: number; is_current: boolean; start_date: string; created_by_name: string;
  min_confidence: string; borderline_range: string; alert_severity: string; max_defect_rate: string; length_margin_m: string;
  point_rules: PointRule[]; grade_limits: GradeLimit[]; values_confirmed: boolean;
}
export interface QualityRulesInput {
  base_version: number | null; point_rules: PointRule[]; grade_limits: GradeLimit[];
  min_confidence: string; borderline_range: string; alert_severity: string; max_defect_rate: string; length_margin_m: string;
}
export interface DefectTypes { values_confirmed: boolean; items: { defect_type_id: number; name: string }[] }

export interface Transport {
  baseUrl: string;
  /** Extra headers per request (bearer token on mobile, CSRF header on web). */
  headers: () => Promise<Record<string, string>> | Record<string, string>;
  credentials?: 'include' | 'same-origin' | 'omit';
  onUnauthorized?: () => void;
  timeoutMs?: number;
}

export function createApi(t: Transport) {
  async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), t.timeoutMs ?? 15000);
    let res: Response;
    try {
      res = await fetch(t.baseUrl + path, {
        method,
        credentials: t.credentials ?? 'same-origin',
        signal: ctrl.signal,
        headers: { Accept: 'application/json', ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(await t.headers()) },
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch {
      throw new ApiError(0, 'NETWORK_ERROR', 'Cannot reach the TexEye AI server. Check the network connection and try again.');
    } finally {
      clearTimeout(timer);
    }
    let json: ApiSuccess<T> | ApiFailure | null = null;
    try { json = await res.json(); } catch { /* non-JSON */ }
    if (res.ok && json && json.ok) return json.data;
    const err = json && !json.ok ? json.error : { code: 'SERVER_ERROR', message: `Unexpected server response (${res.status}).`, details: [] };
    if (res.status === 401 && path !== '/api/auth/sign-in') t.onUnauthorized?.();
    throw new ApiError(res.status, err.code, err.message, err.details);
  }

  const q = (params: Record<string, string | number | boolean | undefined | null>) => {
    const s = Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`).join('&');
    return s ? `?${s}` : '';
  };

  return {
    // access control
    signIn: (username: string, password: string, client: 'web' | 'mobile') =>
      call<{ user: Me; token?: string }>('POST', '/api/auth/sign-in', { username, password, client }),
    signOut: () => call<{ signed_out: boolean }>('POST', '/api/auth/sign-out', {}),
    me: () => call<Me>('GET', '/api/auth/me'),
    changePassword: (current_password: string, new_password: string, confirm_password: string) =>
      call<{ changed: boolean }>('POST', '/api/auth/change-password', { current_password, new_password, confirm_password }),
    meta: () => call<{ password_min_length: number; session_idle_minutes: number; quality_values_confirmed: boolean }>('GET', '/api/meta'),
    // users (UC-05)
    roles: () => call<RoleRow[]>('GET', '/api/users/roles'),
    userStats: () => call<UserStats>('GET', '/api/users/stats'),
    users: (p: { search?: string; role_id?: number; active?: boolean } = {}) => call<UserRow[]>('GET', `/api/users${q(p)}`),
    user: (id: number) => call<UserRow>('GET', `/api/users/${id}`),
    createUser: (b: { name: string; username: string; password: string; role_id: number }) => call<UserRow>('POST', '/api/users', b),
    setRole: (id: number, role_id: number) => call<UserRow>('PUT', `/api/users/${id}/role`, { role_id }),
    deactivate: (id: number) => call<UserRow>('POST', `/api/users/${id}/deactivate`, {}),
    // rolls (UC-12)
    rollStats: () => call<RollStats>('GET', '/api/rolls/stats'),
    rolls: (p: { search?: string; status?: string; limit?: number; offset?: number } = {}) =>
      call<{ total: number; items: Roll[] }>('GET', `/api/rolls${q(p)}`),
    roll: (code: string) => call<RollDetail>('GET', `/api/rolls/${encodeURIComponent(code)}`),
    registerRoll: (b: { article_no: string; lot_no: string; length_m: string; width_cm: string }) =>
      call<RollDetail>('POST', '/api/rolls', b),
    qrUrl: (code: string) => `${t.baseUrl}/api/rolls/${encodeURIComponent(code)}/qr.svg`,
    // machines and inspections (UC-01, UC-02 cancel)
    machines: () => call<Machine[]>('GET', '/api/machines'),
    machine: (id: number) => call<Machine>('GET', `/api/machines/${id}`),
    checkRoll: (roll_code: string, machine_id: number) => call<ScanCheck>('POST', '/api/inspections/check', { roll_code, machine_id }),
    prepareInspection: (roll_code: string, machine_id: number) => call<Inspection>('POST', '/api/inspections', { roll_code, machine_id }),
    currentInspection: (machine_id?: number) => call<Inspection | null>('GET', `/api/inspections/current${q({ machine_id })}`),
    cancelInspection: (id: number) => call<Inspection>('POST', `/api/inspections/${id}/cancel`, {}),
    // quality rules (UC-11)
    defectTypes: () => call<DefectTypes>('GET', '/api/quality-rules/defect-types'),
    currentRules: () => call<QualityRules | null>('GET', '/api/quality-rules/current'),
    ruleVersions: () => call<{ version: number; start_date: string; created_by_name: string }[]>('GET', '/api/quality-rules/versions'),
    ruleVersion: (v: number) => call<QualityRules>('GET', `/api/quality-rules/versions/${v}`),
    saveRules: (b: QualityRulesInput) => call<QualityRules>('POST', '/api/quality-rules', b),
    // dashboard (UC-08 foundation)
    production: () => call<{ available: boolean; message: string; defect_rate_unit: string }>('GET', '/api/dashboard/production'),
  };
}

export type Api = ReturnType<typeof createApi>;
