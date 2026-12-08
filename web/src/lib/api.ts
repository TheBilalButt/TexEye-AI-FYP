import { createApi } from '@texeye/shared';

/** Web transport: same-origin requests with the HttpOnly session cookie, plus the
 * custom header the API requires on cookie-authenticated writes (CSRF guard). */
let onUnauthorized: () => void = () => {};
export const setUnauthorizedHandler = (fn: () => void) => { onUnauthorized = fn; };

export const api = createApi({
  baseUrl: '',
  credentials: 'same-origin',
  headers: () => ({ 'X-TexEye-Client': 'web' }),
  onUnauthorized: () => onUnauthorized(),
});
