/**
 * Wire-format response body for GET /api/auth/google/status. `name`/`email`/
 * `picture` are only ever populated when `connected` is true, and even then
 * may still be null — the profile fetch during connect is best-effort.
 */
export interface GoogleAuthStatusModel {
  connected: boolean;
  name: string | null;
  email: string | null;
  picture: string | null;
}
